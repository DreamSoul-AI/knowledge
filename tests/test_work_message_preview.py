import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "knowledge-update" / "scripts"))
from catalog import package_path

sys.path.insert(0, str(package_path(ROOT, "work-message") / "scripts"))
import preview_boards


class NestedPreviewTests(unittest.TestCase):
    def setUp(self):
        self.summary = {
            "version": 1,
            "date": "2026-12-18",
            "items": [{
                "id": "release",
                "state": "done",
                "visibility": "shareable",
                "sources": ["fixture"],
                "text": "技能更新",
                "children": [
                    "旧格式单层条目",
                    {"text": "技能 Skill", "children": [
                        "[技能甲](https://dreamsoul.feishu.cn/docx/Abc123)",
                        "[技能乙](https://example.com/b)",
                    ]},
                ],
            }],
        }
        self.routing = {
            "version": 1,
            "date": "2026-12-18",
            "boards": [{
                "id": "main",
                "label": "主板",
                "sections": [{"group": "全体", "start_number": 12, "items": ["release"]}],
            }],
        }

    def test_two_levels_keep_links_and_numbering_in_markdown_and_xml(self):
        markdown, xml, _ = preview_boards.generate(
            self.summary, self.routing, {"Abc123": "技能甲"}
        )
        self.assertIn("12. 技能更新\n    - 旧格式单层条目\n    - 技能 Skill\n      - [技能甲]", markdown["main"])
        root = ET.fromstring(f"<fragment>{xml['main']}</fragment>")
        row = root.find("./ol/li")
        self.assertEqual(row.get("seq"), "12")
        self.assertEqual([node.text for node in row.findall("./ul/li")], ["旧格式单层条目", "技能 Skill"])
        self.assertEqual(len(row.findall("./ul/li[2]/ul/li")), 2)
        self.assertEqual(row.find("./ul/li[2]/ul/li[1]/cite").get("doc-id"), "Abc123")

    def test_invalid_depth_and_missing_parent_are_rejected(self):
        for source in (
            "1. 结果\n     - 孤立条目\n",
            "1. 结果\n   - 一级\n     - 二级\n       - 三级\n",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                preview_boards.body(source, {})

    def test_nested_item_requires_nonempty_single_line_children(self):
        self.summary["items"][0]["children"] = [{"text": "父项", "children": []}]
        with self.assertRaises(ValueError):
            preview_boards.build(self.summary, self.routing)


if __name__ == "__main__":
    unittest.main()
