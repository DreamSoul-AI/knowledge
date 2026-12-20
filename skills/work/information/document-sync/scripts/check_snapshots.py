"""Compare explicitly listed Markdown snapshots without performing any transfer."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from sync_state import decide


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def local_fingerprint(path):
    return sha256(path.read_bytes().replace(b'\r\n', b'\n'))


def cloud_snapshot(path, expected_id):
    response = json.loads(path.read_bytes())
    if not isinstance(response, dict) or response.get('ok') is not True or response.get('identity') != 'user':
        raise ValueError('Cloud snapshot must be from a successful Feishu user read')
    document = response['data']['document']
    if document.get('document_id') != expected_id:
        raise ValueError('Cloud document ID does not match the configured pairing')
    if not isinstance(document.get('content'), str) or not isinstance(document.get('revision_id'), int):
        raise ValueError('Cloud snapshot must contain a Markdown export and revision')
    return sha256(document['content'].encode('utf-8')), document['revision_id']


def inspect_item(item, directory):
    expected_id = item['document_id']
    local = local_fingerprint(directory / item['local_path'])
    remote, revision = cloud_snapshot(directory / item['cloud_snapshot'], expected_id)
    result = {'scope': 'markdown', 'local_sha256': local, 'remote_sha256': remote,
              'remote_revision': revision}
    previous = item.get('baseline')
    if previous is None:
        return {**result, 'status': 'no_verified_baseline'}
    before_local = local_fingerprint(directory / previous['local_path'])
    before_remote, before_revision = cloud_snapshot(directory / previous['cloud_snapshot'], expected_id)
    action = decide('both', local, remote, {'local': before_local, 'remote': before_remote})['action']
    status = {'unchanged': 'unchanged', 'upload': 'local_changed',
              'download': 'remote_changed', 'conflict': 'both_changed'}[action]
    return {
        **result, 'status': status,
        'baseline_local_sha256': before_local, 'baseline_remote_sha256': before_remote,
        'baseline_remote_revision': before_revision, 'remote_revision_changed': revision != before_revision,
    }


def inspect_batch(items, directory):
    if not isinstance(items, list) or not items:
        raise ValueError('The checks file must provide a nonempty items list')
    seen_ids, seen_documents, seen_paths = set(), set(), set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Each item must be an object')
        for name in ('id', 'document_id', 'local_path', 'cloud_snapshot'):
            value = item.get(name)
            if not isinstance(value, str) or not value or value.strip() != value or '\0' in value:
                raise ValueError(f'Each item needs a nonempty {name}')
        local_path = (directory / item['local_path']).resolve()
        if item['id'] in seen_ids or item['document_id'] in seen_documents or local_path in seen_paths:
            raise ValueError('Duplicate local path, document ID or item ID in checks')
        seen_ids.add(item['id'])
        seen_documents.add(item['document_id'])
        seen_paths.add(local_path)

    observed = []
    for item in items:
        try:
            result = inspect_item(item, directory)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            result = {'status': 'unverified', 'reason': str(error)}
        observed.append({'id': item['id'], 'document_id': item['document_id'], **result})
    return {'items': observed, 'counts': dict(Counter(item['status'] for item in observed))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checks', type=Path, help='JSON file with an explicit items list')
    args = parser.parse_args()
    try:
        checks = args.checks.resolve()
        manifest = json.loads(checks.read_bytes())
        print(json.dumps(inspect_batch(manifest['items'], checks.parent), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')
