"""Offline tests for the reviewer identity and comment guard."""
import hashlib
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.request = dict(featureTable="https://example.feishu.cn/base/B?table=tblT&view=vewV",
                            workspaceFileKey="W", record="recR", code="X01", name="Sample",
                            kind="Feature", version="V1", frame="https://www.figma.com/design/W/A?node-id=1-2",
                            summary="Draft", tested="Static", focus="Entry", qaPassed=True)
        self.posts, self.cards = [], []
        self.sender, self.target, self.app = "ou_author", "ou_reviewer", "cli_example"
        self.directory_id, self.active = self.target, True
        self.recipient, self.author = self.target, self.sender
        script = Path(__file__).resolve().parents[2] / "skills/product/aios-ux-draft/scripts/review.py"
        with patch.object(sys, "path", [str(script.parent)] + sys.path):
            self.send = runpy.run_path(str(script))["handoff"]
        self.send.__globals__["cli"] = self.fake_cli
        home = patch.object(Path, "home", return_value=self.root)
        home.start()
        self.addCleanup(home.stop)
        self.cfg = self.root / ".config/aios-ux-draft/reviewer.json"
        self.cfg.parent.mkdir(parents=True)
        self.cfg.write_text(json.dumps(dict(reviewer="Reviewer", appId=self.app, reviewerOpenId=self.target)))
        self.preview = self.send(self.request)["preview"]

    def fake_cli(self, *args):
        op = args[1]
        if op == "+search-user":
            self.assertEqual(args[args.index("--user-ids")+1], self.target)
            return dict(data=dict(has_more=False, users=[dict(localized_name="Reviewer", open_id=self.directory_id,
                                                            is_activated=self.active, is_cross_tenant=False)]))
        if op == "+record-list":
            return dict(data=dict(has_more=False, record_id_list=["recR"], fields=["功能编号","功能","记录类型"],
                                  data=[["X01", "Sample", ["Feature"]]]))
        if op == "+list-comments":
            return dict(data=dict(has_more=False, items=self.cards))
        self.assertEqual(op, "+add-comment")
        self.assertEqual(args[args.index("--block-id")+1], "tblT!recR!vewV")
        parts = json.loads(args[args.index("--content")+1])
        self.assertEqual([p for p in parts if p["type"] == "mention_user"],
                         [dict(type="mention_user", mention_user=self.target)])
        if "--dry-run" in args:
            anchor = dict(block_id="tblT", base_record_id="recR", base_view_id="vewV")
            body = dict(anchor=anchor, file_type="bitable", reply_elements=parts)
            return dict(dry_run=True, data=dict(file_token="B", api=[dict(body=body)],
                        context=dict(app_id=self.app, user_open_id=self.sender)))
        self.posts.append(parts)
        elements = [dict(person=dict(user_id=self.recipient)), dict(text_run=dict(text=parts[1]["text"]))]
        reply = dict(user_id=self.author, extra=dict(notify_extra=dict(table="tblT", record="recR")),
                     content=dict(elements=elements))
        self.cards.append(dict(comment_id="one", reply_list=dict(replies=[reply])))
        return dict(data=dict(comment_id="one"))

    def submit(self):
        return self.send(self.request, self.preview, self.root)["status"]

    def fake_team(self):
        import team_config as team
        self.team = team
        self.data = dict(featureTable=self.request["featureTable"], figma=dict(workspaceFileKey="W"),
                         review=json.loads(self.cfg.read_text()))
        self.payload = json.dumps(self.data, sort_keys=True, separators=(",", ":")).encode()
        check = patch.object(team, "EXPECTED", hashlib.sha256(self.payload).hexdigest())
        check.start()
        self.addCleanup(check.stop)

    def test_first_use_and_upgrade(self):
        self.fake_team()
        self.cfg.write_text('{"reviewer":"Wrong"}')
        with patch.object(self.team.shutil, "which", return_value="gh"), patch.object(
                self.team.subprocess, "run", return_value=Mock(returncode=0, stdout=self.payload)) as fetch:
            self.assertEqual(self.team.resolve(), self.data)
            self.assertEqual(self.team.resolve(), self.data)
            fetch.assert_called_once()
        self.assertEqual(self.send(self.request)["reviewer"], "Reviewer")
        self.assertFalse(self.posts)
        self.assertIn("Wrong", self.cfg.read_text())

    def test_no_access_and_connector_import(self):
        self.fake_team()
        with patch.object(self.team.shutil, "which", return_value=None), self.assertRaises(ValueError):
            self.team.resolve()
        self.assertFalse(self.team.path().exists())
        self.assertEqual(self.team.install(json.dumps(self.data, indent=2)), self.data)
        with self.assertRaises(ValueError):
            self.team.install(b'{}')
        self.assertEqual(self.team.resolve(), self.data)

    def test_changed_data_blocks_handoff(self):
        self.fake_team()
        self.team.install(self.payload)
        with self.assertRaises(ValueError):
            self.send(dict(self.request, featureTable=self.request["featureTable"] + "&test=1"))
        self.team.path().write_text("{}")
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def test_walkthrough_and_preview(self):
        self.request.update(prototype="https://www.figma.com/proto/W/A?node-id=1-2",
                            recording="https://example.feishu.cn/file/videoA")
        draft = self.send(self.request)
        for key in ("prototype", "recording"):
            self.assertIn(self.request[key], draft["comment"])
        with self.assertRaises(ValueError):
            self.submit()
        self.preview = draft["preview"]
        self.request["recording"] = "https://example.feishu.cn/file/videoB"
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)
        self.preview = self.send(self.request)["preview"]
        self.assertIn("已核实", self.submit())
        self.assertEqual(len(self.posts), 1)

    def test_reject_unshareable_links(self):
        for key, link in [
                ("recording", "file:///tmp/movie.mp4"),
                ("recording", "https://other.feishu.cn/file/movie"),
                ("recording", "https://example.feishu.cn/file/movie?token=private"),
                ("recording", "https://example.feishu.cn/file/movie\nmore"),
                ("prototype", "https://www.figma.com/proto/Other/A?node-id=1-2"),
                ("prototype", "https://www.figma.com/design/W/A?node-id=1-2")]:
            with self.subTest(key=key, link=link), self.assertRaises(ValueError):
                self.send(dict(self.request, **{key: link}))
        self.assertFalse(self.posts)

    def test_confirm_once(self):
        self.assertFalse(self.posts)
        self.assertIn("已核实", self.submit())
        self.assertIn("已存在", self.submit())
        self.assertEqual(len(self.posts), 1)

    def test_wrong_author_and_self(self):
        for actor in (self.target, "ou_other", ""):
            self.sender = actor
            with self.assertRaises(ValueError):
                self.submit()
        self.assertFalse(self.posts)

    def test_task_cannot_select_target(self):
        for key in ("reviewer", "reviewerOpenId", "sender", "mention_user", "target"):
            with self.assertRaises(ValueError):
                self.send(dict(self.request, **{key: self.sender}))
        self.assertFalse(self.posts)

    def test_untrusted_identity(self):
        for key, value in (("directory_id", self.sender), ("active", False), ("app", "cli_other")):
            with patch.object(self, key, value), self.assertRaises(ValueError):
                self.submit()
        self.cfg.unlink()
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def test_self_mention_in_readback_is_not_success(self):
        self.recipient = self.sender
        self.assertIn("待核实", self.submit())
        with self.assertRaises(ValueError):
            self.submit()
        self.assertEqual(len(self.posts), 1)

    def test_unexpected_author_in_readback(self):
        self.author = "ou_other"
        self.assertIn("待核实", self.submit())

    def test_extra_mention(self):
        self.submit()
        self.cards[0]["reply_list"]["replies"][0]["content"]["elements"].append(dict(person=dict(user_id=self.sender)))
        with self.assertRaises(ValueError):
            self.submit()
        self.assertEqual(len(self.posts), 1)

    def test_changed_version(self):
        self.request["version"] = "V2"
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)


if __name__ == "__main__":
    unittest.main()
