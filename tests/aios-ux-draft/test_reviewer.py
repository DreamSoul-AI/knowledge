"""Offline tests for the reviewer identity and comment guard."""
from copy import deepcopy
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
                            workspaceFileKey="W", record="recR", code="M01", name="Sample",
                            kind="Feature", version="V1", frame="https://www.figma.com/design/W/A?node-id=1-2",
                            summary="Draft", tested="Autoplay", focus="Entry", qaPassed=True)
        scripts = Path(__file__).resolve().parents[2]/"skills/product/aios-ux-draft/scripts"
        with patch.object(sys, "path", [str(scripts)] + sys.path):
            import autoplay, archive
        self.archive = archive
        steps = [dict(source="1:2",title="Open",ms=2000,at=[.4,.8]),
                 dict(source="1:3",title="Saved",ms=3000)]
        manifest = self.root/"draft.json"
        self.request["placement"] = dict(original="abc12345",plan=[],reads=[])
        for n in ("1:2","1:3"):
            self.request["placement"]["plan"].append(dict(source=n,kind="page",quote="进入工作台",trigger="入口",basis="原稿",observed="已显示",result="工作台",matched=True))
            self.request["placement"]["reads"].append(dict(source=n,area=dict(id="1:9",name="M01 · Sample"),
                roots=["M"],chain=[dict(name="M",id="1:8"),dict(id="1:9",name="M01 · Sample",
                siblings=[dict(name="M01 · Sample",x=0,width=1440)])],frame=[0,0,1440,949],target=dict(id=n,box=[0,0,1440,949],path=[])))
        rows=[dict(id="1:8",parent="1:1",name="M",x=0,y=0,width=1600,height=1500),
              dict(id="1:9",parent="1:8",name="M01 · Sample",x=0,y=0,width=1440,height=1100)]
        ticket=dict(feature="M01",file="W",page="1:1",section="1:9",legacy=[],finished="1234abcd",
                    placed=[[r["id"],r["parent"]] for r in rows])
        canvas=dict(stage="build",ticket=ticket,version="V1",original="abc12345",owners=[["1:2","1:9"],["1:3","1:9"]],
                    rows=rows,legacy=[],flows=[])
        self.build, self.manifest=autoplay.build, manifest
        manifest.write_text(json.dumps(dict(file="W",page="1:1",version="V1",feature="M01",
                                             original="abc12345",steps=steps,canvas=canvas,placement=self.request["placement"])))
        for name in ("1-2","1-3"):
            (self.root/(name+".png")).write_bytes(b"\x89PNG\r\n\x1a\n"+name.encode()+b"IEND")
        self.request.update(autoplay.build(manifest, self.root/"replay.html"))
        observed = [dict(id="1:2",seconds=0,visible="entry"),dict(id="1:3",seconds=2,visible="saved"),
                    dict(id="menu",seconds=5.3,visible="menu")]
        self.request["playback"]=dict(version="V1",original="abc12345",digest=self.request["wiring"]["digest"],
                                      canvas=dict(canvas,stage="played"),noInput=True,finished=True,observed=observed)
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
        state=dict(file="W",code="M01",version="V1",versionId="123",commit="a"*40,
                   branch=archive.BRANCH,path=archive.feature_dir("M01")+"/V1",draft=archive.fingerprint(self.request))
        self.receipt=archive.state_path(self.root,self.request)
        archive.write_state(self.receipt,state,new=True)

    def test_canvas_required_before_html_and_handoff(self):
        for change in ("missing","new-replay","wrong-owner","wrong-parent","duplicate","scattered",
                       "wrong-page","old-original","no-placement","not-finished","wrong-order","overlap"):
            with self.subTest(change=change):
                data=json.loads(self.manifest.read_text())
                r=data["canvas"]
                rows=r["rows"]
                if change=="missing": del data["canvas"]
                if change=="new-replay": r["legacy"].append("1:90")
                if change=="wrong-owner": r["owners"][0][1]="1:12"
                if change=="wrong-parent": rows[1]["parent"]="1:1"
                if change=="duplicate": rows.append(dict(rows[1],id="1:10"))
                if change=="scattered": rows.append(dict(rows[1],id="1:10",name="M02",parent="1:1"))
                if change=="wrong-page": r["ticket"]["page"]="1:2"
                if change=="old-original": r["original"]="bbbbbbbb"
                if change=="not-finished": del r["ticket"]["finished"]
                if change=="no-placement": del data["placement"]
                if change in ("wrong-order","overlap"):
                    rows[0]["width"]=4000
                    rows[1]["x"]=1550 if change=="wrong-order" else 0
                    rows.append(dict(rows[1],id="1:10",name="M02",x=0))
                r["ticket"]["placed"]=[[row["id"],row["parent"]] for row in rows]
                path=self.root/"bad.json"
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    self.build(path,self.root/"bad.html")
                self.assertFalse((self.root/"bad.html").exists())
                bad=deepcopy(self.request)
                bad["wiring"]["canvas"]=data.get("canvas")
                bad["playback"]["canvas"]=dict(r,stage="played")
                bad["placement"]=data.get("placement")
                with self.assertRaises(ValueError):
                    self.archive.plan(bad,"author")
                with self.assertRaises(ValueError):
                    self.send(bad)
                self.assertFalse(self.posts)

    def test_second_readback_required(self):
        del self.request["playback"]["canvas"]
        with self.assertRaises(ValueError):
            self.archive.plan(self.request,"author")
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def test_confirm_needs_separate_canvas(self):
        verify=self.archive.confirm_canvas
        report=self.root/"latest.json"
        for value in [None, self.request["playback"]["canvas"], self.request["wiring"]["canvas"],
                      dict(self.request["wiring"]["canvas"],stage="confirmed",original="ffff0000")]:
            report.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                verify(self.request,report)
        report.write_text(json.dumps(dict(self.request["wiring"]["canvas"],stage="confirmed")))
        verify(self.request,report)

    def test_receipt_required(self):
        self.receipt.unlink()
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def test_mismatched_history(self):
        receipt=json.loads(self.receipt.read_bytes())
        receipt["history"]="https://www.figma.com/design/W/A?version-id=222"
        self.archive.write_state(self.receipt,receipt)
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def fake_cli(self, *args):
        op = args[1]
        if op == "+search-user":
            self.assertEqual(args[args.index("--user-ids")+1], self.target)
            return dict(data=dict(has_more=False, users=[dict(localized_name="Reviewer", open_id=self.directory_id,
                                                            is_activated=self.active, is_cross_tenant=False)]))
        if op == "+record-list":
            return dict(data=dict(has_more=False, record_id_list=["recR"], fields=["功能编号","功能","记录类型"],
                                  data=[["M01", "Sample", ["Feature"]]]))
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
        self.data = dict(featureTable=self.request["featureTable"], figma=dict(workspaceFileKey="W", workspacePageId="1:1"),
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
        self.request.update(recording="https://example.feishu.cn/file/videoA")
        draft = self.send(self.request)
        self.assertNotIn(self.request["autoplay"],draft["comment"])
        self.assertIn(self.request["recording"],draft["comment"])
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
                ("autoplay", "https://www.figma.com/proto/Other/A?node-id=1-2"),
                ("autoplay", "https://www.figma.com/design/W/A?node-id=1-2")]:
            with self.subTest(key=key, link=link), self.assertRaises(ValueError):
                self.send(dict(self.request, **{key: link}))
        self.assertFalse(self.posts)

    def test_local_without_feishu(self):
        data = {k:self.request[k] for k in ("version", "code", "frame", "autoplay", "wiring",
                                           "playback", "placement", "qaPassed", "workspaceFileKey")}
        check = self.send.__globals__["check_delivery"]
        self.assertEqual(check(data)["steps"], 2)
        with self.assertRaises(ValueError):
            check(dict(data, playback={}))
        self.assertFalse(self.posts)

    def test_no_fallback(self):
        for key in ("autoplay", "wiring", "playback", "placement", "qaPassed"):
            bad = dict(self.request, recording="https://example.feishu.cn/file/videoA")
            del bad[key]
            for token in (None, self.preview):
                with self.subTest(field=key), self.assertRaises(ValueError):
                    self.send(bad, token, self.root)
        with self.assertRaises(ValueError):
            self.send(dict(self.request, prototype=self.request["autoplay"]))
        self.assertFalse(self.posts)

    def test_modified_html(self):
        Path(self.request["autoplay"]).write_text("<html>different</html>")
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def test_wrong_flow(self):
        for link in ("node-id=2-2&starting-point-node-id=2-9", "node-id=2-1&starting-point-node-id=2-1",
                     "node-id=1-2&starting-point-node-id=1-2", "node-id=2-1",
                     "node-id=2-1&starting-point-node-id=2-2",
                     "node-id=2-1&starting-point-node-id=2-1&node-id=2-2"):
            bad = deepcopy(self.request)
            bad["autoplay"] = bad["playback"]["url"] = "https://www.figma.com/proto/W/A?page-id=1-1&" + link
            with self.subTest(link=link), self.assertRaises(ValueError):
                self.send(bad)
        self.assertFalse(self.posts)

    def test_broken_playback(self):
        for mutate in [
                lambda w,r: r.update(noInput=False), lambda w,r: r.update(finished=False),
                lambda w,r: r.update(version="V0"), lambda w,r: r.update(original="bbbbbbbb"),
                lambda w,r: r["observed"].pop(1), lambda w,r: r["observed"].reverse(),
                lambda w,r: r["observed"][-1].update(seconds=2.1),
                lambda w,r: r["observed"][1].update(visible=" "),
                lambda w,r: w.update(demo="aaaaaaaa"), lambda w,r: w.update(flow="X03 · 自动播放 · V1"),
                lambda w,r: w.update(page="bad"), lambda w,r: w["steps"][1].update(id="1:2"),
                lambda w,r: w["steps"][1].update(phase="drag"), lambda w,r: w["steps"][0].update(transition="INSTANT"),
                lambda w,r: w["steps"][1].update(ms=0), lambda w,r: w["steps"][0].update(at=[2,1]),
                lambda w,r: w["steps"][-1].update(next="2:1")]:
            bad = deepcopy(self.request)
            mutate(bad["wiring"], bad["playback"])
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.send(bad)
        self.assertFalse(self.posts)

    def test_changed_evidence_requires_new_confirmation(self):
        self.request["playback"]["observed"][1]["seconds"] = 3.5
        with self.assertRaises(ValueError):
            self.submit()
        self.assertFalse(self.posts)

    def test_private_autoplay_in_comment(self):
        self.submit()
        text = self.cards[0]["reply_list"]["replies"][0]["content"]["elements"][1]["text_run"]
        text["text"] += self.request["autoplay"]
        with self.assertRaises(ValueError):
            self.submit()
        self.assertEqual(len(self.posts), 1)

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
