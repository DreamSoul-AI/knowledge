import json
from pathlib import Path
import tempfile
import unittest
from scripts.agent_dispatch_state import claim, finish, reconcile, JournalError

class DispatchRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = Path(self.directory.name) / 'dispatch.json'
        self.store.write_text(json.dumps({"schema": 1, "records": {}}), encoding="utf-8")
        self.item = dict(marker='[dashboard-task:test|stage:stage]',target_key='local:test',task_key='test',stage_id='stage')
        claim(self.store,[self.item])
        original = json.loads(self.store.read_text())['records'][self.item['marker']]
        self.request = dict(marker=self.item['marker'],expected_status='pending',expected_created_at=original['created_at'],
                            actor='supervisor-test',source_message_ref='synthetic-current-user',reason='Confirmed transport cleanup before any send call',
                            evidence_refs=['isolated-call-trace.json','isolated-target-readback.json'],
                            send_not_attempted=True,marker_absent=True,authorize_retry=True)

    def test_explicit_reconcile_allows_one_claim_preserves_history_and_finish(self):
        before = json.loads(self.store.read_text())['records'][self.item['marker']]
        reconcile(self.store,[self.request])
        self.assertTrue(claim(self.store,[self.item])['items'][0]['claimed'])
        data = json.loads(self.store.read_text())['records'][self.item['marker']]
        self.assertEqual(data['history'][0]['created_at'],before['created_at'])
        self.assertEqual(data['history'][0]['reconciliations'][0]['evidence_refs'],self.request['evidence_refs'])
        self.assertFalse(claim(self.store,[self.item])['items'][0]['claimed'])
        finish(self.store,[dict(marker=self.item['marker'],status='accepted_by_tool')])
        self.assertFalse(claim(self.store,[self.item])['items'][0]['claimed'])

    def test_unknown_send_or_missing_evidence_never_unlocks(self):
        for field,value in [('send_not_attempted',False),('marker_absent',False),('authorize_retry',False),
                            ('evidence_refs',[]),('actor',''),('source_message_ref',''),('expected_created_at','stale'),
                            ('expected_status','needs_reconcile')]:
            with self.subTest(field=field):
                before=self.store.read_bytes()
                with self.assertRaises(JournalError):reconcile(self.store,[{**self.request,field:value}])
                self.assertEqual(self.store.read_bytes(),before)
                self.assertFalse(claim(self.store,[self.item])['items'][0]['claimed'])

    def test_accepted_send_cannot_be_reconciled_as_unsent(self):
        finish(self.store,[dict(marker=self.item['marker'],status='accepted_by_tool')])
        before=self.store.read_bytes()
        with self.assertRaises(JournalError):reconcile(self.store,[{**self.request,'expected_status':'accepted_by_tool'}])
        self.assertEqual(self.store.read_bytes(),before)

    def test_needs_reconcile_requires_affirmative_presend_evidence(self):
        finish(self.store,[dict(marker=self.item['marker'],status='needs_reconcile',detail='unknown')])
        before=self.store.read_bytes()
        with self.assertRaises(JournalError):reconcile(self.store,[{**self.request,'expected_status':'needs_reconcile','send_not_attempted':False}])
        self.assertEqual(self.store.read_bytes(),before)

    def test_batch_recovery_is_atomic_when_one_record_is_invalid(self):
        before=self.store.read_bytes()
        missing={**self.request,'marker':'[dashboard-task:missing|stage:stage]'}
        with self.assertRaises(JournalError):reconcile(self.store,[self.request,missing])
        self.assertEqual(self.store.read_bytes(),before)

    def test_recovered_claim_cannot_change_original_target(self):
        reconcile(self.store,[self.request])
        before=self.store.read_bytes()
        with self.assertRaises(JournalError):claim(self.store,[{**self.item,'target_key':'local:other'}])
        self.assertEqual(self.store.read_bytes(),before)
