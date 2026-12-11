"""Offline regression tests for the archive's display-only reply headings."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import archive
from test_archive import message, source


def display_for(text, kind="final_answer", **event_fields):
    events = [{"id": "a", "kind": kind, "text": text, **event_fields}]
    doc, spans, fenced = archive.render(events, archive.default_summary(), "session-one", "test")
    span = spans[0]
    return doc, doc[span["start"]:span["end"]], span, fenced


class ReplyHeadingTests(unittest.TestCase):
    def test_reversible_role_collisions_one_through_six(self):
        headings = ["二、沟通记录", "用户", "Agent", "正式回复", "H5", "H6"]
        original = "前文\r\n" + "".join(f"{'#' * n} {text} ##\r\n后文{n}\r\n"
                                         for n, text in enumerate(headings, 1))
        doc, display, span, fenced = display_for(original)
        for heading in headings:
            self.assertIn(f"\r\n\r\n**{heading}**\r\n\r\n", display)
        self.assertEqual(doc.count("\n# 二、沟通记录\n"), 1)
        self.assertEqual(doc.count("\n### Agent\n"), 1)
        self.assertEqual(doc.count("\n#### 正式回复\n"), 1)
        self.assertEqual(fenced, [])
        self.assertEqual(span["transformation"], "reply_headings_v1")
        self.assertEqual(len(span["heading_edits"]), 6)
        self.assertEqual(archive.restore_reply_headings(display, span["heading_edits"]), original)
        repaired = display.replace("**正式回复**", "**伪造回复**")
        with self.assertRaisesRegex(ValueError, "Displayed reply heading altered"):
            archive.restore_reply_headings(repaired, span["heading_edits"])

    def test_preserve_fences_with_short_wrong_and_invalid_closers(self):
        backtick = chr(96)
        code = (
            f"{backtick * 4}markdown\r\n"
            "# 保留反引号代码标题\r\n"
            f"{backtick * 3}\r\n"
            "##### 短闭合仍在代码中\r\n"
            "~~~~~\r\n"
            f"{backtick * 5} extra\r\n"
            "### 多余字样不可闭合\r\n"
            f"  {backtick * 5}\t\r\n"
            "~~~text\r\n"
            "# 波浪号代码标题\r\n"
            f"{backtick * 6}\r\n"
            "# 不同标记仍在代码中\r\n"
            "  ~~~~~ \t\r\n"
        )
        original = "# 外层一\r\n\r\n" + code + "\r\n###### 外层二"
        _, display, span, fenced = display_for(original)
        self.assertEqual(fenced, [])
        self.assertEqual(display.count(code), 1)
        self.assertIn("**外层一**", display)
        self.assertTrue(display.endswith("**外层二**"))
        self.assertEqual(archive.restore_reply_headings(display, span["heading_edits"]), original)

    def test_preserve_code_inside_list_and_quote(self):
        ticks = chr(96) * 3
        list_code = f"- {ticks}md\n  # list code\n  {ticks}\n"
        quote_code = f"> {ticks}md\n> # quote code\n> {ticks}\n"
        original = list_code + "\n" + quote_code + "\n## Outside\n"
        _, display, span, fenced = display_for(original)
        self.assertEqual(fenced, [])
        self.assertIn(list_code, display)
        self.assertIn(quote_code, display)
        self.assertIn("**Outside**", display)
        self.assertEqual(archive.restore_reply_headings(display, span["heading_edits"]), original)

    def test_plain_text_other_roles_and_unsafe_syntax_keep_original(self):
        plain = "普通正文 # 行内\n#没有空格\n####### 不是标题\n    # 缩进代码\n下一段\n"
        _, display, span, fenced = display_for(plain)
        self.assertEqual((display, span["transformation"], fenced), (plain, "none", []))
        raw_user = "# 用户原话\r\n不变\r\n"
        _, display, span, fenced = display_for(raw_user, kind="user")
        self.assertEqual((display, span["transformation"], fenced), (raw_user, "none", ["a"]))
        raw_reply = "# 外层一\n\n" + chr(96) * 3 + "\n# 未闭合中的内容"
        _, display, span, fenced = display_for(raw_reply)
        self.assertEqual((display, span["transformation"], fenced), (raw_reply, "none", ["a"]))
        setext = "# 外层一\n\n保留旧处理\n======\n"
        _, display, span, fenced = display_for(setext)
        self.assertEqual((display, span["transformation"], fenced), (setext, "none", ["a"]))

    def test_empty_heading_and_closing_marker(self):
        original = "## ###\r\n\r\n  ## **强调** ###\r\n\r\n## 保留\\###   "
        _, display, span, fenced = display_for(original)
        self.assertEqual(fenced, [])
        self.assertEqual(display, "\r\n\r\n  __**强调**__\r\n\r\n**保留\\###**")
        self.assertEqual(archive.restore_reply_headings(display, span["heading_edits"]), original)

    def test_unclassified_native_reply_stays_out_of_operations(self):
        events = [
            {"id": "codex-op", "kind": "commentary", "text": "普通公开进度"},
            {"id": "native", "kind": "commentary", "native_phase": "unclassified", "text": "## 真实公开回复\n原话\n"},
            {"id": "known", "kind": "final_answer", "text": "## 已有正式回复\n"},
        ]
        timing = {"note": "time", "messages": {"known": {"display": "2026-12-11 06:16:00"}}}
        doc, spans, fenced = archive.render(events, archive.default_summary(), "session-one", "test", timing)
        self.assertFalse(fenced)
        self.assertIn("#### 推理与操作记录\n\n> 普通公开进度", doc)
        self.assertIn("#### 公开回复（阶段未标记）\n\n**真实公开回复**", doc)
        self.assertIn("#### 正式回复\n\n*2026-12-11 06:16:00*\n\n**已有正式回复**", doc)
        self.assertEqual(doc.count("#### 正式回复"), 1)
        self.assertEqual(spans[1]["kind"], "commentary")
        self.assertEqual(archive.restore_reply_headings(doc[spans[1]["start"]:spans[1]["end"]], spans[1]["heading_edits"]),
                         events[1]["text"])

    def test_changed_headings_upgrade_same_source_with_prior_version_preserved(self):
        parents = Path(__file__).resolve().parents
        raw_base = parents[4] / "base/skills/conversation-archive/scripts/archive.py" if len(parents) > 4 else None
        if raw_base is not None and raw_base.exists():
            old_spec = importlib.util.spec_from_file_location("frozen_archive", raw_base)
            old = importlib.util.module_from_spec(old_spec)
            old_spec.loader.exec_module(old)
            legacy_run = old.run
        else:
            def legacy_run(**kwargs):
                def unmodified_reply(text):
                    return text, [], archive.conflicts(text)
                with patch.object(archive, "render_reply_headings", side_effect=unmodified_reply):
                    return archive.run(**kwargs)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inp = root / "source.jsonl"
            rules = root / "rules.md"
            out = root / "completed"
            original = "# 二、沟通记录\r\n\r\n###### 小标题\r\n"
            inp.write_bytes(source(message("u1","# 原用户标题"), message("a1",original,"assistant","final_answer")))
            rules.write_text("#### 推理与操作记录",encoding="utf-8")
            kwargs = dict(source=inp, session="session-one", title="历史保全", output=out, rules=rules)
            old_receipt = legacy_run(**kwargs)
            old_dir = Path(old_receipt["document"]).parent
            old_payload = {p.name:p.read_bytes() for p in old_dir.iterdir()}
            new_receipt = archive.run(**kwargs)
            new_dir = Path(new_receipt["document"]).parent
            self.assertNotEqual(old_dir, new_dir)
            self.assertEqual(new_receipt["added"], 0)
            self.assertEqual({p.name:p.read_bytes() for p in old_dir.iterdir()}, old_payload)
            self.assertEqual((new_dir/"archive.json").read_bytes(), old_payload["archive.json"])
            self.assertEqual((new_dir/"tools.json").read_bytes(), old_payload["tools.json"])
            self.assertEqual((new_dir/"timing.json").read_bytes(), old_payload["timing.json"])
            report = json.loads((new_dir/"verification.json").read_bytes())
            self.assertEqual(report["previous_version"], old_dir.name)
            self.assertEqual(report["reply_heading_render_version"], "reply_headings_v1")
            self.assertTrue(report["all_original_text_exact"])
            pointer = (out/"current.json").read_bytes()
            snapshot = {p.name:p.read_bytes() for p in new_dir.iterdir()}
            self.assertFalse(archive.run(**kwargs)["changed"])
            self.assertEqual((out/"current.json").read_bytes(), pointer)
            self.assertEqual({p.name:p.read_bytes() for p in new_dir.iterdir()}, snapshot)

            unchanged = root / "unchanged"
            kwargs["output"] = unchanged
            inp.write_bytes(source(message("u2","原用户句子"), message("a2","普通正式回复","assistant","final_answer")))
            old_receipt = legacy_run(**kwargs)
            self.assertEqual(archive.run(**kwargs), {
                "added":0, "changed":False, "counts":old_receipt["counts"], "document":old_receipt["document"]
            })


if __name__ == "__main__":
    unittest.main()
