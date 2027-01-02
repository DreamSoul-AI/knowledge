"""GitHub maintenance read guards, local state persistence and pure decisions.

No GitHub transport is included. OfflineMutationJournal is an offline test
facility: its fixture-only guard does not enable production mutation replay.
Callers of safe_save must cooperate through the same run_lock; the digest check
rejects observed drift but is not an atomic CAS against external editors.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

class ConcurrentChange(RuntimeError): pass
class RunBusy(RuntimeError): pass

def digest(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None

def stamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Timestamp must include timezone')
    return parsed.astimezone(timezone.utc)

def classify_error(message):
    if isinstance(message, dict):
        status = message.get('http_status', message.get('status'))
        raw_headers = message.get('headers', {})
        if not isinstance(raw_headers, dict): return 'invalid_response'
        headers = {str(k).lower(): str(v) for k, v in raw_headers.items()}
        if status == 429 or (status == 403 and headers.get('x-ratelimit-remaining') == '0'):
            return 'rate_limited'
        if status == 401: return 'authentication'
        if status == 403: return 'authorization'
        if status in (404, 410): return 'resource'
        if isinstance(status, int) and 500 <= status <= 599: return 'transient_read'
    text = str(message).lower()
    if any(s in text for s in ('forbidden by its access permissions', 'network is unreachable', 'socket access forbidden')):
        return 'environment_network'
    if any(s in text for s in ('http 401', 'bad credentials', 'authentication required')):
        return 'authentication'
    if any(s in text for s in ('http 429', 'rate limit', 'secondary rate')):
        return 'rate_limited'
    if 'http 403' in text:
        return 'authorization'
    if any(s in text for s in ('http 404', 'http 410')):
        return 'resource'
    if any(s in text for s in ('timed out', 'timeout', 'http 500', 'http 502', 'http 503', 'http 504', 'connection reset')):
        return 'transient_read'
    if any(s in text for s in ('invalid json', 'schema', 'missing field', 'keyerror')):
        return 'invalid_response'
    return 'unknown_error'

def read_request(call, validator=lambda value: True, max_attempts=3, sleep=time.sleep):
    if not 1 <= max_attempts <= 5: raise ValueError('Read attempts must be between 1 and 5')
    for attempt in range(1, max_attempts + 1):
        detail = None
        try:
            value = call()
            if isinstance(value, dict) and 'error' in value:
                message = str(value['error']); detail = value
            elif not validator(value):
                message = 'schema: invalid response shape'
            else:
                return {'ok': True, 'value': value, 'attempts': attempt}
        except (TypeError, KeyError, ValueError, AttributeError) as error:
            message = 'schema: ' + (str(error) or type(error).__name__)
        except subprocess.TimeoutExpired as error:
            message = 'timed out: ' + str(error)
        except (OSError, TimeoutError) as error:
            message = str(error) or type(error).__name__
        kind = classify_error(detail or message)
        if kind not in {'transient_read', 'rate_limited'} or attempt == max_attempts:
            return {'ok': False, 'error': {'kind': kind, 'message': message}, 'attempts': attempt}
        delay = min(.05 * 2 ** (attempt - 1), .2)
        headers = (detail or {}).get('headers', {})
        retry_after = (detail or {}).get('retry_after', headers.get('Retry-After', headers.get('retry-after')))
        if retry_after is not None:
            try: delay = max(delay, float(retry_after))
            except (ValueError, TypeError):
                return {'ok': False, 'error': {'kind': kind, 'message': message, 'retry_deferred': True}, 'attempts': attempt}
            if delay > .2:
                return {'ok': False, 'error': {'kind': kind, 'message': message, 'retry_deferred': True, 'retry_after': retry_after}, 'attempts': attempt}
        sleep(delay)

def legacy_value(result):
    return result['value'] if result['ok'] else {'error': result['error']['message'], 'error_kind': result['error']['kind'], 'attempts': result['attempts']}

def safe_save(path, value, expected_digest='AUTO', max_attempts=3, replace=os.replace, sleep=time.sleep):
    path = Path(path)
    if not 1 <= max_attempts <= 5: raise ValueError('Save attempts must be bounded')
    path.parent.mkdir(parents=True, exist_ok=True)
    original = digest(path) if expected_digest == 'AUTO' else expected_digest
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    desired = hashlib.sha256(raw).hexdigest()
    if digest(path) != original: raise ConcurrentChange('Destination changed before staging')
    if original == desired: return {'status': 'unchanged', 'attempts': 0}
    fd, temp = tempfile.mkstemp(prefix=path.name + '.', suffix='.pending', dir=path.parent)
    pending = Path(temp)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        for attempt in range(1, max_attempts + 1):
            if digest(path) != original: raise ConcurrentChange('Destination changed during save')
            try:
                replace(pending, path)
                if digest(path) != desired: raise ConcurrentChange('Written destination readback differs')
                return {'status': 'saved', 'attempts': attempt}
            except OSError as error:
                # A replace may complete before its acknowledgement is lost.
                if digest(path) == desired:
                    return {'status': 'saved_after_readback', 'attempts': attempt}
                if digest(path) != original: raise ConcurrentChange('Concurrent destination change') from error
                if getattr(error, 'winerror', None) not in {5, 32, 33} or attempt == max_attempts: raise
                sleep(min(.05 * 2 ** (attempt - 1), .2))
    finally:
        if pending.exists(): pending.unlink()

@contextmanager
def run_lock(path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open('a+b')
    try:
        handle.seek(0, 2)
        if handle.tell() == 0: handle.write(b'0'); handle.flush()
        handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RunBusy('Another actual process holds this run lock') from error
        try: yield
        finally:
            handle.seek(0)
            if os.name == 'nt': msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else: fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally: handle.close()

def advance_cursors(previous, scope, cutoff, category_results, now=None):
    if previous.get('scope') != scope: raise ValueError('Scope identity mismatch; do not reset state')
    end = stamp(cutoff)
    now = now or datetime.now(timezone.utc)
    if end > now: raise ValueError('Cannot advance a future cutoff')
    result = json.loads(json.dumps(previous)); result.setdefault('cursors', {})
    for repo, categories in category_results.items():
        target = result['cursors'].setdefault(repo, {})
        for category, observation in categories.items():
            if not isinstance(observation, dict): raise ValueError('schema: category observation must be an object')
            if observation.get('complete') is True and not isinstance(observation.get('observed_until'), str):
                raise ValueError('schema: complete observation needs observed_until')
            old = target.get(category)
            if old and end < stamp(old): raise ValueError('Cursor regression')
            if (observation.get('complete') is True and not observation.get('late_updates')
                    and stamp(observation['observed_until']) >= end):
                target[category] = cutoff
    return result

def intent_signature(item, operation):
    intent = {'operation': operation, 'target': item.get('target'), 'parameters': item.get('parameters', {}),
              'expected_target_version': item.get('expected_target_version')}
    return hashlib.sha256(json.dumps(intent, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def object_key(scope, repo, kind, identity, version, operation='observe', intent=None):
    if not all(isinstance(x, str) and x for x in (scope, repo, kind, identity, version, operation)):
        raise ValueError('Stable scope/object/version/action identity required')
    return json.dumps([scope, repo, kind, identity, version, operation, intent], ensure_ascii=False, separators=(',', ':'))

def decide_object(item, *, operation=None, paused=False, excluded_repos=()):
    required = ('scope', 'repo', 'kind', 'identity', 'version')
    if any(not item.get(key) for key in required):
        return {'state': 'unverified', 'reason': 'Missing stable object identity/version'}
    if paused or item['repo'] in excluded_repos or item.get('paused'):
        return {'state': 'preserved', 'reason': 'Current pause or exclusion applies'}
    if item.get('read_error') or not item.get('evidence_complete'):
        return {'state': 'unverified', 'reason': 'Missing or failed evidence; no action authorized'}
    if item.get('protected') or item.get('open_pr_dependency') or item.get('active_dependency'):
        return {'state': 'preserved', 'reason': 'Protection or an active dependency applies'}
    if item.get('in_use') or item.get('dirty') or item.get('unique_work'):
        return {'state': 'preserved', 'reason': 'Active dependency, unsubmitted or unique work'}
    if item.get('state') in {'merged', 'closed', 'absent'}:
        return {'state': 'already_done', 'reason': 'Exact object terminal state read back'}
    operation = operation or item.get('operation') or ('close' if item['kind'] == 'issue' else None)
    allowed = {'branch': {'delete', 'rename'}, 'issue': {'close'}, 'pr': {'close', 'merge'}}
    if operation not in allowed.get(item['kind'], set()):
        return {'state': 'preserved', 'reason': 'No supported explicit operation selected'}
    if operation in {'merge', 'rename'} and (not isinstance(item.get('target'), str) or not item['target']
            or not isinstance(item.get('expected_target_version'), str) or not item['expected_target_version']):
        return {'state': 'unverified', 'reason': 'Target and expected target identity/version required'}
    if item['kind'] == 'branch':
        if not item.get('exact_head_received'):
            return {'state': 'preserved', 'reason': 'Historical merged PR is not exact current-head receipt'}
        eligible = item.get('dependencies_clear') and item.get('recovery_verified')
    elif item['kind'] == 'issue':
        eligible = item.get('solution_verified') and item.get('acceptance_complete')
    elif operation == 'close':
        eligible = item.get('superseded_verified')
    else:
        eligible = item.get('checks_passed') and item.get('reviews_satisfied') and item.get('scope_accepted')
    if not eligible: return {'state': 'preserved', 'reason': 'Delivery, acceptance or dependencies still incomplete'}
    if not item.get('authorized'): return {'state': 'awaiting_authority', 'reason': 'This exact action is not covered'}
    return {'state': 'eligible', 'reason': 'Exact version, evidence and authority satisfied'}

def coverage(expected, decisions):
    expected = set(expected); keys = [d['key'] for d in decisions]
    if len(keys) != len(set(keys)): raise ValueError('Duplicate object decision')
    missing = sorted(expected - set(keys)); unexpected = sorted(set(keys) - expected)
    if any(not d.get('state') or not d.get('reason') or not d.get('evidence') for d in decisions):
        raise ValueError('Each decision needs state, concrete reason and evidence')
    return {'complete': not missing and not unexpected, 'missing': missing, 'unexpected': unexpected,
            'expected': len(expected), 'decisions': len(keys)}


def classify_source_branch(repo, branch, head, prs, *, verified_actions=(), usage=None):
    """Classify local evidence only; never authorize or execute a deletion.

    A merged PR preserves reception evidence, not proof of current non-use.
    Use/previous-action evidence must belong to this exact source version.
    """
    if not all(isinstance(v, str) and v.strip() for v in (repo, branch, head)):
        raise ValueError('Repository, branch and exact head are required')
    def same_source(row):
        return (row.get('repo') == repo and row.get('branch') == branch
                and row.get('head', row.get('expected_head')) == head)
    received = []
    for pr in prs:
        source = pr.get('head') or {}
        source_repo = source.get('repo') or {}
        if (pr.get('merged_at') and source.get('sha') == head
                and source.get('ref', branch) == branch
                and source_repo.get('full_name', repo) == repo):
            received.append(pr.get('html_url') or pr.get('number'))
    if any(same_source(a) and a.get('status') == 'verified_deleted' for a in verified_actions):
        return {'state': 'already_done', 'disposition_verified': True, 'merged_prs': received,
                'reason': 'This exact source head was deleted and read back; do not repeat'}
    if usage and same_source(usage) and usage.get('verified') is True and usage.get('in_use') is True:
        return {'state': 'preserved', 'disposition_verified': True, 'merged_prs': received,
                'reason': 'Verified current use protects this source; checkout alone does not'}
    return {'state': 'needs_followup', 'disposition_verified': False, 'merged_prs': received,
            'reason': ('Exact merged PR recorded; verify current use, dependencies and recovery'
                       if received else 'Verify exact reception, current use, dependencies and recovery')}


def closeout_coverage(expected, decisions, *, read_complete):
    """Require version-bound dispositions, separately from read coverage.

    expected maps stable object keys to observed versions. Concrete evidence and
    an explicit verified disposition are required even for a preserved object.
    Eligible, previewed, unknown or merely read objects remain follow-ups.
    """
    if (not isinstance(expected, dict) or not isinstance(read_complete, bool)
            or any(not isinstance(v, str) or not v.strip() for pair in expected.items() for v in pair)):
        raise ValueError('Expected object/version mapping and boolean read_complete required')
    terminal = {'already_done', 'verified_deleted', 'confirmed', 'preserved'}
    indexed = {}
    for row in decisions:
        key = row.get('key')
        evidence = row.get('evidence')
        evidence_ok = (isinstance(evidence, str) and bool(evidence.strip())) or (
            isinstance(evidence, list) and bool(evidence)
            and all(isinstance(v, str) and v.strip() for v in evidence))
        if (not isinstance(key, str) or not key or key in indexed
                or not isinstance(row.get('version'), str) or not row['version']
                or not isinstance(row.get('state'), str) or not row['state']
                or not isinstance(row.get('reason'), str) or not row['reason'].strip()
                or not evidence_ok):
            raise ValueError('Unique identity/version, state, concrete reason and evidence required')
        indexed[key] = row
    missing = sorted(set(expected) - set(indexed))
    unexpected = sorted(set(indexed) - set(expected))
    stale = sorted(key for key in set(expected) & set(indexed) if indexed[key]['version'] != expected[key])
    pending = sorted(key for key in expected if key not in indexed or key in stale
                     or indexed[key]['state'] not in terminal
                     or indexed[key].get('disposition_verified') is not True)
    done = read_complete and not (missing or unexpected or stale or pending)
    return {'collection_complete': read_complete, 'maintenance_complete': done,
            'status': ('complete' if done else 'collection_complete_maintenance_followups_pending'
                       if read_complete else 'collection_incomplete'),
            'expected': len(expected), 'decisions': len(indexed), 'missing': missing,
            'unexpected': unexpected, 'stale': stale, 'pending': pending}

class OfflineMutationJournal:
    """Only fixtures may supply mutation callbacks; not a production GitHub client."""
    def __init__(self, path, scope): self.path, self.scope = Path(path), scope
    def execute(self, item, operation, backend, *, excluded_repos=()):
        if getattr(backend, 'offline_fixture', False) is not True:
            raise ValueError('Only an explicit offline fixture backend is accepted')
        signature = intent_signature(item, operation)
        key = object_key(self.scope, item['repo'], item['kind'], item['identity'], item['version'], operation, signature)
        if item.get('scope') != self.scope: raise ValueError('Mutation scope mismatch')
        with run_lock(self.path.with_suffix('.lock')):
            old_digest = digest(self.path)
            state = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else {'scope': self.scope, 'records': {}}
            if state.get('scope') != self.scope: raise ValueError('Journal scope mismatch')
            records = state['records']; prior = records.get(key)
            def observe():
                return legacy_value(read_request(lambda: backend.observe(item, operation),
                    validator=lambda value: isinstance(value, dict), sleep=lambda _: None))
            def put(record):
                nonlocal old_digest
                records[key] = record; safe_save(self.path, state, expected_digest=old_digest); old_digest = digest(self.path)
                return record
            if prior:
                if prior['state'] == 'confirmed': return dict(prior, reused=True)
                # Unknown, attempted or failed acknowledgement is never reissued.
                observed = observe()
                if observed.get('confirmed') and observed.get('version') == item['version'] and observed.get('intent_signature') == signature:
                    return put({'state': 'confirmed', 'source': 'readback', 'evidence': observed})
                return dict(prior, reused=True, latest_readback=observed)
            decision = decide_object(item, operation=operation, excluded_repos=excluded_repos)
            if decision['state'] != 'eligible': return decision
            observed = observe()
            if 'error' in observed:
                return {'state': 'unverified', 'reason': 'Preflight read failed; no mutation attempted', 'evidence': observed}
            if observed.get('confirmed') and observed.get('version') == item['version'] and observed.get('intent_signature') == signature:
                return put({'state': 'confirmed', 'source': 'preflight_readback', 'evidence': observed})
            if observed.get('version') != item['version'] or observed.get('intent_signature') != signature:
                return put({'state': 'stale', 'reason': 'Exact expected version changed'})
            # Intent must be durable before a mutating fixture call.
            put({'state': 'attempted', 'version': item['version']})
            try:
                reply = backend.mutate(item, operation)
            except Exception as error:
                reply = {'error': str(error), 'unknown': True}
            observed = observe()
            if observed.get('confirmed') and observed.get('version') == item['version'] and observed.get('intent_signature') == signature:
                return put({'state': 'confirmed', 'source': 'postflight_readback', 'reply': reply, 'evidence': observed})
            return put({'state': 'unknown', 'reason': 'No exact terminal readback; do not resend', 'reply': reply, 'evidence': observed})
