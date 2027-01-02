"""Closeout regressions: local evidence and reports only."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from maintenance_runtime import classify_source_branch, closeout_coverage


class CloseoutTests(unittest.TestCase):
    def branch(self, head='old', **extra):
        return classify_source_branch('Example/Repo', 'feature', head,
            [{'number': 7, 'merged_at': '2027-01-01T00:00:00Z',
              'head': {'sha': head, 'ref': 'feature'}}], **extra)

    def row(self, **extra):
        value = dict(key='Example/Repo:feature', version='old', state='preserved',
                     reason='Protected by an explicit current policy', evidence='receipt.json',
                     disposition_verified=True)
        value.update(extra)
        return value

    def report(self, rows, **extra):
        return closeout_coverage({'Example/Repo:feature': 'old'}, rows,
                                 read_complete=extra.get('read_complete', True))

    def test_exact_pr_is_retained_without_claiming_closeout(self):
        decision = self.branch()
        self.assertEqual(decision['merged_prs'], [7])
        self.assertEqual(decision['state'], 'needs_followup')

    def test_missing_historical_head_does_not_crash_or_prove_reception(self):
        result = classify_source_branch('Example/Repo', 'feature', 'old',
            [{'number': 7, 'merged_at': '2027-01-01T00:00:00Z', 'head': None}])
        self.assertEqual(result['merged_prs'], [])
        self.assertEqual(result['state'], 'needs_followup')

    def test_checkout_or_unbound_use_is_not_verified_use(self):
        for usage in ({'verified': True, 'in_use': True},
                      {'repo': 'Example/Repo', 'branch': 'feature', 'head': 'old', 'checked_out': True}):
            self.assertEqual(self.branch(usage=usage)['state'], 'needs_followup')

    def test_verified_use_must_match_current_head(self):
        usage = dict(repo='Example/Repo', branch='feature', head='old', verified=True, in_use=True)
        self.assertEqual(self.branch(usage=usage)['state'], 'preserved')
        self.assertEqual(self.branch('new', usage=usage)['state'], 'needs_followup')

    def test_deleted_exact_head_reused_but_not_new_head(self):
        action = dict(repo='Example/Repo', branch='feature', head='old', status='verified_deleted')
        self.assertEqual(self.branch(verified_actions=[action])['state'], 'already_done')
        self.assertEqual(self.branch('new', verified_actions=[action])['state'], 'needs_followup')

    def test_product_name_or_pending_release_does_not_preserve(self):
        for repo in ('Example/cpu-tool', 'Example/Other'):
            result = classify_source_branch(repo, 'feature', 'old', [])
            self.assertEqual(result['state'], 'needs_followup')

    def test_complete_reads_do_not_finish_pending_objects(self):
        for state in ('needs_followup', 'unverified', 'eligible', 'unknown', 'preview'):
            result = self.report([self.row(state=state)])
            self.assertFalse(result['maintenance_complete'])
            self.assertEqual(result['status'], 'collection_complete_maintenance_followups_pending')

    def test_preserved_label_alone_does_not_finish(self):
        self.assertFalse(self.report([self.row(disposition_verified=False)])['maintenance_complete'])
        self.assertTrue(self.report([self.row()])['maintenance_complete'])

    def test_missing_extra_stale_and_failed_reads_do_not_finish(self):
        for rows in ([], [self.row(version='new')], [self.row(), self.row(key='extra')]):
            self.assertFalse(self.report(rows)['maintenance_complete'])
        self.assertEqual(self.report([self.row()], read_complete=False)['status'], 'collection_incomplete')

    def test_duplicate_or_empty_evidence_is_rejected(self):
        for rows in ([self.row(), self.row()], [self.row(evidence=[])], [self.row(reason=' ')]):
            with self.assertRaises(ValueError): self.report(rows)

    def test_cli_reports_pending_with_no_other_file_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'reviewed.json'
            path.write_text(json.dumps(dict(expected={'Example/Repo:feature': 'old'},
                decisions=[self.row(state='needs_followup')], read_complete=True)), encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'maintenance_closeout.py'),
                                     '--input', str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(json.loads(result.stdout)['maintenance_complete'])
            self.assertEqual([p.name for p in Path(directory).iterdir()], ['reviewed.json'])


if __name__ == '__main__':
    unittest.main()
