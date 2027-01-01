"""Explicit-scope, GET-only GitHub maintenance inventory with resumable local state.

Requires Python's standard library and an authenticated GitHub CLI for live reads.
The fixture transport accepts JSON values only. No mutation transport is exposed.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone
from urllib.parse import urlencode, quote

from maintenance_runtime import (advance_cursors, coverage, decide_object, digest,
                                 read_request, run_lock, safe_save, stamp)

FIELDS = {
    'status': 'successful_status_until_utc',
    'issues': 'successful_issue_until_utc',
    'activity': 'successful_push_until_utc',
    'reviews': 'successful_pr_review_comment_until_utc',
}
NAME = re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def utc(value):
    return stamp(value).isoformat().replace('+00:00', 'Z')


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def config_identity(config):
    if not isinstance(config, dict): raise ValueError('Configuration must be an object')
    if not isinstance(config.get('scope'), str) or not config['scope']:
        raise ValueError('Explicit nonempty scope required')
    if not isinstance(config.get('expected_login'), str) or not config['expected_login']:
        raise ValueError('expected_login required; verify the actual GitHub identity')
    rows = config.get('repositories')
    if not isinstance(rows, list) or not rows:
        raise ValueError('Explicit nonempty repositories required; no organization discovery')
    repos = {}
    for row in rows:
        if not isinstance(row, dict): raise ValueError('Repository entry must be an object')
        name, identity = row.get('full_name'), row.get('github_id')
        if (not isinstance(name, str) or not NAME.fullmatch(name) or not isinstance(identity, int)
                or isinstance(identity, bool) or identity <= 0):
            raise ValueError('Each repository needs full_name and integer github_id')
        if name.casefold() in {n.casefold() for n in repos}:
            raise ValueError('Duplicate repository')
        repos[name] = identity
    excluded = config.get('excluded_repos', [])
    paused = config.get('paused_objects', [])
    if not isinstance(excluded, list) or not all(isinstance(x, str) for x in excluded):
        raise ValueError('excluded_repos must be a string list')
    if not isinstance(paused, list) or not all(isinstance(x, str) for x in paused):
        raise ValueError('paused_objects must be a string list')
    if {x.casefold() for x in excluded} & {x.casefold() for x in repos}:
        raise ValueError('Excluded repositories must not be in the read scope')
    return {'scope': config['scope'], 'expected_login': config['expected_login'],
            'repositories': dict(sorted(repos.items())),
            'excluded_repos': sorted(set(excluded)), 'paused_objects': sorted(set(paused))}


class Reader:
    def __init__(self, cache, fixture=None, max_pages=100, cache_observed_at=None):
        if not isinstance(max_pages, int) or isinstance(max_pages, bool) or not 1 <= max_pages <= 1000:
            raise ValueError('max_pages must be 1..1000')
        self.cache, self.fixture, self.max_pages = cache, fixture, max_pages
        self.fresh_requests = 0
        self.cache_hits = 0
        self.calls = []
        self.cache_observed_at = cache_observed_at if cache_observed_at is not None else {}
        self.endpoint_observations = {}
        self.row_sources = {}

    def source(self, endpoint, value, cached, fetched_at):
        # Older persisted cache has no trustworthy GET time. Keep it unknown;
        # reporting the cached value again must not invent a newer observation.
        try: fetched_at = utc(fetched_at) if isinstance(fetched_at, str) else None
        except (ValueError, TypeError, AttributeError): fetched_at = None
        observation = {'endpoint': endpoint, 'cache_hit': cached, 'first_fetch_at': fetched_at,
                       'time_status': 'known' if fetched_at is not None else 'unknown_legacy_cache'}
        self.endpoint_observations[endpoint] = observation
        rows = value if isinstance(value, list) else [value]
        for row in rows:
            self.row_sources.setdefault(fingerprint(row), {})[endpoint] = observation
        return observation

    def transport(self, endpoint):
        self.fresh_requests += 1
        self.calls.append(endpoint)
        if self.fixture is not None:
            return copy.deepcopy(self.fixture.get('routes', {}).get(endpoint,
                {'error': 'fixture route missing: ' + endpoint, 'http_status': 404}))
        proc = subprocess.run(['gh', 'api', '--hostname', 'github.com', '--method', 'GET',
                               '--include', endpoint], capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=60)
        raw = proc.stdout.replace('\r\n', '\n')
        headers = {}
        status = None
        # gh --include emits one HTTP header block, followed by the JSON body.
        if raw.startswith('HTTP/') and '\n\n' in raw:
            block, raw = raw.split('\n\n', 1)
            match = re.match(r'HTTP/\S+\s+(\d+)', block)
            status = int(match.group(1)) if match else None
            for line in block.splitlines()[1:]:
                if ':' in line:
                    key, value = line.split(':', 1)
                    headers[key.strip().lower()] = value.strip()
        if proc.returncode:
            # Tokens are never read or logged; retain only CLI's bounded diagnostic.
            return {'error': proc.stderr[-2000:] or 'GitHub GET failed',
                    'http_status': status, 'headers': headers}
        try:
            return json.loads(raw)
        except ValueError:
            return {'error': 'invalid JSON response', 'http_status': status, 'headers': headers}

    def get(self, endpoint, validator, *, refresh=False):
        if not isinstance(endpoint, str) or endpoint.startswith(('-', '/', 'http:','https:')):
            raise ValueError('Only internal GitHub API paths are accepted')
        if not refresh and endpoint in self.cache:
            value = copy.deepcopy(self.cache[endpoint])
            if validator(value):
                self.cache_hits += 1
                source = self.source(endpoint, value, True, self.cache_observed_at.get(endpoint))
                return {'ok': True, 'value': value, 'attempts': 0, 'cache_hit': True,
                        'source_observation': source}
            raise ValueError('Invalid successful cache entry; preserve state for review')
        result = read_request(lambda: self.transport(endpoint), validator=validator)
        if result['ok']:
            fetched_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
            result['source_observation'] = self.source(endpoint, result['value'], False, fetched_at)
            if not refresh:
                self.cache[endpoint] = copy.deepcopy(result['value'])
                self.cache_observed_at[endpoint] = fetched_at
        return result

    def pages(self, endpoint, validator=lambda row: isinstance(row, dict)):
        rows = []
        separator = '&' if '?' in endpoint else '?'
        for page in range(1, self.max_pages + 1):
            result = self.get(endpoint + separator + urlencode({'per_page': 100, 'page': page}),
                              lambda value: isinstance(value, list) and all(validator(row) for row in value))
            if not result['ok']:
                return dict(result, partial_rows=rows)
            rows.extend(result['value'])
            if len(result['value']) < 100:
                return {'ok': True, 'value': rows}
        return {'ok': False, 'error': {'kind': 'pagination_limit', 'message': 'Incomplete pagination'},
                'partial_rows': rows}

    def checks(self, endpoint):
        rows = []
        total = None
        for page in range(1, self.max_pages + 1):
            result = self.get(endpoint + '?' + urlencode({'per_page': 100, 'page': page}),
                lambda v: isinstance(v, dict) and isinstance(v.get('check_runs'), list)
                and all(isinstance(row, dict) for row in v['check_runs'])
                and isinstance(v.get('total_count'), int) and v['total_count'] >= 0)
            if not result['ok']: return result
            value = result['value']
            if total is None: total = value['total_count']
            if value['total_count'] != total:
                return {'ok': False, 'error': {'kind': 'changed_during_pagination',
                                             'message': 'Check run inventory changed while paging'}}
            rows.extend(value['check_runs'])
            if len(rows) == total:
                return {'ok': True, 'value': {'total_count': total, 'check_runs': rows}}
            if len(value['check_runs']) < 100 or len(rows) > total:
                return {'ok': False, 'error': {'kind': 'invalid_response', 'message': 'Incomplete check runs'}}
        return {'ok': False, 'error': {'kind': 'pagination_limit', 'message': 'Incomplete check run pagination'}}


def valid_issue(row):
    return (isinstance(row, dict) and isinstance(row.get('number'), int)
            and isinstance(row.get('updated_at'), str) and row.get('state') in {'open', 'closed'})


def valid_comment(row):
    return isinstance(row, dict) and isinstance(row.get('id'), int) and isinstance(row.get('updated_at'), str)


def initial_state(identity, cutoff, since, previous):
    cursors = {}
    provenance = {'initialization': previous is None}
    if previous is not None:
        original = load(previous)
        provenance.update({'previous_receipt_sha256': digest(previous), 'previous_receipt_imported_subset': True})
        source = original.get('repositories', {})
        for name, github_id in identity['repositories'].items():
            row = source.get(name)
            if not isinstance(row, dict) or row.get('github_id') != github_id:
                raise ValueError('Previous receipt repository/id mismatch: ' + name)
            values = {category: utc(row[field]) for category, field in FIELDS.items()}
            if any(stamp(value) > stamp(cutoff) for value in values.values()):
                raise ValueError('Cutoff precedes a previous successful cursor')
            cursors[name] = values
    else:
        if since is None:
            raise ValueError('No prior receipt: explicit --since required for initialization')
        start = utc(since)
        if stamp(start) > stamp(cutoff):
            raise ValueError('since exceeds cutoff')
        cursors = {name: dict.fromkeys(FIELDS, start) for name in identity['repositories']}
    return {'schema_version': 1, 'scope': identity['scope'], 'identity': identity,
            'cursors': cursors, 'provenance': provenance, 'cache': {}, 'window': None}


def scan_repository(reader, name, github_id, scope, starts, cutoff, observed, paused):
    prefix = 'repos/' + name
    errors, snapshots, decisions = {}, [], []
    category = {kind: {'complete': True, 'observed_until': cutoff, 'late_updates': False} for kind in FIELDS}

    def take(label, result, kinds):
        if not result['ok']:
            errors[label] = result['error']
            for kind in kinds: category[kind]['complete'] = False
            return result.get('partial_rows', [])
        return result['value']

    def changed_rows(rows, kind):
        selected = []
        for row in rows:
            try:
                updated = stamp(row['updated_at'])
            except (ValueError, TypeError, KeyError):
                category[kind]['complete'] = False
                errors[kind + '_timestamps'] = {'kind': 'invalid_response', 'message': 'Invalid updated_at'}
                continue
            if updated > stamp(cutoff):
                category[kind]['late_updates'] = True
            elif updated >= stamp(starts[kind]):
                selected.append(row)
        return selected

    def detail_times(value):
        # Detail collections are current snapshots, not historical states. Keep
        # any post-cutoff timestamp explicit and hold the status cursor.
        if isinstance(value, list):
            for child in value: detail_times(child)
        elif isinstance(value, dict):
            for key, child in value.items():
                if key in {'updated_at', 'created_at', 'submitted_at', 'completed_at', 'started_at'} and child is not None:
                    try:
                        if stamp(child) > stamp(cutoff): category['status']['late_updates'] = True
                    except (ValueError, TypeError, AttributeError):
                        category['status']['complete'] = False
                        errors['detail_timestamps'] = {'kind': 'invalid_response', 'message': 'Invalid detail timestamp'}
                elif isinstance(child, (dict, list)): detail_times(child)

    metadata = take('metadata', reader.get(prefix, lambda v: isinstance(v, dict)
                    and v.get('id') == github_id and v.get('full_name', '').casefold() == name.casefold()
                    and isinstance(v.get('default_branch'), str)), FIELDS)
    if not isinstance(metadata, dict):
        return {'github_id': github_id, 'errors': errors, 'categories': category,
                'objects': [], 'object_decisions': [], 'verification_complete': False}
    detail_times(metadata)

    branches = take('branches', reader.pages(prefix + '/branches', lambda v: isinstance(v, dict)
                    and isinstance(v.get('name'), str) and isinstance(v.get('commit'), dict)
                    and isinstance(v['commit'].get('sha'), str)), ['status'])
    opened_issues = take('open_issues', reader.pages(prefix + '/issues?state=open&sort=updated&direction=asc', valid_issue), ['status'])
    opened_pulls = take('open_pulls', reader.pages(prefix + '/pulls?state=open&sort=updated&direction=asc', valid_issue), ['status'])
    changed_issues = take('changed_issues', reader.pages(prefix + '/issues?' + urlencode({
        'state': 'all', 'since': starts['issues'], 'sort': 'updated', 'direction': 'asc'}), valid_issue), ['issues'])
    issue_comments = take('issue_comments', reader.pages(prefix + '/issues/comments?' + urlencode({
        'since': starts['issues'], 'sort': 'updated', 'direction': 'asc'}), valid_comment), ['issues'])
    review_comments = take('review_comments', reader.pages(prefix + '/pulls/comments?' + urlencode({
        'since': starts['reviews'], 'sort': 'updated', 'direction': 'asc'}), valid_comment), ['reviews'])
    default = metadata['default_branch']
    commits = take('commits', reader.pages(prefix + '/commits?' + urlencode({
        'sha': default, 'since': starts['activity'], 'until': cutoff}), lambda v: isinstance(v, dict)
        and isinstance(v.get('sha'), str) and isinstance(v.get('commit'), dict)), ['activity'])
    changed_issues = changed_rows(changed_issues, 'issues')
    issue_comments = changed_rows(issue_comments, 'issues')
    review_comments = changed_rows(review_comments, 'reviews')
    for row in opened_issues + opened_pulls:
        try:
            if stamp(row['updated_at']) > stamp(cutoff): category['status']['late_updates'] = True
        except (ValueError, TypeError, KeyError):
            category['status']['complete'] = False
    for row in commits:
        try:
            date = stamp(row['commit']['committer']['date'])
            if date > stamp(cutoff): category['activity']['late_updates'] = True
        except (ValueError, TypeError, KeyError):
            category['activity']['complete'] = False
            errors['commit_timestamps'] = {'kind': 'invalid_response', 'message': 'Missing commit timestamp'}

    def record(kind, identity, version, row, read_complete, details=None):
        key = name + ':' + kind + ':' + identity
        item = {'scope': scope, 'repo': name, 'kind': kind, 'identity': identity,
                'version': version, 'state': row.get('state', 'present'), 'evidence_complete': False}
        verdict = decide_object(item, paused=key in paused)
        sources = [source for source in reader.row_sources.get(fingerprint(row), {}).values()
                   if source['endpoint'] == prefix or source['endpoint'].startswith(prefix + '/')]
        source_times = [source['first_fetch_at'] for source in sources]
        source_time = max(source_times, key=stamp) if source_times and all(source_times) else None
        evidence = {'source': row.get('html_url', 'https://github.com/' + name),
                    'observed_at': source_time, 'reported_at': observed, 'version': version,
                    'source_observations': sources}
        decisions.append(dict(verdict, key=key, evidence=evidence))
        snapshots.append({'key': key, 'kind': kind, 'identity': identity, 'version': version,
                          'snapshot_observed_at': source_time, 'reported_at': observed,
                          'source_observations': sources, 'snapshot_not_historical': True,
                          'read_complete': read_complete, 'business_acceptance': 'unverified',
                          'value': row, 'details': details or {}})

    for row in branches:
        record('branch', row['name'], row['commit']['sha'], row, True)
    pr_by_number = {row['number']: row for row in opened_pulls}
    for row in changed_issues:
        if 'pull_request' in row:
            pr_by_number.setdefault(row['number'], row)
    issues = {row['number']: row for row in opened_issues + changed_issues if 'pull_request' not in row}
    for number, row in issues.items():
        record('issue', str(number), row['updated_at'] + ':' + fingerprint(row), row, True)
    pending = []
    for number, listed in pr_by_number.items():
        details = {}
        detail = reader.get(prefix + '/pulls/' + str(number), lambda v: valid_issue(v)
                            and v['number'] == number and isinstance(v.get('head'), dict)
                            and isinstance(v['head'].get('sha'), str))
        if not detail['ok']:
            errors['pr_' + str(number)] = detail['error']
            pending.append(name + '#' + str(number))
            record('pr', str(number), listed['updated_at'] + ':' + fingerprint(listed), listed, False)
            continue
        row = detail['value']
        detail_times(row)
        head = row['head']['sha']
        details['pr'] = row
        calls = {
            'checks': (prefix + '/commits/' + quote(head, safe='') + '/check-runs', 'checks'),
            'statuses': (prefix + '/commits/' + quote(head, safe='') + '/statuses', 'list'),
            'reviews': (prefix + '/pulls/' + str(number) + '/reviews', 'list'),
            'comments': (prefix + '/issues/' + str(number) + '/comments', 'list'),
        }
        complete = True
        for label, (endpoint, mode) in calls.items():
            if mode == 'checks':
                result = reader.checks(endpoint)
            else:
                result = reader.pages(endpoint)
            details[label] = result
            if result['ok']: detail_times(result['value'])
            if not result['ok']:
                errors['pr_' + str(number) + '_' + label] = result['error']
                complete = False
        if not complete: pending.append(name + '#' + str(number))
        record('pr', str(number), head + ':' + row['updated_at'] + ':' + fingerprint(row), row, complete, details)
    cov = coverage([row['key'] for row in snapshots], decisions)
    return {'github_id': github_id, 'metadata': metadata, 'categories': category, 'errors': errors,
            'objects': snapshots, 'object_decisions': decisions, 'coverage': cov,
            'changed_issues': changed_issues, 'issue_comments': issue_comments,
            'repo_pr_review_comments': review_comments, 'commit_events': commits,
            'pending_detail_objects': pending, 'verification_complete': not errors and not pending
                and all(item['complete'] and not item['late_updates'] for item in category.values()),
            'reported_at': observed}


def run(config_path, output, cutoff, previous_receipt=None, since=None, fixture_path=None):
    config = load(config_path)
    identity = config_identity(config)
    cutoff = utc(cutoff)
    if stamp(cutoff) > datetime.now(timezone.utc): raise ValueError('Future cutoff rejected')
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    state_path = output / 'state.json'
    with run_lock(output / 'run.lock'):
        old_digest = digest(state_path)
        state = load(state_path) if state_path.exists() else initial_state(identity, cutoff, since, previous_receipt)
        if state.get('schema_version') != 1 or state.get('identity') != identity:
            raise ValueError('Scope, repository identity or exclusions changed; explicit migration required')
        transport = 'fixture' if fixture_path else 'github.com GET only'
        if state_path.exists() and state.get('transport') != transport:
            raise ValueError('Transport changed; fixture state cannot become a live baseline')
        state['transport'] = transport
        if previous_receipt is not None and state['provenance'].get('previous_receipt_sha256') != digest(previous_receipt):
            raise ValueError('Previous receipt changed; do not overwrite imported baseline')
        if state.get('window') != cutoff:
            if state.get('window') and stamp(cutoff) < stamp(state['window']):
                raise ValueError('Window regression rejected')
            if any(stamp(value) > stamp(cutoff) for values in state['cursors'].values() for value in values.values()):
                raise ValueError('Cutoff precedes successful cursor')
            state['window'] = cutoff
            state['window_since'] = copy.deepcopy(state['cursors'])
            state['cache'] = {}
            state['cache_observed_at'] = {}
        state.setdefault('cache_observed_at', {})
        reader = Reader(state['cache'], load(fixture_path) if fixture_path else None,
                        config.get('max_pages', 100), state['cache_observed_at'])
        login = reader.get('user', lambda v: isinstance(v, dict) and isinstance(v.get('login'), str), refresh=True)
        if not login['ok']:
            raise RuntimeError('Identity GET failed: ' + json.dumps(login['error']))
        if login['value']['login'].casefold() != identity['expected_login'].casefold():
            raise ValueError('Actual GitHub identity does not match expected_login')
        observed = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        repositories = {}
        observations = {}
        for name, github_id in identity['repositories'].items():
            row = scan_repository(reader, name, github_id, identity['scope'], state['window_since'][name],
                                  cutoff, observed, identity['paused_objects'])
            repositories[name] = row
            observations[name] = row['categories']
        next_state = advance_cursors(state, identity['scope'], cutoff, observations)
        for name, row in repositories.items():
            for category, field in FIELDS.items(): row[field] = next_state['cursors'][name][category]
        run_id = fingerprint({'scope': identity, 'window': cutoff, 'observed_at': observed})[:24]
        receipt = {'schema_version': 1, 'run_id': run_id, 'scope': identity['scope'],
                   'identity': identity, 'fixed_until_utc': cutoff, 'observed_at': observed,
                   'repositories': repositories, 'provenance': state['provenance'],
                   'github_writes': 0, 'fresh_requests': reader.fresh_requests,
                   'cache_hits': reader.cache_hits, 'identity_refresh_requests': 1,
                   'transport': 'fixture' if fixture_path else 'github.com GET only',
                   'request_paths': reader.calls,
                   'endpoint_observations': reader.endpoint_observations,
                   'verification_complete': all(r['verification_complete'] for r in repositories.values())}
        summary = {key: receipt[key] for key in ('run_id', 'scope', 'fixed_until_utc', 'observed_at',
                   'github_writes', 'fresh_requests', 'cache_hits', 'identity_refresh_requests',
                   'transport', 'verification_complete')}
        summary['repositories'] = {name: {'objects': len(row['objects']), 'errors': row['errors'],
             'pending_detail_objects': row.get('pending_detail_objects', []),
             'unverified_business_acceptance': len(row['objects']),
             'cursors': next_state['cursors'][name]} for name, row in repositories.items()}
        # state is the single authority. Derived files carry run_id; an interrupted
        # commit leaves their run_id unmatched until the next safe regeneration.
        next_state['last_run_id'] = run_id
        next_state['receipt'] = receipt
        next_state['summary'] = summary
        safe_save(output / 'receipt.json', receipt)
        safe_save(output / 'summary.json', summary)
        safe_save(state_path, next_state, expected_digest=old_digest)
        return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--cutoff', required=True)
    parser.add_argument('--previous-receipt')
    parser.add_argument('--since')
    parser.add_argument('--fixture', help='JSON route values only; no network')
    args = parser.parse_args(argv)
    try:
        result = run(args.config, args.output, args.cutoff, args.previous_receipt, args.since, args.fixture)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as error:
        print(json.dumps({'status': 'blocked', 'error': str(error), 'github_writes': 0}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['verification_complete'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
