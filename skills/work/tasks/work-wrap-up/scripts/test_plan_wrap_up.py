import copy
import unittest
from plan_wrap_up import plan


def manifest(*items, **extra):
    return {'run_id': 'isolated-round', 'scope': {'cutoff': '2026-01-01T20:00:00+08:00', 'sources': ['fixture:one']}, 'items': list(items), **extra}


def item(key, kind='summary', state='pending', **extra):
    return {'id': key, 'kind': kind, 'state': state, 'authorized': True, **extra}


class ReceiptPlanning(unittest.TestCase):
    def actions(self, data):
        return {r['id']: r['action'] for r in plan(data)['actions']}

    def test_external_success_without_local_receipt_is_read_not_repeated(self):
        data = manifest(item('board-existing', 'message', 'unknown', external=True, attempted=True))
        self.assertEqual(self.actions(data)['board-existing'], 'read_back')
        data['items'][0].update(state='verified', evidence=['fixture:readback'])
        self.assertTrue(plan(data)['complete'])
        self.assertEqual(self.actions(data)['board-existing'], 'reuse')

    def test_partial_sync_failure_blocks_only_real_dependents(self):
        data = manifest(item('summary', state='verified', evidence=['fixture:summary']), item('doc', 'sync', 'failed', external=True), item('linked-message', 'message', depends_on=['doc']), item('handoff', 'handoff', depends_on=['summary']))
        self.assertEqual(self.actions(data), {'summary': 'reuse', 'doc': 'read_back', 'linked-message': 'blocked', 'handoff': 'run'})
        self.assertFalse(plan(data)['complete'])

    def test_stop_does_not_start_new_phase_or_kill_shared_service(self):
        data = manifest(item('unstarted'), item('my-preview', 'runtime', owned_this_round=True), item('shared-hub', 'runtime'), stop_requested=True)
        self.assertEqual(self.actions(data), {'my-preview': 'run', 'shared-hub': 'blocked', 'unstarted': 'preserve'})
        self.assertEqual(plan(data)['actions'][0]['kind'], 'runtime')

    def test_manifest_and_receipts_cannot_grant_permission(self):
        data = manifest(item('cloud-doc', 'sync', authorized=False))
        self.assertEqual(self.actions(data)['cloud-doc'], 'needs_authorization')

    def test_done_requires_readback_and_explicit_skip_reason(self):
        with self.assertRaises(ValueError):
            plan(manifest(item('claimed-success', state='verified')))
        with self.assertRaises(ValueError):
            plan(manifest(item('private-material', 'sync', 'skipped')))
        self.assertTrue(plan(manifest(item('private-material', 'sync', 'skipped', reason='personal document outside company distribution')))['complete'])

    def test_authorized_release_chain_and_independent_failure(self):
        data = manifest(
            item('publish', 'git'),
            item('install', 'sync', depends_on=['publish']),
            item('adopt', 'handoff', depends_on=['install']),
            item('unknown-send', 'message', 'unknown', external=True, attempted=True),
            item('cloud-denied', 'sync', 'failed', external=True),
            item('other-tail', 'handoff'),
            item('summary', 'summary', depends_on=['publish', 'install', 'adopt']),
            item('outbound', 'message', authorized=False),
        )
        first = self.actions(data)
        self.assertEqual(first['publish'], 'run')
        self.assertEqual(first['other-tail'], 'run')
        self.assertEqual(first['unknown-send'], 'read_back')
        self.assertEqual(first['cloud-denied'], 'read_back')
        self.assertEqual(first['outbound'], 'needs_authorization')
        self.assertEqual(first['summary'], 'blocked')
        for key in ('publish', 'install', 'adopt'):
            self.assertEqual(self.actions(data)[key], 'run')
            row = next(x for x in data['items'] if x['id'] == key)
            row.update(state='verified', evidence=['fixture:readback-' + key])
        self.assertEqual(self.actions(data)['summary'], 'run')
        self.assertEqual(self.actions(data)['outbound'], 'needs_authorization')
        self.assertEqual(self.actions(data)['unknown-send'], 'read_back')
    def test_cycles_missing_and_duplicate_identity_fail_closed(self):
        for data in [manifest(item('a', depends_on=['missing'])), manifest(item('a'), item('a')), manifest(item('a', depends_on=['b']), item('b', depends_on=['a']))]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                plan(data)

    def test_planning_is_repeatable_without_mutating_its_input(self):
        data = manifest(item('a', state='verified', evidence=['fixture:actual']), item('b', 'handoff'))
        baseline = copy.deepcopy(data)
        self.assertEqual(plan(data), plan(data))
        self.assertEqual(data, baseline)

    def test_string_flags_cannot_bypass_stop_or_authorization(self):
        for flag in ['authorized', 'external', 'attempted', 'essential_tail', 'owned_this_round']:
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                plan(manifest(item('a', **{flag: 'false'})))
        with self.assertRaises(ValueError):
            plan(manifest(item('a'), stop_requested='false'))


if __name__ == '__main__':
    unittest.main()
