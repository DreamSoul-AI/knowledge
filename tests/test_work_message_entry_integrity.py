import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "knowledge-update" / "scripts"))
from catalog import package_path

sys.path.insert(0, str(package_path(ROOT, "work-message") / "scripts"))
import check_board_publication


class EntryIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.item = {
            "name": "guide",
            "contains": "试用说明",
            "expected_groups": [{"h3": "使用组"}],
            "expected_entry": (
                '<li id="expected">【知会】试用说明已更新'
                '<ul><li>查看<a href="https://example.invalid/guide">操作指南</a>，'
                '<b>手机端尚未实测</b></li></ul></li>'
            ),
        }

    def message(self, content, group=None):
        node = ET.fromstring(content)
        return (group if group is not None else self.item["expected_groups"][0], node)

    def test_keeps_full_ordered_entry_links_and_emphasis(self):
        actual = self.message(
            '<li id="generated" seq-marker="8.">【知会】试用说明已更新'
            '<ul><li>查看<a href="https://example.invalid/guide">操作指南</a>，'
            '<strong>手机端尚未实测</strong></li></ul></li>'
        )
        self.assertTrue(check_board_publication.check_entry(self.item, [actual])["passed"])

    def test_rejects_missing_reference(self):
        actual = self.message(
            '<li id="generated">【知会】试用说明已更新'
            '<ul><li>查看操作指南，<b>手机端尚未实测</b></li></ul></li>'
        )
        self.assertFalse(check_board_publication.check_entry(self.item, [actual])["passed"])

    def test_rejects_wrong_reference_target(self):
        actual = self.message(
            '<li id="generated">【知会】试用说明已更新'
            '<ul><li>查看<a href="https://example.invalid/other">操作指南</a>，'
            '<b>手机端尚未实测</b></li></ul></li>'
        )
        self.assertFalse(check_board_publication.check_entry(self.item, [actual])["passed"])

    def test_rejects_flattened_subitems(self):
        actual = self.message(
            '<li id="generated">【知会】试用说明已更新：查看'
            '<a href="https://example.invalid/guide">操作指南</a>，'
            '<b>手机端尚未实测</b></li>'
        )
        self.assertFalse(check_board_publication.check_entry(self.item, [actual])["passed"])

    def test_rejects_duplicates_and_wrong_group(self):
        actual = self.message(
            '<li id="generated">【知会】试用说明已更新'
            '<ul><li>查看<a href="https://example.invalid/guide">操作指南</a>，'
            '<b>手机端尚未实测</b></li></ul></li>'
        )
        duplicate = check_board_publication.check_entry(self.item, [actual, actual])
        misplaced = check_board_publication.check_entry(
            self.item, [self.message(ET.tostring(actual[1], encoding="unicode"), {"h3": "别组"})]
        )
        self.assertFalse(duplicate["passed"])
        self.assertFalse(misplaced["passed"])

    def test_board_check_reports_expected_link_when_output_loses_it(self):
        class Snapshot:
            filename = "after.json"
            revision = 2
            messages = [(
                {"h3": "使用组"},
                ET.fromstring(
                    '<li id="generated" seq-marker="1.">【知会】试用说明已更新'
                    '<ul><li>查看操作指南，<b>手机端尚未实测</b></li></ul></li>'
                ),
            )]

            def require_same_scope(self, other):
                self.assertion_scope = other.filename

        snapshots = {"after.json": Snapshot(), "before.json": Snapshot()}
        check = check_board_publication.check_board({
            "name": "board",
            "snapshot": "after.json",
            "board_baseline": "before.json",
            "numbered_groups": [],
            "items": [self.item],
        }, snapshots.__getitem__)
        entry_check = next(row for row in check["checks"] if row["check"] == "entry_xml")
        self.assertFalse(check["passed"])
        self.assertEqual(entry_check["expected_references"][0]["target"], "https://example.invalid/guide")
        self.assertEqual(entry_check["actual_references"], [])


if __name__ == "__main__":
    unittest.main()
