import importlib.util
import tempfile
import unittest
import json
from pathlib import Path
import xml.etree.ElementTree as ET

SCRIPT = Path(__file__).resolve().parents[2] / "skills/personal-log/scripts/check-rollover.py"
spec = importlib.util.spec_from_file_location("rollover_check", SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def snapshot(revision, day, done="false", strike=True, bold=True, history=True):
    closed = '<del><a href="https://example.org/task">finished</a></del>' if strike else '<a href="https://example.org/task">finished</a>'
    emphasis = "<b>continue</b>" if bold else "continue"
    xml = (f'<h1>TODO</h1><h2>{day}</h2><checkbox done="false">group'
           f'<checkbox done="{done}">{emphasis}</checkbox>'
           f'<checkbox done="{done}">{closed}</checkbox>'
           '<checkbox done="false">pending</checkbox></checkbox>'
           '<h1>12/2026</h1><h2>12/20/2026</h2>'
           f'<checkbox done="{"true" if history else "false"}">finished</checkbox>')
    return revision, ET.fromstring("<root>" + xml + "</root>")


class RolloverTests(unittest.TestCase):
    def setUp(self):
        self.before = snapshot(1, "12/20/2026", done="true", strike=False)

    def test_uncheck_then_strike_preserves_history_and_source(self):
        after = snapshot(2, "12/21/2026")
        original = ET.tostring(self.before[1])
        self.assertTrue(checker.check(self.before, after, "12/20/2026", "12/21/2026")["passed"])
        self.assertEqual(original, ET.tostring(self.before[1]))
        self.assertEqual(after[1][-1].get("done"), "true")

    def test_date_and_strike_alone_do_not_pass(self):
        result = checker.check(self.before, snapshot(2, "12/21/2026", done="true"), "12/20/2026", "12/21/2026")
        self.assertFalse(result["passed"])
        self.assertIn("old_day_checkmark_retained", {x["issue"] for x in result["differences"]})

    def test_strike_and_bold_are_checked_independently(self):
        self.assertFalse(checker.check(self.before, snapshot(2, "12/21/2026", strike=False), "12/20/2026", "12/21/2026")["passed"])
        self.assertFalse(checker.check(self.before, snapshot(2, "12/21/2026", bold=False), "12/20/2026", "12/21/2026")["passed"])

    def test_already_unchecked_pending_item_needs_no_strike(self):
        self.assertTrue(checker.check(self.before, snapshot(2, "12/21/2026"), "12/20/2026", "12/21/2026")["passed"])

    def test_old_revision_wrong_day_and_fragment_rejected(self):
        with self.assertRaises(ValueError):
            checker.check(self.before, snapshot(1, "12/21/2026"), "12/20/2026", "12/21/2026")
        with self.assertRaises(ValueError):
            checker.current(self.before[1], "12/21/2026")
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "snapshot.json"
            file.write_text(json.dumps({"ok": True, "identity": "user", "data": {"document": {
                "document_id": "synthetic", "revision_id": 1, "content": "<fragment/>"}}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                checker.load(file, "synthetic")
            with self.assertRaises(ValueError):
                checker.load(file, "another-user")


if __name__ == "__main__":
    unittest.main()
