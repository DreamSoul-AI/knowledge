import json
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest

from scripts.agent_dispatch_state import JournalError, claim, finish, initialize


class AgentDispatchStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Path(self.temp.name) / "dispatch.json"
        self.store.write_text(json.dumps({"schema": 1, "records": {}}), encoding="utf-8")
        self.item = {"marker": "[dashboard-task:todo-41|stage:stage-1]",
                     "target_key": "local:agent-a", "task_key": "todo-41", "stage_id": "stage-1"}

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_store_never_initializes_on_claim(self):
        missing = self.store.parent / "absent" / "dispatch.json"
        with self.assertRaises(JournalError):
            claim(missing, [self.item])
        self.assertFalse(missing.parent.exists())
        self.store.unlink()
        with self.assertRaises(JournalError):
            claim(self.store, [self.item])
        self.assertFalse(self.store.exists())

    def test_first_use_is_separate_authorized_and_never_resets(self):
        store = self.store.parent / "fresh" / "dispatch.json"
        approval = dict(authorize_initialize=True, first_use=True, store=str(store),
                        source_message_ref="fixture approval", quote="initialize this new test store")
        for field in approval:
            with self.assertRaises(JournalError):
                initialize(store, {k: v for k, v in approval.items() if k != field})
        self.assertFalse(store.parent.exists())
        retired = self.store.parent / ".workspace" / "dispatch.json"
        with self.assertRaises(JournalError):
            initialize(retired, dict(approval, store=str(retired)))
        self.assertFalse(retired.parent.exists())
        self.assertEqual(initialize(store, approval)["status"], "initialized")
        self.assertTrue(claim(store, [self.item])["items"][0]["claimed"])
        before = store.read_bytes()
        self.assertEqual(json.loads(before)["initialized"]["source_message_ref"], "fixture approval")
        with self.assertRaises(JournalError):
            initialize(store, approval)
        self.assertEqual(store.read_bytes(), before)

    def test_original_cli_and_common_cli_resume_one_store(self):
        patrol = Path(__file__).resolve().parents[2]
        base = patrol.parent
        if base.name == "coordination":
            base = base.parents[1] / "conversation"
        common = base / "conversation-management"
        request = self.store.with_name("request.json")
        request.write_text(json.dumps({"items": [self.item]}), encoding="utf-8")
        def call(directory):
            result = subprocess.check_output([
                sys.executable, "-I", "-B", "-X", "utf8", str(directory / "scripts/agent_dispatch_state.py"),
                "--store", str(self.store), "claim", "--input", str(request)])
            return json.loads(result)["items"][0]
        self.assertTrue(call(patrol)["claimed"])
        before = self.store.read_bytes()
        repeated = call(common)
        self.assertFalse(repeated["claimed"])
        self.assertEqual(repeated["status"], "pending")
        self.assertEqual(self.store.read_bytes(), before)

    def test_claim_and_finish_prevent_replay(self):
        first = claim(self.store, [self.item])
        self.assertTrue(first["items"][0]["claimed"])
        finish(self.store, [{"marker": self.item["marker"], "status": "accepted_by_tool", "detail": "ok"}])
        repeated = claim(self.store, [self.item])
        self.assertFalse(repeated["items"][0]["claimed"])
        self.assertEqual(repeated["items"][0]["status"], "accepted_by_tool")
        data = json.loads(self.store.read_text(encoding="utf-8"))
        self.assertEqual(data["records"][self.item["marker"]]["target_key"], "local:agent-a")

    def test_unresolved_pending_claim_is_not_retried(self):
        claim(self.store, [self.item])
        repeated = claim(self.store, [self.item])
        self.assertFalse(repeated["items"][0]["claimed"])
        self.assertEqual(repeated["items"][0]["status"], "pending")

    def test_lock_collision_and_invalid_marker_fail_closed(self):
        lock = self.store.with_suffix(self.store.suffix + ".lock")
        lock.mkdir(parents=True)
        try:
            with self.assertRaisesRegex(JournalError, "另一轮更新"):
                claim(self.store, [self.item])
        finally:
            lock.rmdir()
        with self.assertRaisesRegex(JournalError, "无效或重复"):
            claim(self.store, [{**self.item, "marker": "not-a-marker"}])


if __name__ == "__main__":
    unittest.main()
