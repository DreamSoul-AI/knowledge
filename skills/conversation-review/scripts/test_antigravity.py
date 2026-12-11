"""Synthetic fixtures follow observed key/type boundaries; contain no source text."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from records import prepare

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT.parent / "conversation-archive"
spec = importlib.util.spec_from_file_location("adapter_archive_test", ARCHIVE / "scripts/archive.py")
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)
PRIVATE = "SYNTHETIC_HIDDEN_DO_NOT_EXPORT"
SESSION = "synthetic-conversation"


def row(step, kind, **extra):
    return dict(step_index=step, created_at=f"2026-01-01T00:00:{step:02d}Z", type=kind,
                source={"USER_INPUT": "USER_EXPLICIT", "PLANNER_RESPONSE": "MODEL",
                        "GENERIC": "MODEL", "SYSTEM_MESSAGE": "SYSTEM"}.get(kind, "MODEL"),
                status="DONE", **extra)


def fixtures():
    short = [row(0, "USER_INPUT", content="<USER_REQUEST> first\r\n</USER_REQUEST>"
                 + "<ADDITIONAL_METADATA>" + PRIVATE + "</ADDITIONAL_METADATA>"
                 + "<USER_REQUEST>第二次纠正 https://example.test/a?q=1  </USER_REQUEST>"),
             row(1, "PLANNER_RESPONSE", tool_calls=[{"name": "synthetic_tool", "args": {"value": '"short"'}}],
                 truncated_fields=["tool_calls"], thinking=PRIVATE),
             row(2, "GENERIC", content=PRIVATE, thinking=PRIVATE),
             row(3, "PLANNER_RESPONSE", content="short", truncated_fields=["content"], thinking=PRIVATE),
             row(4, "SYSTEM_MESSAGE", content=PRIVATE)]
    full = deepcopy(short)
    for r in full:
        r.pop("truncated_fields", None)
    full[1]["tool_calls"][0]["args"] = {"value": ["full", True, 7], "thinking": PRIVATE}
    full[3]["content"] = "Public phase unknown.\n保留决定与下一步。"
    return short, full


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join((json.dumps(r, ensure_ascii=False) + "\n").encode() for r in rows))


class AntigravityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "brain" / SESSION / ".system_generated/logs/transcript.jsonl"
        self.full = self.source.with_name("transcript_full.jsonl")
        self.short_rows, self.full_rows = fixtures()
        self.save()

    def tearDown(self):
        self.temp.cleanup()

    def save(self):
        write(self.source, self.short_rows)
        write(self.full, self.full_rows)

    def prepared(self, cutoff=None, **options):
        return prepare(self.source, SESSION, through_id=cutoff, source_format="antigravity", **options)

    def archived(self, **options):
        return archive.run(self.source, SESSION, "Synthetic adapter", self.root / "archive",
                           ARCHIVE / "references/archive-standard.md", source_format="antigravity", **options)

    def test_observed_keys_args_restore_and_private_exclusions(self):
        p = self.prepared()
        self.assertEqual(p["restored_fields"], {"tool_calls": 1, "content": 1})
        self.assertEqual(p["events"][2]["input"], {"value": ["full", True, 7]})
        self.assertEqual(p["events"][-1]["kind"], "commentary")
        self.assertEqual(p["events"][-1]["native_phase"], "unclassified")
        self.assertEqual(p["exclusions"]["unclassified_context"], 1)
        self.assertNotIn(PRIVATE, json.dumps(p))
        self.assertTrue(any("GENERIC" in w for w in p["warnings"]))

    def test_multiple_user_requests_exact_order_and_whitespace(self):
        users = [e for e in self.prepared()["events"] if e["kind"] == "user"]
        self.assertEqual([e["text"] for e in users], [" first\r\n", "第二次纠正 https://example.test/a?q=1  "])
        self.assertEqual([e["id"] for e in users], ["ag:0:user:1", "ag:0:user:2"])

    def test_no_full_with_truncation_fails_without_output(self):
        self.full.unlink()
        with self.assertRaisesRegex(ValueError, "require a matching full"):
            self.archived()
        self.assertFalse((self.root / "archive").exists())

    def test_no_full_without_truncation_does_not_invent_original_types(self):
        self.short_rows = [row(0, "PLANNER_RESPONSE", tool_calls=[{"name": "t", "args": {"flag": "true"}}])]
        write(self.source, self.short_rows)
        self.full.unlink()
        p = self.prepared()
        self.assertEqual(p["events"][0]["input"], {"flag": "true"})
        self.assertIsNone(p["full_source_sha256"])

    def test_unmarked_args_only_compared_not_replaced(self):
        self.short_rows = [row(0, "PLANNER_RESPONSE", tool_calls=[{"name": "t", "args": {"flag": "true"}}])]
        self.full_rows = [row(0, "PLANNER_RESPONSE", tool_calls=[{"name": "t", "args": {"flag": True}}])]
        self.save()
        self.assertEqual(self.prepared()["events"][0]["input"], {"flag": "true"})
        self.assertEqual(self.prepared()["restored_fields"], {})

    def test_full_source_other_conversation_or_directory_rejected(self):
        elsewhere = self.root / "brain/other-conversation/.system_generated/logs/transcript_full.jsonl"
        write(elsewhere, self.full_rows)
        with self.assertRaisesRegex(ValueError, "requested conversation"):
            self.prepared(full_source=elsewhere)
        elsewhere = self.root / "other-brain" / SESSION / ".system_generated/logs/transcript_full.jsonl"
        write(elsewhere, self.full_rows)
        with self.assertRaisesRegex(ValueError, "different source directories"):
            self.prepared(full_source=elsewhere)

    def test_serialized_arg_type_mismatch_is_not_a_reliable_match(self):
        self.short_rows = [row(0, "PLANNER_RESPONSE", tool_calls=[{"name": "t", "args": {"value": "1"}}])]
        self.full_rows = [row(0, "PLANNER_RESPONSE", tool_calls=[{"name": "t", "args": {"value": True}}])]
        self.save()
        with self.assertRaisesRegex(ValueError, "arguments differ"):
            self.prepared()

    def test_private_or_unclassified_truncation_does_not_require_export(self):
        self.short_rows = [row(0, "USER_INPUT", content="<USER_REQUEST>public</USER_REQUEST>"),
                           row(1, "GENERIC", content=PRIVATE, truncated_fields=["content"], thinking=PRIVATE)]
        write(self.source, self.short_rows)
        self.full.unlink()
        p = self.prepared()
        self.assertEqual(len(p["events"]), 1)
        self.assertNotIn(PRIVATE, json.dumps(p))

    def test_identity_and_duplicate_matching_fail_closed(self):
        self.full_rows[1]["created_at"] = "2026-02-01T00:00:01Z"
        self.save()
        with self.assertRaisesRegex(ValueError, "identity does not match"):
            self.prepared()
        _, self.full_rows = fixtures()
        self.full_rows.insert(2, deepcopy(self.full_rows[1]))
        self.save()
        with self.assertRaisesRegex(ValueError, "Repeated or reordered"):
            self.prepared()
        with self.assertRaisesRegex(ValueError, "Repeated or reordered"):
            self.prepared("1")

    def test_missing_and_still_truncated_full_records_fail_closed(self):
        self.full_rows = [x for x in self.full_rows if x["step_index"] != 1]
        self.save()
        with self.assertRaisesRegex(ValueError, "full record is missing"):
            self.prepared()
        _, self.full_rows = fixtures()
        self.full_rows[1]["truncated_fields"] = ["tool_calls"]
        self.save()
        with self.assertRaisesRegex(ValueError, "still truncated"):
            self.prepared()

    def test_unmarked_content_differences_are_not_recovered(self):
        self.full_rows[0]["content"] += "unexpected"
        self.save()
        with self.assertRaisesRegex(ValueError, "Untruncated.*differs"):
            self.prepared()

    def test_step_cutoff_and_invalid_cutoff(self):
        p = self.prepared("1")
        self.assertEqual(p["through_id"], "1")
        self.assertEqual([e["source_step_index"] for e in p["events"]], [0, 0, 1])
        for bad in ["-1", "ag:1:tool:1", "missing", "99"]:
            with self.assertRaises(ValueError):
                self.prepared(bad)

    def test_unknown_record_wrapper_and_truncation_contract(self):
        for mutate in [lambda: self.short_rows[0].update(type="ALIEN"),
                       lambda: self.short_rows[0].update(content="unsafe outside<USER_REQUEST>x</USER_REQUEST>"),
                       lambda: self.short_rows[1].update(truncated_fields=["unknown"])]:
            self.short_rows, self.full_rows = fixtures()
            mutate()
            self.save()
            with self.assertRaises(ValueError):
                self.prepared()

    def test_partial_tail_and_unfinished_public_record(self):
        self.source.write_bytes(self.source.read_bytes() + b'{"thinking":"' + PRIVATE.encode())
        self.assertTrue(any("partial final line" in x for x in self.prepared()["warnings"]))
        self.short_rows[3]["status"] = self.full_rows[3]["status"] = "RUNNING"
        self.save()
        self.assertEqual(len(self.prepared()["events"]), 3)
        with self.assertRaisesRegex(ValueError, "cutoff was not reached"):
            self.prepared("3")

    def test_first_repeat_increment_and_text_exactness(self):
        first = self.archived()
        pointer = self.root / "archive/current.json"
        old_pointer = pointer.read_bytes()
        self.assertEqual(first["added"], 4)
        self.assertEqual(self.archived()["added"], 0)
        self.assertEqual(pointer.read_bytes(), old_pointer)
        version = json.loads(pointer.read_text(encoding="utf-8"))["version"]
        report = json.loads((pointer.parent / "versions" / version / "verification.json").read_text(encoding="utf-8"))
        self.assertTrue(report["all_original_text_exact"])
        self.assertEqual(report["source_cutoff_step"], "4")
        self.short_rows.append(row(5, "USER_INPUT", content="<USER_REQUEST>Increment</USER_REQUEST>"))
        self.full_rows.append(deepcopy(self.short_rows[-1]))
        self.save()
        self.assertEqual(self.archived()["added"], 1)
        self.assertTrue((pointer.parent / "versions" / version).is_dir())

    def test_fixed_cutoff_stable_after_source_append(self):
        self.archived(through_id="1")
        old = (self.root / "archive/current.json").read_bytes()
        self.short_rows.append(row(5, "USER_INPUT", content="<USER_REQUEST>new</USER_REQUEST>"))
        self.full_rows.append(deepcopy(self.short_rows[-1]))
        self.save()
        self.assertFalse(self.archived(through_id="1")["changed"])
        self.assertEqual((self.root / "archive/current.json").read_bytes(), old)

    def test_history_and_manual_edits_preserve_previous_archive(self):
        result = self.archived()
        pointer = self.root / "archive/current.json"
        old = pointer.read_bytes()
        self.short_rows[0]["content"] = self.full_rows[0]["content"] = "<USER_REQUEST>changed</USER_REQUEST>"
        self.save()
        with self.assertRaisesRegex(ValueError, "Archived records changed"):
            self.archived()
        self.assertEqual(pointer.read_bytes(), old)
        self.short_rows, self.full_rows = fixtures()
        self.save()
        Path(result["document"]).write_bytes(Path(result["document"]).read_bytes() + b"manual edit")
        with self.assertRaisesRegex(ValueError, "preserve manual edits"):
            self.archived()
        self.assertEqual(pointer.read_bytes(), old)

    def test_cli_output_and_archive_never_contain_hidden_values(self):
        cmd = [sys.executable, "-B", str(ROOT / "scripts/review.py"), "--source-format", "antigravity",
               "--source", str(self.source), "--session", SESSION, "--through-id", "3", "--view", "records"]
        run = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn(PRIVATE, run.stdout + run.stderr)
        self.assertEqual(json.loads(run.stdout)["through_id"], "3")
        self.archived()
        for p in (self.root / "archive").rglob("*"):
            if p.is_file():
                self.assertNotIn(PRIVATE.encode(), p.read_bytes(), str(p))
        self.short_rows[0]["type"] = PRIVATE
        self.save()
        failed = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertNotIn(PRIVATE, failed.stdout + failed.stderr)


if __name__ == "__main__":
    unittest.main()
