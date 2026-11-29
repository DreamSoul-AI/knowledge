import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from check_snapshots import inspect_batch


class SnapshotChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.write('local.md', 'base\n')
        self.write('base.md', 'base\n')
        self.cloud('remote.json', 'doc-a', 'export\n', 12)
        self.cloud('base.json', 'doc-a', 'export\n', 11)
        self.item = {
            'id': 'a', 'document_id': 'doc-a', 'local_path': 'local.md',
            'cloud_snapshot': 'remote.json',
            'baseline': {'local_path': 'base.md', 'cloud_snapshot': 'base.json'},
        }

    def write(self, name, text):
        (self.root / name).write_bytes(text.encode('utf-8'))

    def cloud(self, name, document_id, content, revision, **extra):
        value = {'ok': True, 'identity': 'user', 'data': {'document': {
            'document_id': document_id, 'content': content, 'revision_id': revision}}}
        value.update(extra)
        self.write(name, json.dumps(value))

    def inspect(self, item=None):
        return inspect_batch([item or self.item], self.root)['items'][0]

    def fingerprints(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.root.iterdir() if p.is_file()}

    def test_content_matrix_and_revision_are_separate(self):
        self.assertEqual(self.inspect()['status'], 'unchanged')
        self.assertTrue(self.inspect()['remote_revision_changed'])
        self.write('local.md', 'changed\r\n')
        self.assertEqual(self.inspect()['status'], 'local_changed')
        self.write('local.md', 'base\r\n')
        self.cloud('remote.json', 'doc-a', 'remote addition\n', 13)
        self.assertEqual(self.inspect()['status'], 'remote_changed')
        self.write('local.md', 'local addition\n')
        self.assertEqual(self.inspect()['status'], 'both_changed')

    def test_repeated_conflict_keeps_inputs_and_baseline(self):
        self.write('local.md', 'limit=8\n')
        self.cloud('remote.json', 'doc-a', 'limit=16\n', 13)
        before = self.fingerprints()
        first = self.inspect()
        self.assertEqual(first['status'], 'both_changed')
        self.assertEqual(first, self.inspect())
        self.assertEqual(before, self.fingerprints())

    def test_wrong_object_failed_user_read_and_missing_snapshot_are_unverified(self):
        self.cloud('remote.json', 'other-object', 'export\n', 12)
        self.assertEqual(self.inspect()['status'], 'unverified')
        self.cloud('remote.json', 'doc-a', 'export\n', 12, identity='bot')
        self.assertEqual(self.inspect()['status'], 'unverified')
        self.cloud('remote.json', 'doc-a', 'export\n', 12, ok=False)
        self.assertEqual(self.inspect()['status'], 'unverified')
        (self.root / 'remote.json').unlink()
        self.assertEqual(self.inspect()['status'], 'unverified')

    def test_no_baseline_is_not_unchanged(self):
        item = copy.deepcopy(self.item)
        del item['baseline']
        self.assertEqual(self.inspect(item)['status'], 'no_verified_baseline')

    def test_ambiguous_pairing_is_rejected_before_batch(self):
        duplicate = copy.deepcopy(self.item)
        duplicate['id'] = 'b'
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            inspect_batch([self.item, duplicate], self.root)


if __name__ == '__main__':
    unittest.main()
