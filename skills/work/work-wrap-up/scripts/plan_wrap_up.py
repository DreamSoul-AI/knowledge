"""Read an explicit wrap-up receipt manifest and propose actions; never execute them."""
import argparse
import json
from pathlib import Path

KINDS = {'summary', 'log', 'sync', 'message', 'handoff', 'runtime', 'git'}
STATES = {'pending', 'verified', 'skipped', 'failed', 'unknown'}


def plan(data):
    if not isinstance(data, dict) or not isinstance(data.get('run_id'), str) or not data['run_id'].strip():
        raise ValueError('run_id must identify this wrap-up round')
    scope = data.get('scope')
    if (not isinstance(scope, dict) or not isinstance(scope.get('cutoff'), str) or not scope['cutoff'].strip()
            or not isinstance(scope.get('sources'), list) or not scope['sources']
            or any(not isinstance(s, str) or not s.strip() for s in scope['sources'])):
        raise ValueError('scope needs the confirmed cutoff and explicit sources')
    if type(data.get('stop_requested', False)) is not bool:
        raise ValueError('stop_requested must be a boolean')
    items = data.get('items')
    if not isinstance(items, list):
        raise ValueError('items must be an explicit list')
    by_id = {}
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id'].strip():
            raise ValueError('every item needs its existing operation/business identity')
        if item['id'] in by_id:
            raise ValueError('duplicate item identity')
        if item.get('kind') not in KINDS or item.get('state') not in STATES:
            raise ValueError('invalid kind or receipt state')
        if not isinstance(item.get('depends_on', []), list) or any(not isinstance(k, str) for k in item.get('depends_on', [])):
            raise ValueError('depends_on must contain item IDs')
        for flag in ['authorized', 'external', 'attempted', 'essential_tail', 'owned_this_round']:
            if flag in item and type(item[flag]) is not bool:
                raise ValueError(f'{flag} must be a boolean')
        if item['state'] == 'verified' and (not isinstance(item.get('evidence'), list) or not item['evidence'] or any(not isinstance(e, str) or not e.strip() for e in item['evidence'])):
            raise ValueError('verified requires explicit readback evidence')
        if item['state'] == 'skipped' and not item.get('reason'):
            raise ValueError('skipped requires the reason this operation is unnecessary')
        by_id[item['id']] = item
    visiting, visited = set(), set()

    def check(key):
        if key not in by_id:
            raise ValueError('dependency is outside the explicit manifest')
        if key in visiting:
            raise ValueError('dependency cycle')
        if key in visited:
            return
        visiting.add(key)
        for dependency in by_id[key].get('depends_on', []):
            check(dependency)
        visiting.remove(key)
        visited.add(key)
    for key in by_id:
        check(key)
    results = []
    for item in items:
        state, kind = item['state'], item['kind']
        if state == 'verified':
            action, reason = 'reuse', 'reuse actual readback; do not repeat the operation'
        elif state == 'skipped':
            action, reason = 'skip', item['reason']
        elif item.get('external') and (state in {'unknown', 'failed'} or item.get('attempted', False)):
            action, reason = 'read_back', 'check the real object before considering another external write'
        elif data.get('stop_requested') and kind != 'runtime' and not item.get('essential_tail', False):
            action, reason = 'preserve', 'stop request: preserve this unfinished branch instead of starting work'
        elif kind == 'runtime' and item.get('owned_this_round') is not True:
            action, reason = 'blocked', 'do not stop shared or unverified-ownership work'
        elif any(by_id[d]['state'] not in {'verified', 'skipped'} for d in item.get('depends_on', [])):
            action, reason = 'blocked', 'a real dependency has not been verified'
        elif not item.get('authorized', False):
            action, reason = 'needs_authorization', 'the manifest or skill does not grant execution permission'
        elif state in {'failed', 'unknown'}:
            action, reason = 'inspect', 'preserve the failure and determine the safe next step'
        else:
            action, reason = 'run', 'use the existing skill under its own execution and verification rules'
        results.append({'id': item['id'], 'kind': kind, 'action': action, 'reason': reason})
    if data.get('stop_requested'):
        results.sort(key=lambda r: r['kind'] != 'runtime')
    return {'run_id': data['run_id'], 'complete': all(r['action'] in {'reuse', 'skip'} for r in results), 'actions': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.manifest.read_text(encoding='utf-8-sig')))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f'Invalid wrap-up manifest: {error}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
