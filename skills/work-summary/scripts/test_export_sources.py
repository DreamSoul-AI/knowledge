import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import export_sources as batch

REVIEW = Path(__file__).resolve().parents[2] / "conversation-review"


def record(identifier, stamp, role="user", phase=None, text="public", kind="message", **extra):
    payload = {"id": identifier, "type": kind, **extra}
    if kind == "message":
        payload.update(role=role, content=[{"type": "input_text", "text": text}])
        if role == "user":
            payload["internal_chat_message_metadata_passthrough"] = {"content_item_kinds": ["user.text"]}
        if role == "assistant":
            payload.update(phase=phase or "final_answer", status="completed")
    return {"timestamp": stamp, "type": "response_item", "payload": payload}


def meta(identifier="sample", **extra):
    return {"type": "session_meta", "payload": {"id": identifier, **extra}}


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="batch 中文 空格 ")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "清单.json"
        self.output = self.root / "导出 空格"
        self.plan = {"schema": "work-summary-sources-v1", "window": {
            "start": "2026-01-01T08:00:00+08:00", "end": "2026-01-01T09:00:00+08:00",
            "utc_offset": "+08:00", "boundary": "(start,end]"}, "sources": []}

    def source(self, rows, identifier="sample", session=None, raw_tail=b""):
        raw = b"".join(json.dumps(row).encode() + b"\n" for row in rows) + raw_tail
        file = self.root / (identifier + " 中文.jsonl")
        file.write_bytes(raw)
        spec = {"id": identifier, "session_id": session or identifier, "path": file.name,
                "freeze": {"max_bytes": len(raw), "sha256": batch.digest(raw)}}
        self.plan["sources"].append(spec)
        return spec

    def run_batch(self):
        self.manifest.write_bytes(batch.encoded(self.plan))
        return batch.run(self.manifest, self.output, REVIEW)

    def proof(self, row, kind, **extra):
        mapping = {"kind": kind, "source_id": row["id"], "session_id": row["session_id"],
                   "evidence_ref": "independent-verification#mapping", **extra}
        proof_file = self.root / "已核映射.json"
        proof_file.write_bytes(batch.encoded({"schema": "verified-session-mappings-v1", "mappings": [mapping]}))
        row["identity"] = {"kind": kind, **extra, "proof": {"path": proof_file.name,
                                 "sha256": batch.digest(proof_file.read_bytes())}}

    def public(self, identifier="inside", stamp="2026-01-01T00:30:00Z", **extra):
        return record(identifier, stamp, **extra)

    def test_window_boundaries_and_equivalent_timezones(self):
        self.source([meta(), self.public("start", "2026-01-01T00:00:00Z"),
                     self.public("inside"), self.public("end", "2026-01-01T09:00:00+08:00"),
                     self.public("late", "2026-01-01T01:00:00.001Z")])
        result = self.run_batch()["sources"][0]
        self.assertEqual([x["id"] for x in result["messages"]], ["inside", "end"])
        for message in result["messages"]:
            lines = (self.output / result["markdown"]).read_text(encoding="utf-8").splitlines()
            text = "\n".join(x[2:] for x in lines[message["markdown_text_start_line"]-1:message["markdown_text_end_line"]])
            self.assertEqual(batch.digest(text.encode()), message["text_sha256"])
        self.plan["window"]["boundary"] = "[start,end)"
        result = self.run_batch()["sources"][0]
        self.assertEqual([x["id"] for x in result["messages"]], ["start", "inside"])

    def test_invalid_windows_are_rejected_before_output(self):
        self.source([meta(), self.public()])
        for key, value in (("start", "2026-01-01T08:00:00"), ("utc_offset", "+25:00"), ("boundary", "both")):
            original = self.plan["window"][key]
            self.plan["window"][key] = value
            with self.assertRaises(ValueError):
                self.run_batch()
            self.plan["window"][key] = original
        self.assertFalse(self.output.exists())

    def test_identity_failure_does_not_stop_other_sources(self):
        self.source([meta("wrong"), self.public()])
        self.source([meta("other"), self.public()], "other")
        results = self.run_batch()["sources"]
        self.assertEqual([r["status"] for r in results], ["unread", "exported"])
        self.assertFalse((self.output / "sample.md").exists())

    def test_missing_cutoff_is_not_silently_changed(self):
        row = self.source([meta(), self.public()])
        row["freeze"]["through_id"] = "absent"
        result = self.run_batch()["sources"][0]
        self.assertEqual(result["status"], "unread")
        self.assertIn("cutoff", result["reason"])

    def test_cutoff_stops_at_known_record(self):
        row = self.source([meta(), self.public("first"), self.public("later")])
        row["freeze"]["through_id"] = "first"
        self.assertEqual([m["id"] for m in self.run_batch()["sources"][0]["messages"]], ["first"])

    def test_unclosed_tail_is_partial_without_exporting_it(self):
        self.source([meta(), self.public()], raw_tail=b'{"private":"do-not-read"')
        result = self.run_batch()["sources"][0]
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("do-not-read", (self.output / "sample.md").read_text(encoding="utf-8"))

    def test_appending_does_not_backfill_a_frozen_window(self):
        row = self.source([meta(), self.public("first")])
        self.run_batch()
        with (self.root / row["path"]).open("ab") as handle:
            handle.write(json.dumps(self.public("new")).encode() + b"\n")
        result = self.run_batch()["sources"][0]
        self.assertTrue(result["reused"])
        self.assertEqual([m["id"] for m in result["messages"]], ["first"])

    def test_changed_frozen_prefix_is_not_reused(self):
        row = self.source([meta(), self.public()])
        self.run_batch()
        file = self.root / row["path"]
        file.write_bytes(file.read_bytes().replace(b"public", b"secret"))
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")

    def test_only_selected_public_records_are_written(self):
        self.source([meta(), self.public(text="USER CANARY"),
                     self.public("thought", kind="reasoning", text="HIDDEN CANARY"),
                     self.public("tool", kind="function_call_output", output="TOOL CANARY"),
                     self.public("progress", role="assistant", phase="commentary", text="PROGRESS CANARY"),
                     self.public("final", role="assistant", text="FINAL CANARY")])
        self.run_batch()
        text = (self.output / "sample.md").read_text(encoding="utf-8")
        self.assertIn("USER CANARY", text)
        self.assertIn("FINAL CANARY", text)
        for excluded in ("HIDDEN CANARY", "TOOL CANARY", "PROGRESS CANARY"):
            self.assertNotIn(excluded, text)

    def test_unknown_user_provenance_is_retained_as_failure(self):
        event = self.public()
        event["payload"].pop("internal_chat_message_metadata_passthrough")
        self.source([meta(), event])
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")

    def test_empty_public_records_keep_locators_without_blank_headings(self):
        self.source([meta(), self.public(text=""), self.public("whitespace", text=" \n ")])
        result = self.run_batch()["sources"][0]
        self.assertEqual([m["id"] for m in result["messages"]], ["whitespace"])
        self.assertEqual(result["empty_public_records"][0]["id"], "inside")

    def test_verified_child_headers_and_inherited_scope(self):
        row = self.source([meta("sample", parent_thread_id="parent", forked_from_id="parent"),
                           meta("parent"), self.public()])
        self.proof(row, "child", parent_id="parent", include_inherited_public=True)
        self.assertEqual(self.run_batch()["sources"][0]["messages"][0]["source_line"], 3)
        row["identity"]["include_inherited_public"] = False
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")

    def test_unproven_or_wrong_child_parent_fails(self):
        row = self.source([meta("sample", parent_thread_id="wrong", forked_from_id="parent"),
                           meta("parent"), self.public()])
        self.proof(row, "child", parent_id="parent", include_inherited_public=True)
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")

    def test_alias_needs_exact_hashed_mapping(self):
        row = self.source([meta("canonical"), self.public()], session="canonical")
        with self.assertRaises(ValueError):
            self.run_batch()
        self.proof(row, "alias")
        self.assertEqual(self.run_batch()["sources"][0]["status"], "exported")
        (self.root / "已核映射.json").write_text("changed", encoding="utf-8")
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")

    def test_timing_failure_does_not_invent_duration(self):
        events = [meta(), {"timestamp": "2026-01-01T00:10:00Z", "type": "event_msg", "payload": {
            "type": "task_started", "turn_id": "turn", "started_at": 1}}, self.public(),
            {"timestamp": "2026-01-01T00:40:00Z", "type": "event_msg", "payload": {
             "type": "task_complete", "turn_id": "turn", "started_at": 2, "duration_ms": 100}},
            self.public("final", "2026-01-01T00:45:00Z", role="assistant")]
        self.source(events)
        result = self.run_batch()["sources"][0]
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["timing_error"])
        self.assertTrue(all(m["duration_ms"] is None for m in result["messages"]))

    def test_empty_window_and_unknown_times(self):
        self.source([meta(), self.public(stamp="2025-12-31T00:30:00Z")])
        self.assertEqual(self.run_batch()["sources"][0]["status"], "empty_window")
        self.plan["sources"] = []
        self.source([meta("other"), self.public(stamp=None)], "other")
        self.assertEqual(self.run_batch()["sources"][0]["timestamp_unknown"], 1)

    def test_rerun_preserves_manually_modified_output(self):
        self.source([meta(), self.public()])
        first = self.run_batch()["sources"][0]
        self.assertTrue(self.run_batch()["sources"][0]["reused"])
        file = self.output / first["markdown"]
        file.write_text("manual note", encoding="utf-8")
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")
        self.assertEqual(file.read_text(encoding="utf-8"), "manual note")

    def test_missing_source_can_be_resumed_without_reexporting_success(self):
        self.source([meta(), self.public()])
        other = self.source([meta("other"), self.public()], "other")
        file = self.root / other["path"]
        raw = file.read_bytes()
        file.unlink()
        self.assertEqual(self.run_batch()["sources"][1]["status"], "unread")
        file.write_bytes(raw)
        rerun = self.run_batch()
        self.assertTrue(rerun["sources"][0]["reused"])
        self.assertEqual(rerun["sources"][1]["status"], "exported")

    def test_existing_lock_and_unowned_files_are_preserved(self):
        self.source([meta(), self.public()])
        self.output.mkdir()
        lock = self.output / ".batch.lock"
        lock.write_text("other writer", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            self.run_batch()
        self.assertTrue(lock.exists())
        lock.unlink()
        (self.output / "sample.md").write_text("unowned", encoding="utf-8")
        self.assertEqual(self.run_batch()["sources"][0]["status"], "unread")

    def test_nonportable_ids_and_tool_views_are_rejected(self):
        self.source([meta(), self.public()])
        original = copy.deepcopy(self.plan)
        for identifier in ("../outside", "CON", "sample.", "index"):
            self.plan = copy.deepcopy(original)
            self.plan["sources"][0].update(id=identifier, session_id=identifier)
            with self.assertRaises(ValueError):
                self.run_batch()
        self.plan = original
        self.plan["message_kinds"] = ["tool_output"]
        with self.assertRaises(ValueError):
            self.run_batch()

    def test_real_cli_exit_codes(self):
        self.source([meta(), self.public()])
        script = Path(batch.__file__)
        command = [sys.executable, "-B", "-X", "utf8", str(script), "--manifest", str(self.manifest),
                   "--output", str(self.output)]
        for expected in (0, 2, 1):
            if expected == 2:
                row = self.source([meta("missing"), self.public()], "missing")
                (self.root / row["path"]).unlink()
            if expected == 1:
                self.plan["window"]["utc_offset"] = "+25:00"
            self.manifest.write_bytes(batch.encoded(self.plan))
            result = subprocess.run(command, cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
            self.assertIsInstance(json.loads(result.stdout), dict)

    def test_output_cannot_replace_manifest_or_original_source(self):
        row = self.source([meta(), self.public()])
        self.manifest = self.root / "index.json"
        self.output = self.root
        with self.assertRaisesRegex(ValueError, "overwrite an input"):
            self.run_batch()
        self.assertEqual(json.loads(self.manifest.read_bytes())["schema"], "work-summary-sources-v1")
        self.manifest = self.root / "plan.json"
        old = self.root / row["path"]
        raw = old.read_bytes()
        renamed = self.root / "sample.md"
        old.rename(renamed)
        row["path"] = renamed.name
        with self.assertRaisesRegex(ValueError, "overwrite an input"):
            self.run_batch()
        self.assertEqual(renamed.read_bytes(), raw)

    def test_unowned_aggregate_index_is_preserved(self):
        self.source([meta(), self.public()])
        self.output.mkdir()
        (self.output / "index.json").write_text('{"manual":true}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "another document"):
            self.run_batch()
        self.assertEqual(json.loads((self.output / "index.json").read_bytes()), {"manual": True})

    def test_case_colliding_ids_reject_before_any_output(self):
        self.source([meta(), self.public()])
        other = self.source([meta("SAMPLE"), self.public()], "other", session="SAMPLE")
        other["id"] = "SAMPLE"
        with self.assertRaisesRegex(ValueError, "case-insensitive"):
            self.run_batch()
        self.assertFalse(self.output.exists())

    def test_case_collision_does_not_touch_existing_outputs(self):
        self.source([meta(), self.public()])
        self.run_batch()
        before = {file.name: file.read_bytes() for file in self.output.iterdir()}
        other = self.source([meta("SAMPLE"), self.public()], "other", session="SAMPLE")
        other["id"] = "SAMPLE"
        with self.assertRaisesRegex(ValueError, "case-insensitive"):
            self.run_batch()
        self.assertEqual(before, {file.name: file.read_bytes() for file in self.output.iterdir()})

    def test_unowned_source_receipt_is_not_adopted_or_overwritten(self):
        self.source([meta(), self.public()])
        self.output.mkdir()
        receipt = self.output / "sample.json"
        for value in ({"manual": True}, [], {"id": "sample", "session_id": "sample"},
                      {"schema": "work-summary-source-export-v1", "id": "another", "session_id": "sample"},
                      {"schema": "work-summary-source-export-v1", "id": "sample", "session_id": "sample"}):
            raw = batch.encoded(value)
            receipt.write_bytes(raw)
            result = self.run_batch()["sources"][0]
            self.assertEqual(result["status"], "unread")
            self.assertIn("Unowned source receipt", result["reason"])
            self.assertEqual(receipt.read_bytes(), raw)
            self.assertFalse((self.output / "sample.md").exists())


if __name__ == "__main__":
    unittest.main()
