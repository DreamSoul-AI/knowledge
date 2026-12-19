"""Regressions for explicit deletion decisions and independent batch progress."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/work/document-sync/scripts/sync_state.py'
SPEC = importlib.util.spec_from_file_location('sync_state', SCRIPT)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


def evidence(**changes):
    result = {
        'mode': 'remote_to_local', 'remote_status': 'deleted',
        'remote_key': 'docx:synthetic', 'paired_remote_key': 'docx:synthetic',
        'source_receipt': 'synthetic-deletion.json', 'expected_local': 'current'
    }
    result.update(changes)
    return result


def item(name, **changes):
    result = {
        'id': name, 'local_path': name + '.md', 'receipt': name + '.json',
        'remote_key': 'docx:' + name, 'direction': 'download',
        'local': 'old', 'remote': 'new', 'baseline': {'local': 'old', 'remote': 'old'}
    }
    result.update(changes)
    return result


class SyncDecisions(unittest.TestCase):
    def test_original_missing_side_still_needs_a_policy(self):
        result = SYNC.decide('both', 'current', None, {'local': 'current', 'remote': 'old'})
        self.assertEqual(result['action'], 'needs_confirmation')

    def test_authorized_verified_deletion_is_actionable(self):
        self.assertEqual(SYNC.decide('download', 'current', None, deletion=evidence())['action'], 'delete_local')

    def test_unreadable_or_missing_is_not_confirmed_deletion(self):
        for status in ('permission_denied', 'network_error', 'missing', 'unknown'):
            with self.subTest(status=status):
                result = SYNC.decide('download', 'current', None, deletion=evidence(remote_status=status))
                self.assertEqual(result['action'], 'unverified')

    def test_identity_receipt_and_current_content_are_checked(self):
        cases = [({'paired_remote_key': 'docx:other'}, 'unverified'),
                 ({'source_receipt': ''}, 'unverified'),
                 ({'expected_local': 'old'}, 'conflict')]
        for changes, action in cases:
            with self.subTest(changes=changes):
                self.assertEqual(SYNC.decide('download', 'current', None, deletion=evidence(**changes))['action'], action)

    def test_absent_local_is_idempotent(self):
        self.assertEqual(SYNC.decide('download', None, None, deletion=evidence())['action'], 'unchanged')

    def test_inconsistent_remote_or_wrong_direction_cannot_delete(self):
        self.assertEqual(SYNC.decide('download', 'current', 'remote-present', deletion=evidence())['action'], 'unverified')
        self.assertEqual(SYNC.decide('upload', 'current', None, deletion=evidence())['action'], 'needs_confirmation')

    def test_strict_batch_existing_contract_is_preserved(self):
        with self.assertRaises(ValueError):
            SYNC.decide_batch([item('a'), item('b', local_path='a.md')])

    def test_collision_does_not_block_an_independent_item(self):
        result = SYNC.decide_batch([item('a'), item('b', local_path='a.md'), item('c')], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['failed', 'failed', 'download'])

    def test_receipt_document_overlap_blocks_both_sides(self):
        result = SYNC.decide_batch([item('a'), item('b', receipt='a.md'), item('c')], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['failed', 'failed', 'download'])

    def test_failed_mapping_blocks_dependants_only(self):
        result = SYNC.decide_batch([item('a'), item('b', local_path='a.md'), item('c', depends_on=['a']), item('d')], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['failed', 'failed', 'failed', 'download'])

    def test_cycles_and_unknown_dependencies_are_reported(self):
        result = SYNC.decide_batch([item('a', depends_on=['b']), item('b', depends_on=['a']), item('c', depends_on=['missing']), item('d')], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['failed', 'failed', 'failed', 'download'])

    def test_bad_item_still_reserves_every_valid_mapping_field(self):
        bad = item('a', receipt='a.md')
        other = item('b', local_path='a.md')
        result = SYNC.decide_batch([bad, other, item('c', depends_on=['b']), item('d')], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['failed', 'failed', 'failed', 'download'])

    def test_dependency_plan_does_not_count_as_execution(self):
        upstreams = [item('a'), item('a', local='current', remote=None, deletion=evidence(remote_key='docx:a', paired_remote_key='docx:a'))]
        for upstream in upstreams:
            with self.subTest(action=upstream):
                result = SYNC.decide_batch([upstream, item('b', depends_on=['a']), item('c')], isolate_conflicts=True)
                self.assertEqual(result['items'][1]['action'], 'failed')
                self.assertEqual(result['items'][2]['action'], 'download')

    def test_verified_usable_unchanged_dependency_allows_planning(self):
        result = SYNC.decide_batch([item('a', remote='old'), item('b', depends_on=['a'])], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['unchanged', 'download'])

    def test_absent_deleted_dependency_is_not_a_usable_input(self):
        upstream = item('a', local=None, remote=None, deletion=evidence(remote_key='docx:a', paired_remote_key='docx:a'))
        result = SYNC.decide_batch([upstream, item('b', depends_on=['a']), item('c')], isolate_conflicts=True)
        self.assertEqual([v['action'] for v in result['items']], ['unchanged', 'failed', 'download'])

    def test_present_without_remote_fingerprint_is_unverified(self):
        self.assertEqual(SYNC.decide('both', 'current', None, deletion=evidence(remote_status='present'))['action'], 'unverified')

    def test_batch_deletion_cannot_use_another_object_receipt(self):
        result = SYNC.decide_batch([item('a', local='current', remote=None, deletion=evidence())], isolate_conflicts=True)
        self.assertEqual(result['items'][0]['action'], 'failed')

    def test_cli_decision_does_not_remove_the_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'input.md'
            source.write_text('keep original', encoding='utf8')
            request = root / 'snapshot.json'
            request.write_text(json.dumps({'direction': 'download', 'local': 'current', 'remote': None, 'deletion': evidence()}), encoding='utf8')
            result = subprocess.run([sys.executable, '-B', str(SCRIPT), str(request)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['action'], 'delete_local')
            self.assertEqual(source.read_text(encoding='utf8'), 'keep original')


if __name__ == '__main__':
    unittest.main()
