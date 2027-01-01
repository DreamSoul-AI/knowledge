import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import inbox
import route_inbox as routing


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.profile = {"schema": "lark-inbox-profile/v1", "account_id": "example-user", "timezone": "UTC",
            "sources": [{"id": "comments", "kind": "comments", "object_ref": "example-doc", "enabled": True}]}
        self.snapshot = inbox.reconcile(self.profile, None, [{"source_id": "comments", "status": "complete",
            "cursor": "opaque", "items": [{"record_id": "reply", "title": "Review", "text": "Please review",
            "mentions": ["example-codex"], "source_status": "active", "version": 1}]}])
        scope = inbox.scope_key(self.profile, self.profile["sources"][0])
        self.routes = {"schema": "lark-routing/v1", "enabled": True, "routes": [{"enabled": True,
            "authorized": True, "source_id": "comments", "scope_key": scope,
            "mention_id": "example-codex", "target_thread_id": "example-thread", "authorization_ref": "example-approval"}]}

    def update(self, journal=None, action="plan", key=None, receipt=None):
        return routing.update(self.profile, self.snapshot, self.routes, journal, action, key, receipt)

    def test_disabled_and_unconfigured(self):
        self.routes["enabled"] = False
        self.assertEqual(self.update()["ready_ids"], [])
        self.routes["enabled"] = True
        self.routes["routes"] = []
        self.assertEqual(self.update()["gaps"], ["no_routes"])

    def test_no_match_and_missing_authorization(self):
        self.routes["routes"][0]["mention_id"] = "someone-else"
        self.assertEqual(self.update()["gaps"], ["no_match"])
        self.routes["routes"][0]["authorized"] = False
        self.assertEqual(self.update()["ready_ids"], [])

    def test_scope_revocation_and_partial_coverage(self):
        self.routes["routes"][0]["scope_key"] = "old-scope"
        self.assertEqual(self.update()["gaps"], ["source_scope_changed"])
        self.routes["routes"][0]["scope_key"] = inbox.scope_key(self.profile, self.profile["sources"][0])
        self.profile["sources"][0]["authorized"] = False
        self.assertEqual(self.update()["ready_ids"], [])
        self.profile["sources"][0]["authorized"] = True
        self.snapshot["coverage"][0]["status"] = "gap"
        self.assertEqual(self.update()["ready_ids"], [])

    def test_matched_stable_and_received_not_repeated(self):
        first = self.update(); key = first["ready_ids"][0]
        self.assertEqual(self.update(first["journal"]), first)
        begun = self.update(first["journal"], "begin", key)
        with self.assertRaises(ValueError):
            self.update(begun["journal"], "begin", key)
        settled = self.update(begun["journal"], "received", key, "native-readback-example")
        self.assertEqual(self.update(settled["journal"])["ready_ids"], [])

    def test_unknown_blocks_replay_even_after_source_edit(self):
        first = self.update(); key = first["ready_ids"][0]
        begun = self.update(first["journal"], "begin", key)
        unknown = self.update(begun["journal"], "unknown", key, "timeout-example")
        self.snapshot["items"][0]["text"] = "Changed request"
        self.snapshot["items"][0]["version"] = 2
        self.assertEqual(self.update(unknown["journal"])["ready_ids"], [])
        with self.assertRaises(ValueError):
            self.update(unknown["journal"], "begin", key)
        received = self.update(unknown["journal"], "received", key, "later-target-readback")
        self.assertEqual(len(self.update(received["journal"])["ready_ids"]), 1)

    def test_text_markers_without_any_bot_identity(self):
        route = self.routes["routes"][0]
        route.pop("mention_id")
        route["text_markers"] = ["@AI", "@agent"]
        row = self.snapshot["items"][0]
        row["mentions"] = []
        for text in ("@AI 请看", "请@ai处理", "＠AGENT：核对", "(@Agent)", "@AI."):
            with self.subTest(text=text):
                row["text"] = text
                self.assertEqual(len(self.update()["ready_ids"]), 1)
        for text in ("Codex", "AI", "@aider", "@agentic", "@agent-extra", "user@AI.com", "user＠agent.com", "x+@AI", "@@AI"):
            with self.subTest(text=text):
                row["text"] = text
                self.assertEqual(self.update()["ready_ids"], [])

    def test_text_selector_invalid_and_original_mention_compatible(self):
        route = self.routes["routes"][0]
        self.assertEqual(len(self.update()["ready_ids"]), 1)
        route["text_markers"] = ["@AI"]
        self.assertEqual(len(self.update()["ready_ids"]), 1)
        route.pop("mention_id")
        for markers in ([], "@AI", [""], [None], ["AI"], ["@AI.*"]):
            with self.subTest(markers=markers):
                route["text_markers"] = markers
                self.assertEqual(self.update()["ready_ids"], [])
                self.assertTrue(self.update()["gaps"])

    def test_text_marker_retains_creation_authorization_and_unknown_gates(self):
        route = self.routes["routes"][0]
        route.pop("mention_id"); route["text_markers"] = ["@AI"]
        row = self.snapshot["items"][0]; row["text"] = "@AI review"; row["mentions"] = []
        route["created_at_or_after"] = "2027-01-01T01:00:00Z"
        row["created_at"] = "2026-12-31T01:00:00Z"
        self.assertEqual(self.update()["ready_ids"], [])
        row["created_at"] = route["created_at_or_after"]
        route["authorized"] = False
        self.assertEqual(self.update()["ready_ids"], [])
        route["authorized"] = True
        first = self.update(); key = first["ready_ids"][0]
        begun = self.update(first["journal"], "begin", key)
        unknown = self.update(begun["journal"], "unknown", key, "timeout-example")
        row["text"] = "@agent changed"; route["text_markers"].append("@agent")
        self.assertEqual(self.update(unknown["journal"])["ready_ids"], [])

    def test_creation_boundary_before_exact_after_and_old_edit(self):
        self.routes["routes"][0]["created_at_or_after"] = "2027-01-01T09:00:00+08:00"
        row = self.snapshot["items"][0]
        for created, count in [("2027-01-01T00:59:59Z", 0),
                               ("2027-01-01T01:00:00Z", 1),
                               ("2027-01-01T01:00:01Z", 1)]:
            with self.subTest(created=created):
                row["created_at"] = created
                row["updated_at"] = "2027-01-02T01:00:00Z"
                row["version"] = 99
                self.assertEqual(len(self.update()["ready_ids"]), count)

    def test_invalid_boundary_and_missing_record_time_fail_closed(self):
        route = self.routes["routes"][0]
        for value in ("", None, "invalid", "2027-01-01T09:00:00"):
            with self.subTest(boundary=value):
                route["created_at_or_after"] = value
                result = self.update()
                self.assertEqual(result["ready_ids"], [])
                self.assertIn("invalid_created_at_or_after", result["gaps"])
        route["created_at_or_after"] = "2027-01-01T01:00:00Z"
        for value in (None, "", "bad", "2027-01-01T02:00:00"):
            with self.subTest(record=value):
                self.snapshot["items"][0]["created_at"] = value
                result = self.update()
                self.assertEqual(result["ready_ids"], [])
                self.assertIn("record_created_at_missing_or_invalid", result["gaps"])
        del route["created_at_or_after"]
        self.assertEqual(len(self.update()["ready_ids"]), 1)

    def test_boundary_rechecks_pending_and_preserves_unknown(self):
        row = self.snapshot["items"][0]
        row["created_at"] = "2027-01-01T01:00:00Z"
        first = self.update(); key = first["ready_ids"][0]
        self.routes["routes"][0]["created_at_or_after"] = "2027-01-02T01:00:00Z"
        with self.assertRaises(ValueError):
            self.update(first["journal"], "begin", key)
        self.routes["routes"][0]["created_at_or_after"] = row["created_at"]
        begun = self.update(first["journal"], "begin", key)
        unknown = self.update(begun["journal"], "unknown", key, "timeout-example")
        row["updated_at"] = "2027-01-03T01:00:00Z"
        row["version"] = 3
        self.assertEqual(self.update(unknown["journal"])["ready_ids"], [])

    def test_cli_local_only_and_rejects_path_overlap(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, obj in [("profile", self.profile), ("snapshot", self.snapshot), ("routing", self.routes)]:
                (root / name).write_text(json.dumps(obj), encoding="utf-8")
            command = [sys.executable, "-B", str(SCRIPTS / "route_inbox.py"), "plan"]
            for name in ("profile", "snapshot", "routing", "journal"):
                command += ["--" + name, str(root / name)]
            before = {name: (root/name).read_bytes() for name in ("profile", "snapshot", "routing")}
            subprocess.run(command, capture_output=True, check=True)
            saved = (root/"journal").read_bytes()
            subprocess.run(command, capture_output=True, check=True)
            self.assertEqual(saved, (root/"journal").read_bytes())
            self.assertEqual(before, {name: (root/name).read_bytes() for name in before})
            command[-1] = str(root/"profile")
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(before["profile"], (root/"profile").read_bytes())


if __name__ == "__main__":
    unittest.main()
