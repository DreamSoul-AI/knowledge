"""Choose read-only document actions from independent local/remote baselines.

This helper never transfers data or updates a baseline. A batch is an explicit
list, not a directory scan. Relative batch paths use the snapshot file's folder.
"""
import argparse
import json
import os
from pathlib import Path


def decide_deleted_remote(direction, local, remote, deletion):
    """Plan an explicitly configured remote-to-local deletion from evidence."""
    if not isinstance(deletion, dict):
        raise ValueError('deletion must be an object')
    mode = deletion.get('mode', 'none')
    if mode == 'none':
        return None
    if mode != 'remote_to_local':
        raise ValueError('deletion mode must be none or remote_to_local')
    if deletion.get('remote_status') == 'present':
        if remote is None:
            return {'action': 'unverified', 'reason': 'present remote object needs a content fingerprint'}
        return None
    if deletion.get('remote_status') != 'deleted':
        return {'action': 'unverified', 'reason': 'remote deletion has not been established'}
    if remote is not None:
        return {'action': 'unverified', 'reason': 'remote fingerprint conflicts with deletion evidence'}
    if direction not in {'download', 'both'}:
        return {'action': 'needs_confirmation', 'reason': 'remote deletion is outside the configured direction'}
    key = deletion.get('remote_key')
    if not isinstance(key, str) or not key or key != deletion.get('paired_remote_key'):
        return {'action': 'unverified', 'reason': 'deletion evidence does not identify the paired object'}
    receipt = deletion.get('source_receipt')
    if not isinstance(receipt, str) or not receipt:
        return {'action': 'unverified', 'reason': 'remote deletion needs a traceable source receipt'}
    if local is None:
        return {'action': 'unchanged', 'remote_status': 'deleted', 'reason': 'paired local file is already absent'}
    if local != deletion.get('expected_local'):
        return {'action': 'conflict', 'reason': 'local content changed after the deletion snapshot'}
    return {'action': 'delete_local', 'reason': 'verified paired deletion permitted by configured policy'}


def decide(direction, local, remote, baseline=None, deletion=None):
    if direction not in {'upload', 'download', 'both'}:
        raise ValueError('direction must be upload, download or both')
    if any(value is not None and (not isinstance(value, str) or not value) for value in (local, remote)):
        raise ValueError('content fingerprints must be nonempty strings or null')
    if deletion is not None:
        result = decide_deleted_remote(direction, local, remote, deletion)
        if result is not None:
            return result
    if baseline is not None:
        if not isinstance(baseline, dict) or any(not isinstance(baseline.get(side), str) or not baseline[side] for side in ('local', 'remote')):
            raise ValueError('baseline needs verified local and remote fingerprints')
        if local is None or remote is None:
            return {'action': 'needs_confirmation', 'reason': 'previously tracked side is missing; no deletion or recreation'}
        local_changed = local != baseline['local']
        remote_changed = remote != baseline['remote']
        if local_changed and remote_changed:
            return {'action': 'conflict', 'reason': 'both sides changed since the verified baseline'}
        if not local_changed and not remote_changed:
            return {'action': 'unchanged', 'reason': 'both sides match the verified baseline'}
        wanted = 'upload' if local_changed else 'download'
    else:
        if (local is None) == (remote is None):
            return {'action': 'needs_confirmation', 'reason': 'no baseline and no unique initial source'}
        wanted = 'upload' if local is not None else 'download'
    if direction not in {wanted, 'both'}:
        return {'action': 'needs_confirmation', 'reason': 'changed/source side is outside the requested direction'}
    return {'action': wanted, 'reason': 'single source or one-sided change permitted by direction'}


def decide_batch(items, base_dir='.', isolate_conflicts=False):
    """Reject ambiguous mappings first, then isolate per-document input errors.

    Each item needs id, local_path, receipt and a caller-verified remote_key.
    remote_key is case-sensitive: cloud identifiers are not Windows paths.
    """
    if not isinstance(items, list) or not items:
        raise ValueError('items must be a nonempty list')
    if not isinstance(isolate_conflicts, bool):
        raise ValueError('isolate_conflicts must be boolean')
    if isolate_conflicts:
        return decide_independent_groups(items, base_dir)
    seen = {field: set() for field in ('id', 'local_path', 'receipt', 'remote_key')}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('each batch item must be an object')
        for field in seen:
            value = item.get(field)
            if not isinstance(value, str) or not value.strip() or value != value.strip() or '\x00' in value:
                raise ValueError(f'each batch item needs a nonempty {field}')
            if field in ('local_path', 'receipt'):
                value = os.path.normcase(str((Path(base_dir) / value).resolve()))
            if value in seen[field]:
                raise ValueError(f'duplicate batch {field}')
            seen[field].add(value)
    for document in seen['local_path']:
        for receipt in seen['receipt']:
            try:
                shared = os.path.commonpath((document, receipt))
            except ValueError:
                continue  # Different drives cannot overlap.
            if shared in (document, receipt):
                raise ValueError('a batch receipt overlaps a local document path')
    results = []
    counts = {}
    for item in items:
        try:
            deletion = item.get('deletion')
            if deletion is not None:
                if not isinstance(deletion, dict):
                    raise ValueError('deletion must be an object')
                if deletion.get('mode') == 'remote_to_local' and deletion.get('remote_key') != item['remote_key']:
                    raise ValueError('deletion evidence does not match batch remote_key')
            result = decide(item['direction'], item['local'], item['remote'], item.get('baseline'), deletion)
        except (KeyError, ValueError, TypeError) as error:
            result = {'action': 'failed', 'reason': str(error)}
        results.append({'id': item['id'], **result})
        counts[result['action']] = counts.get(result['action'], 0) + 1
    return {'items': results, 'counts': counts}


def decide_independent_groups(items, base_dir):
    """Block colliding mappings and their dependants while processing other items."""
    errors = {}
    owners = {field: {} for field in ('id', 'local_path', 'receipt', 'remote_key')}
    normalized = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors[index] = 'each batch item must be an object'
            continue
        values = {}
        for field in owners:
            try:
                value = item[field]
                if not isinstance(value, str) or not value.strip() or value != value.strip() or '\x00' in value:
                    raise ValueError(f'each batch item needs a nonempty {field}')
                if field in ('local_path', 'receipt'):
                    value = os.path.normcase(str((Path(base_dir) / value).resolve()))
                values[field] = value
                owners[field].setdefault(value, []).append(index)
            except (KeyError, ValueError, TypeError) as error:
                errors[index] = str(error)
        normalized[index] = values
    for field, values in owners.items():
        for indices in values.values():
            if len(indices) > 1:
                for index in indices:
                    errors[index] = f'duplicate batch {field}'
    for first, document in normalized.items():
        for second, receipt in normalized.items():
            if 'local_path' not in document or 'receipt' not in receipt:
                continue
            try:
                shared = os.path.commonpath((document['local_path'], receipt['receipt']))
            except ValueError:
                continue
            if shared in (document['local_path'], receipt['receipt']):
                errors[first] = errors[second] = 'a batch receipt overlaps a local document path'
    remaining = set(range(len(items))) - errors.keys()
    resolved = {}
    while remaining:
        advanced = False
        for index in sorted(remaining):
            dependencies = items[index].get('depends_on', [])
            if not isinstance(dependencies, list) or any(not isinstance(dep, str) for dep in dependencies):
                errors[index] = 'depends_on must be a list of item IDs'
            elif any(dep not in owners['id'] or len(owners['id'][dep]) != 1 for dep in dependencies):
                errors[index] = 'dependency is missing or ambiguous'
            else:
                dependency_indices = [owners['id'][dep][0] for dep in dependencies]
                if any(dep in errors for dep in dependency_indices):
                    errors[index] = 'dependency has an unresolved mapping'
                elif any(dep in remaining for dep in dependency_indices):
                    continue
                elif any(resolved[dep]['action'] != 'unchanged' or resolved[dep].get('remote_status') == 'deleted' for dep in dependency_indices):
                    errors[index] = 'dependency has no verified usable completion yet'
                else:
                    resolved[index] = decide_batch([items[index]], base_dir)['items'][0]
            remaining.remove(index)
            advanced = True
        if not advanced:
            for index in remaining:
                errors[index] = 'dependency cycle needs a coordinated identity plan'
            break
    results = []
    counts = {}
    for index, item in enumerate(items):
        identity = item.get('id', f'item-{index}') if isinstance(item, dict) else f'item-{index}'
        result = {'id': identity, 'action': 'failed', 'reason': errors[index]} if index in errors else resolved[index]
        results.append(result)
        counts[result['action']] = counts.get(result['action'], 0) + 1
    return {'items': results, 'counts': counts}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', help='JSON with direction/local/remote/baseline, or an explicit items list')
    args = parser.parse_args()
    try:
        path = Path(args.snapshot).resolve()
        with path.open(encoding='utf-8') as stream:
            snapshot = json.load(stream)
        if not isinstance(snapshot, dict):
            raise ValueError('snapshot must be an object')
        if 'items' in snapshot:
            if {'direction', 'local', 'remote', 'baseline'} & snapshot.keys():
                raise ValueError('do not mix single-document fields with items')
            result = decide_batch(snapshot['items'], path.parent, snapshot.get('isolate_conflicts', False))
        else:
            result = decide(snapshot['direction'], snapshot['local'], snapshot['remote'], snapshot.get('baseline'), snapshot.get('deletion'))
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')
