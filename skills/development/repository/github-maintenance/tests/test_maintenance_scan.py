"""Portable, offline regressions for the installed read-only maintenance CLI."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
from datetime import datetime, timezone, timedelta

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import maintenance_scan as scan

SINCE = '2027-01-01T00:00:00Z'
CUTOFF = '2027-01-01T01:00:00Z'


def page(path): return path + ('&' if '?' in path else '?') + 'per_page=100&page=1'


def fixture_for(repos=('o/one', 'o/two')):
    config = {'scope': 'test', 'expected_login': 'tester',
              'repositories': [{'full_name': name, 'github_id': index + 1} for index, name in enumerate(repos)],
              'excluded_repos': ['o/excluded'], 'paused_objects': []}
    routes = {'user': {'login': 'tester'}}
    for index, name in enumerate(repos):
        p = 'repos/' + name
        routes[p] = {'id': index + 1, 'full_name': name, 'default_branch': 'main'}
        for path in [p + '/branches', p + '/issues?state=open&sort=updated&direction=asc',
                     p + '/pulls?state=open&sort=updated&direction=asc',
                     p + '/issues?' + urlencode({'state': 'all', 'since': SINCE, 'sort': 'updated', 'direction': 'asc'}),
                     p + '/issues/comments?' + urlencode({'since': SINCE, 'sort': 'updated', 'direction': 'asc'}),
                     p + '/pulls/comments?' + urlencode({'since': SINCE, 'sort': 'updated', 'direction': 'asc'}),
                     p + '/commits?' + urlencode({'sha': 'main', 'since': SINCE, 'until': CUTOFF})]:
            routes[page(path)] = []
    return config, {'routes': routes}


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.config, self.fixture = fixture_for()
        self.cp, self.fp = self.root / 'config.json', self.root / 'fixture.json'
        self.output = self.root / 'output'

    def tearDown(self): self.temp.cleanup()

    def write(self, path, value): path.write_text(json.dumps(value), encoding='utf-8')

    def execute(self, previous=None, cutoff=CUTOFF, fixture=True):
        self.write(self.cp, self.config)
        self.write(self.fp, self.fixture)
        return scan.run(self.cp, self.output, cutoff, previous_receipt=previous,
                        since=SINCE, fixture_path=self.fp if fixture else None)

    def state(self): return scan.load(self.output / 'state.json')

    def test_two_repositories_failure_then_only_failed_read(self):
        target = page('repos/o/two/issues?state=open&sort=updated&direction=asc')
        self.fixture['routes'][target] = {'error': 'HTTP 403 forbidden', 'http_status': 403}
        first = self.execute()
        self.assertFalse(first['verification_complete'])
        self.assertEqual(self.state()['cursors']['o/two']['status'], SINCE)
        self.assertEqual(self.state()['cursors']['o/one']['status'], CUTOFF)
        self.fixture['routes'][target] = []
        second = self.execute()
        self.assertTrue(second['verification_complete'])
        self.assertEqual(second['fresh_requests'], 2)  # identity + failed GET
        third = self.execute()
        self.assertEqual(third['fresh_requests'], 1)  # identity only
        self.assertGreater(third['cache_hits'], 0)

    def test_scope_shrink_identity_and_exclusion_changes_preserve_state(self):
        self.execute()
        old = (self.output / 'state.json').read_bytes()
        base = copy.deepcopy(self.config)
        for change in [lambda c: c['repositories'].pop(),
                       lambda c: c.update(expected_login='other'),
                       lambda c: c['excluded_repos'].append('o/new')]:
            self.config = copy.deepcopy(base); change(self.config)
            with self.assertRaises(ValueError): self.execute()
            self.assertEqual(old, (self.output / 'state.json').read_bytes())

    def test_four_cursor_import_and_source_bytes_preserved(self):
        prior = {'repositories': {name: dict(github_id=index+1, **dict.fromkeys(scan.FIELDS.values(), SINCE))
                                  for index, name in enumerate(('o/one', 'o/two'))}}
        previous = self.root / 'old.json'; self.write(previous, prior)
        before = previous.read_bytes()
        result = self.execute(previous)
        self.assertTrue(result['verification_complete'])
        self.assertEqual(before, previous.read_bytes())
        state = self.state()
        self.assertFalse(state['provenance']['initialization'])
        self.assertEqual(state['provenance']['previous_receipt_sha256'], scan.digest(previous))
        self.assertEqual(state['window_since']['o/one'], dict.fromkeys(scan.FIELDS, SINCE))
        prior['repositories']['o/one'].pop('successful_push_until_utc')
        other = self.root / 'incomplete.json'; self.write(other, prior)
        with self.assertRaises(KeyError):
            scan.run(self.cp, self.root/'other-output', CUTOFF, previous_receipt=other, fixture_path=self.fp)

    def test_late_update_preserves_cursor_and_incomplete_window(self):
        target = page('repos/o/one/issues?' + urlencode({'state':'all','since':SINCE,'sort':'updated','direction':'asc'}))
        self.fixture['routes'][target] = [{'number': 4, 'state':'closed','updated_at':'2027-01-01T02:00:00Z'}]
        result = self.execute()
        self.assertFalse(result['verification_complete'])
        self.assertEqual(self.state()['cursors']['o/one']['issues'], SINCE)
        self.assertEqual(self.state()['cursors']['o/one']['activity'], CUTOFF)

    def add_pr(self, detail_updated='2027-01-01T00:30:00Z'):
        p = 'repos/o/one'
        listed = {'number': 8, 'state': 'open', 'updated_at': '2027-01-01T00:30:00Z'}
        self.fixture['routes'][page(p+'/pulls?state=open&sort=updated&direction=asc')] = [listed]
        self.fixture['routes'][p+'/pulls/8'] = dict(listed, updated_at=detail_updated, head={'sha':'abc'})
        self.fixture['routes'][page(p+'/commits/abc/check-runs')] = {'total_count':1,
             'check_runs':[{'id':1, 'conclusion':'failure', 'completed_at':detail_updated}]}
        for endpoint in ['/commits/abc/statuses', '/pulls/8/reviews', '/issues/8/comments']:
            self.fixture['routes'][page(p+endpoint)] = []

    def test_pr_detail_late_is_snapshot_not_cutoff_success(self):
        self.add_pr(detail_updated='2027-01-01T02:00:00Z')
        result=self.execute()
        self.assertFalse(result['verification_complete'])
        self.assertEqual(self.state()['cursors']['o/one']['status'],SINCE)
        obj=self.state()['receipt']['repositories']['o/one']['objects'][0]
        self.assertTrue(obj['snapshot_not_historical'])
        self.assertEqual(obj['business_acceptance'],'unverified')

    def test_failed_checks_are_read_evidence_not_business_acceptance(self):
        self.add_pr()
        result=self.execute()
        self.assertTrue(result['verification_complete'])
        row=self.state()['receipt']['repositories']['o/one']
        self.assertEqual(row['object_decisions'][0]['state'],'unverified')
        self.assertEqual(row['objects'][0]['business_acceptance'],'unverified')
        self.assertEqual(result['github_writes'],0)

    def test_transport_binding_rejects_fixture_as_live(self):
        self.execute(); old = (self.output/'state.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'Transport changed'):
            self.execute(fixture=False)
        self.assertEqual(old, (self.output/'state.json').read_bytes())

    def test_save_failure_does_not_commit_cursor(self):
        self.execute(); old = (self.output/'state.json').read_bytes()
        actual = scan.safe_save
        def fail(path, *args, **kwargs):
            if Path(path).name == 'summary.json': raise PermissionError('busy')
            return actual(path, *args, **kwargs)
        with patch.object(scan, 'safe_save', side_effect=fail):
            with self.assertRaises(PermissionError): self.execute()
        self.assertEqual(old, (self.output/'state.json').read_bytes())

    def test_config_validation_and_case_insensitive_exclusion(self):
        for bad in [None, [], {'scope':'a'}, dict(self.config, repositories=[None]),
                    dict(self.config, repositories=[{'full_name':'o/one','github_id':-1}]),
                    dict(self.config, excluded_repos=['O/ONE'])]:
            with self.assertRaises(ValueError): scan.config_identity(bad)
        with self.assertRaises(ValueError): scan.Reader({}, max_pages=True)

    def test_real_transport_is_fixed_get_no_shell_and_parses_status(self):
        response = subprocess.CompletedProcess([], 1, 'HTTP/2.0 403 Forbidden\nX-RateLimit-Remaining: 0\n\n{}', 'HTTP 403')
        with patch.object(scan.subprocess, 'run', return_value=response) as process:
            reader = scan.Reader({})
            result = reader.transport('user')
            argv = process.call_args.args[0]
            self.assertIn('--method', argv); self.assertEqual(argv[argv.index('--method')+1], 'GET')
            self.assertNotIn('shell', process.call_args.kwargs)
            self.assertEqual(result['http_status'], 403)
            self.assertEqual(result['headers']['x-ratelimit-remaining'], '0')

    def test_partial_pagination_not_empty_success(self):
        reader = scan.Reader({}, {'routes': {'x?per_page=100&page=1':[{}]*100}}, max_pages=1)
        result = reader.pages('x')
        self.assertFalse(result['ok']); self.assertEqual(len(result['partial_rows']),100)

    def test_no_baseline_requires_explicit_initialization(self):
        self.write(self.cp,self.config); self.write(self.fp,self.fixture)
        with self.assertRaisesRegex(ValueError,'explicit --since'):
            scan.run(self.cp,self.output,CUTOFF,fixture_path=self.fp)

    def test_cache_keeps_original_get_time_and_legacy_time_unknown(self):
        self.add_pr()
        class Clock:
            value = datetime(2027, 1, 1, 3, 0, tzinfo=timezone.utc)
            @classmethod
            def now(cls, tz=None): return cls.value
        with patch.object(scan, 'datetime', Clock):
            self.execute()
            first = self.state()
            Clock.value += timedelta(hours=1)
            self.execute()
            second = self.state()
            self.assertEqual(first['cache_observed_at'], second['cache_observed_at'])
            first_object = first['receipt']['repositories']['o/one']['objects'][0]
            second_object = second['receipt']['repositories']['o/one']['objects'][0]
            self.assertEqual(first_object['snapshot_observed_at'], second_object['snapshot_observed_at'])
            self.assertNotEqual(first_object['reported_at'], second_object['reported_at'])
            self.assertTrue(all(source['cache_hit'] for source in second_object['source_observations']))
            # A cache written before GET timestamps were introduced stays usable,
            # but its evidence time is explicitly unknown rather than guessed.
            second.pop('cache_observed_at')
            self.write(self.output/'state.json', second)
            Clock.value += timedelta(hours=1)
            self.execute()
            legacy = self.state()['receipt']['repositories']['o/one']['objects'][0]
            self.assertIsNone(legacy['snapshot_observed_at'])
            self.assertTrue(all(source['first_fetch_at'] is None for source in legacy['source_observations']))


if __name__ == '__main__': unittest.main()
