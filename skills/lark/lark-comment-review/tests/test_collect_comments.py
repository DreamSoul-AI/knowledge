"""Deterministic synthetic verification. No network or subprocess invocation."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import collect_comments as comments

ROOT = Path(__file__).resolve().parent
A = "https://synthetic.feishu.cn/docx/fixtureA"
B = "https://synthetic.feishu.cn/docx/fixtureB"


def reply(identifier, text, mentions=()):
    return {"reply_id": identifier, "user_id": "author-demo", "create_time": 100,
            "update_time": 200, "content": {"elements": [
                {"type": "text_run", "text_run": {"text": text}}] + [
                    {"type": "person", "person": {"user_id": person}} for person in mentions]}}


def page(items, cursor="", token="fixtureA"):
    return {"file_token": token, "file_type": "docx", "items": items,
            "has_more": bool(cursor), "page_token": cursor}


def card(identifier, replies, more=False, deleted=False):
    return {"comment_id": identifier, "is_solved": False, "has_more": more,
            "reply_list": {"replies": replies}, "relation": {"content_deleted": deleted}}


def fixture():
    data = {
        A: {"comments": {
            "": page([card("c1", [reply("r1", "检查接口")], True)], "next"),
            "next": page([card("c2", [reply("r3", "字面 @Codex TODO")], deleted=True)])},
            "c1": {"": page([reply("r1", "检查接口")], "reply-next"),
                   "reply-next": page([reply("r2", "TODO 请修复分页", ["bot-demo"])])}},
        B: {"comments": {"": page([card("c3", [reply("r4", "普通评论")])], token="fixtureB")}}
    }
    for url, threads in data.items():
        for comment_page in threads["comments"].values():
            for root in comment_page["items"]:
                cid = root["comment_id"]
                if cid not in threads:
                    threads[cid] = {"": page(copy.deepcopy(root["reply_list"]["replies"]), token="fixtureA" if url == A else "fixtureB")}
        for cid, reply_pages in threads.items():
            if cid != "comments":
                for reply_page in reply_pages.values():
                    reply_page["comment_id"] = cid
    return data



class Verification(unittest.TestCase):
    def collect(self, data=None, state=None, max_pages=100):
        return comments.collect({"account_id": "account-demo", "documents": [{"url": A}, {"url": B}]},
                                state or {"version": 1, "documents": {}},
                                comments.FixtureAdapter(data or fixture()), max_pages=max_pages)

    def test_two_level_pagination_and_followup_mention(self):
        data = self.collect()
        self.assertTrue(data["last_run"]["complete"])
        self.assertEqual(len(comments.search(data)), 4)
        self.assertEqual([r["reply_id"] for r in comments.search(data, mention="bot-demo")], ["r2"])
        self.assertEqual(len(comments.search(data, text="TODO")), 2)
        self.assertEqual(len(comments.search(data, author="other")), 0)
        self.assertEqual(len(comments.search(data, since=201)), 0)
        self.assertEqual(comments.search(data, text="字面")[0]["mentions"], [])

    def test_repeat_and_updated_reply(self):
        state = self.collect()
        state = self.collect(state=state)
        self.assertEqual(len(comments.search(state)), 4)
        updated = fixture()
        updated[A]["c1"]["reply-next"]["items"][0]["content"]["elements"][0]["text_run"]["text"] = "TODO 已补充分页说明"
        state = self.collect(updated, state)
        self.assertEqual(len(comments.search(state)), 4)
        self.assertEqual(len(comments.search(state, text="已补充")), 1)

    def test_failure_retains_previous_complete_document(self):
        state = self.collect()
        old_rows = copy.deepcopy(state["documents"][A]["rows"])
        broken = fixture()
        broken[A]["comments"]["next"] = {"error": "synthetic mid-page failure"}
        state = self.collect(broken, state)
        self.assertFalse(state["last_run"]["complete"])
        self.assertEqual(state["documents"][A]["rows"], old_rows)
        self.assertTrue(all(row["stale"] for row in comments.search(state) if row["url"] == A))
        self.assertTrue(state["last_run"]["statuses"][B]["complete"])

    def test_reply_failure_and_no_prior_snapshot(self):
        broken = fixture()
        broken[A]["c1"]["reply-next"] = {"error": "synthetic reply failure"}
        state = self.collect(broken)
        self.assertNotIn(A, state["documents"])
        self.assertFalse(state["last_run"]["statuses"][A]["stale"])
        self.assertEqual(len(comments.search(state)), 1)

    def test_cycles_page_limits_and_missing_completeness(self):
        for mode in ("cycle", "limit", "invalid"):
            with self.subTest(mode=mode):
                data = fixture()
                if mode == "cycle":
                    data[A]["comments"]["next"]["has_more"] = True
                    data[A]["comments"]["next"]["page_token"] = "next"
                if mode == "invalid":
                    del data[A]["comments"][""]["has_more"]
                state = self.collect(data, max_pages=1 if mode == "limit" else 100)
                self.assertFalse(state["last_run"]["statuses"][A]["complete"])

    def test_scope_isolation_and_persistence(self):
        state = self.collect()
        state = comments.collect({"account_id": "account-demo", "documents": [{"url": B}]}, state, comments.FixtureAdapter(fixture()))
        self.assertEqual(len(comments.search(state)), 1)
        self.assertIn(A, state["documents"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            comments.write_json(path, state)
            self.assertEqual(comments.read_json(path), state)
        with self.assertRaises(ValueError):
            comments.scope_urls({"documents": [{"url": "https://example.com/docx/no"}]})

    def test_cli_adapter_read_only_contract_and_envelope(self):
        response = SimpleNamespace(returncode=0, stdout=json.dumps(
            {"ok": True, "identity": "user", "data": page([])}))
        with patch.object(comments.subprocess, "run", return_value=response) as run:
            adapter = comments.LarkAdapter()
            adapter.page(A, solved="all")
            command = run.call_args.args[0]
            self.assertEqual(command[:3], ["lark-cli", "drive", "+list-comments"])
            self.assertIn("--need-relation", command)
            self.assertEqual(command[command.index("--as") + 1], "user")
            adapter.page(A, "c1", "reply-next")
            command = run.call_args.args[0]
            self.assertEqual(command[2], "+list-replies")
            self.assertIn("reply-next", command)
            response.stdout = json.dumps({"ok": True, "identity": "bot", "data": page([])})
            with self.assertRaises(ValueError):
                adapter.page(A)
            response.returncode = 1
            with self.assertRaises(RuntimeError):
                adapter.page(A)
            with self.assertRaisesRegex(RuntimeError, "whoami exited 1"):
                adapter.verify_identity("account-demo")
            response.returncode = 0
            response.stdout = json.dumps({"identity": "user", "available": False})
            with self.assertRaisesRegex(ValueError, "identity is unavailable"):
                adapter.verify_identity("account-demo")
            response.stdout = json.dumps({"identity": "user", "available": True,
                                         "onBehalfOf": {"openId": "another-account"}})
            with self.assertRaisesRegex(ValueError, "does not match"):
                adapter.verify_identity("account-demo")

    def test_real_card_omitted_reply_flag_and_nullable_elements(self):
        data = fixture()
        del data[A]["comments"][""]["items"][0]["has_more"]
        data[A]["c1"]["reply-next"]["items"][0]["content"]["elements"][1]["text_run"] = None
        data[A]["comments"][""]["items"][0]["relation"] = {
            "content_deleted": False, "relation": '{"positionInfo":{"blockID":"block-demo"}}'}
        state = self.collect(data)
        self.assertTrue(state["last_run"]["complete"])
        row = comments.search(state, mention="bot-demo")[0]
        self.assertEqual(row["block_id"], "block-demo")
        self.assertEqual(row["reply_id"], "r2")

    def test_document_keyed_relation_keeps_the_correct_source_anchor(self):
        for matching_document in (True, False):
            with self.subTest(matching_document=matching_document):
                data = fixture()
                page = data[A]["comments"][""]
                token = page["file_token"] if matching_document else "another-document"
                page["items"][0]["relation"] = {
                    "content_deleted": False,
                    "relation": json.dumps({"22-" + token: {"positionInfo": {"blockID": "block-demo"}}})}
                state = self.collect(data)
                row = comments.search(state, mention="bot-demo")[0]
                self.assertEqual(row["block_id"], "block-demo" if matching_document else None)

    def test_old_root_new_reply_edit_and_window_keep_context(self):
        old = self.collect()
        data = fixture()
        followup = data[A]["c1"]["reply-next"]["items"][0]
        followup["update_time"] = 400
        followup["content"]["elements"][0]["text_run"]["text"] = "updated follow-up"
        scope = {"account_id": "account-demo", "documents": [{"url": A}], "since": 350, "until": 450}
        state = comments.collect(scope, old, comments.FixtureAdapter(data))
        found = comments.search(state, since=350, until=450)
        self.assertEqual([r["reply_id"] for r in found], ["r2"])
        self.assertEqual(state["documents"][A]["changes"]["changed"][0]["before"]["text"], "TODO 请修复分页")
        with tempfile.TemporaryDirectory() as directory:
            comments.export(state, found, directory)
            saved = comments.read_json(Path(directory) / "results.json")
            self.assertEqual({r["reply_id"] for r in saved["thread_context"]}, {"r1", "r2"})

    def test_cross_page_conflict_wrong_thread_and_missing_time_keep_baseline(self):
        baseline = self.collect()
        for mode in ("conflict", "thread", "time", "author", "in_flight_edit"):
            with self.subTest(mode=mode):
                data = fixture()
                page2 = data[A]["c1"]["reply-next"]
                if mode == "conflict":
                    page2["items"].append(reply("r1", "changed during pagination"))
                elif mode == "thread":
                    page2["comment_id"] = "another-thread"
                elif mode == "time":
                    del page2["items"][0]["update_time"]
                elif mode == "author":
                    page2["items"][0]["user_id"] = None
                else:
                    data[A]["c1"][""]["items"][0]["update_time"] = 300
                state = self.collect(data, baseline)
                self.assertFalse(state["last_run"]["statuses"][A]["complete"])
                self.assertEqual(state["documents"][A], baseline["documents"][A])

    def test_not_returned_is_not_withdrawn_and_filter_change_is_not_deletion(self):
        baseline = self.collect()
        data = fixture()
        data[A]["c1"]["reply-next"]["items"] = []
        state = self.collect(data, baseline)
        lost = state["documents"][A]["changes"]["not_returned"]
        self.assertEqual([r["reply_id"] for r in lost], ["r2"])
        self.assertNotIn("completed", lost[0])
        changed_filter = comments.collect({"account_id": "account-demo", "documents": [{"url": A}]},
                                          baseline, comments.FixtureAdapter(data), solved="all")
        self.assertEqual(changed_filter["documents"][A]["changes"]["not_returned"], [])

    def test_retry_failed_only_and_account_isolation(self):
        data = fixture()
        data[A]["c1"]["reply-next"] = {"error": "failed"}
        failed = self.collect(data)
        adapter = comments.FixtureAdapter(fixture())
        scope = {"account_id": "account-demo", "documents": [{"url": A}, {"url": B}]}
        resumed = comments.collect(scope, failed, adapter, retry_failed=True)
        self.assertTrue(resumed["last_run"]["complete"])
        self.assertEqual({call[0] for call in adapter.calls}, {A})
        self.assertEqual(resumed["documents"][B], failed["documents"][B])
        with self.assertRaises(ValueError):
            comments.collect({**scope, "account_id": "other"}, resumed, adapter)
        with self.assertRaises(ValueError):
            comments.collect({**scope, "since": 300}, resumed, adapter, retry_failed=True)

    def test_markdown_sources_are_literal_even_with_images_and_fences(self):
        data = fixture()
        text = "![source image](https://example.invalid/tracker)\n```\n<img src=x>"
        data[A]["c1"][""]["items"][0]["content"]["elements"][0]["text_run"]["text"] = text
        data[A]["comments"][""]["items"][0]["reply_list"]["replies"][0]["content"]["elements"][0]["text_run"]["text"] = text
        state = self.collect(data)
        with tempfile.TemporaryDirectory() as directory:
            comments.export(state, comments.search(state), directory)
            rendered = (Path(directory) / "results.md").read_text(encoding="utf8")
            self.assertIn("> ````text\n> " + text.replace("\n", "\n> ") + "\n> ````", rendered)
            saved = comments.read_json(Path(directory) / "results.json")
            self.assertIn(text, [row["text"] for row in saved["items"]])

    def test_result_failure_does_not_advance_persisted_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scope, source, state = (root / name for name in ("scope.json", "source.json", "state.json"))
            comments.write_json(scope, {"account_id": "account-demo", "documents": [{"url": A}, {"url": B}]})
            comments.write_json(source, fixture())
            comments.write_json(state, self.collect())
            original = state.read_bytes()
            argv = ["collect_comments.py", "collect", "--scope", str(scope), "--fixture", str(source),
                    "--state", str(state), "--output", str(root / "result")]
            with patch.object(sys, "argv", argv), patch.object(comments, "export", side_effect=OSError("output unavailable")):
                with self.assertRaises(OSError):
                    comments.main()
            self.assertEqual(state.read_bytes(), original)



if __name__ == "__main__":
    unittest.main()
