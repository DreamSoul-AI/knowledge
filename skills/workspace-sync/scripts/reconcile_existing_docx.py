"""Read existing Feishu pairs and report changed outcomes without writing documents."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

SUCCESS = {'downloaded', 'reused'}
NATIVE_RESOURCE = {
    'whiteboard', 'img', 'attachment', 'file', 'sheet', 'bitable', 'task',
    'synced_reference', 'addon', 'add-on', 'add-ons', 'source', 'mindnote',
    'video', 'audio', 'iframe', 'readonly-block', 'diagram', 'embed'
}


def read(path):
    return json.loads(path.read_bytes())


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def under(root, value):
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('path escapes requested root')
    return path


def whole_document(url, token):
    link = urlsplit(url)
    return (link.scheme == 'https' and bool(link.hostname) and not link.fragment and not link.query
            and link.path.rstrip('/').split('/')[-2:] == ['docx', token])


def snapshot(path, token):
    reply = read(path)
    doc = reply['data']['document']
    if (reply.get('ok') is not True or reply.get('identity') != 'user'
            or doc.get('document_id') != token or not isinstance(doc.get('revision_id'), int)
            or not isinstance(doc.get('content'), str)):
        raise ValueError('unverified original or revision')
    refs = doc.get('reference_map', reply['data'].get('reference_map', {}))
    payload = [doc['content'], refs]
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
    body = ElementTree.fromstring('<root>' + doc['content'] + '</root>')
    native = any(n.tag.rsplit('}', 1)[-1] in NATIVE_RESOURCE for n in body.iter())
    return doc['revision_id'], hashlib.sha256(canonical).hexdigest(), native or bool(set(refs) - {'comments', 'cite'})


def compare(key, entry, pair, observed, workspace, receipt_root):
    token = key.removeprefix('docx:')
    summary = {'key': key}
    if entry.get('type') != 'docx' or entry.get('token') != token:
        return {**summary, 'status': 'unverified_identity'}
    if not whole_document(pair['url'], token):
        return {**summary, 'status': 'block_reference_or_unverified_pair'}
    local_path = pair['local_path']
    current_local = hash_file(under(workspace, local_path))
    current_revision, current_remote, native = snapshot(Path(observed), token)
    summary.update(local_sha256=current_local, remote_snapshot_sha256=current_remote,
                   current_revision=current_revision)
    prior = entry.get('last_success') or entry.get('last_result') or {}
    if prior.get('status') not in SUCCESS or prior.get('verified_path') != local_path:
        return {**summary, 'status': 'needs_verified_baseline'}
    receipt = under(receipt_root, prior['evidence'])
    proof = read(receipt)
    if (proof.get('key') != key or proof.get('status') not in SUCCESS
            or proof.get('local_path') != local_path
            or proof.get('local_sha256') != prior.get('local_sha256')
            or proof.get('source_revision') != prior.get('source_revision')
            or not proof.get('local_sha256')):
        return {**summary, 'status': 'needs_verified_baseline'}
    remote = receipt.with_name('remote-xml.json')
    hashes = proof.get('origin_layout') or proof.get('source_notes') or {}
    if not remote.is_file() or hashes.get(remote.name) != hash_file(remote):
        return {**summary, 'status': 'needs_verified_baseline'}
    prior_revision, old_remote, baseline_native = snapshot(remote, token)
    if prior_revision != proof['source_revision'] or current_revision < prior_revision:
        return {**summary, 'status': 'unverified_revision'}
    summary['baseline'] = [str(prior_revision), proof['local_sha256'], old_remote]
    if native or baseline_native:
        return {**summary, 'status': 'needs_native_resource_verification'}
    changes = current_local != proof['local_sha256'], current_remote != old_remote
    status = {
        (False, False): 'unchanged',
        (True, False): 'local_changed',
        (False, True): 'remote_changed',
        (True, True): 'both_changed'
    }[changes]
    return {**summary, 'status': status}


def reconcile(data):
    state, pairs = data['state'], data['pairs']
    workspace, receipt_root = Path(data['workspace']), Path(data['receipt_root'])
    previous = data.get('previous', {})
    report, next_run = [], dict(previous)
    for key, pair in pairs.items():
        if not key.startswith('docx:'):
            continue
        if key not in data['observations']:
            report.append({'key': key, 'status': 'no_fresh_observation', 'new': False})
            continue
        try:
            result = compare(key, state['objects'][key], pair, data['observations'][key], workspace, receipt_root)
        except (KeyError, ValueError, OSError, TypeError, ElementTree.ParseError) as error:
            result = {'key': key, 'status': 'observation_unverified', 'error': str(error)}
        # Remote revisions can advance while the verified structure remains equal.
        signature = {k:v for k,v in result.items() if k not in {'current_revision', 'error'}}
        result['new'] = result['status'] != 'unchanged' and previous.get(key) != signature
        next_run[key] = signature
        report.append(result)
    for exception_id in data.get('closed_exceptions', {}):
        report.append({'key': exception_id, 'status': 'closed_exception', 'new': False})
    return {'rows': report, 'new_count': sum(row['new'] for row in report), 'next_previous': next_run}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    args = parser.parse_args()
    print(json.dumps(reconcile(read(args.request)), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
