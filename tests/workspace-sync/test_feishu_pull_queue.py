import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("feishu_pull_queue", ROOT / "skills/workspace-sync/scripts/feishu_pull_queue.py")
API = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(API)


def child(kind, token, name, parent, **extra):
    return dict(type=kind, token=token, name=name, parent_token=parent, **extra)


def page(*items, cursor=None):
    return {"files": list(items), "has_more": cursor is not None, "next_page_token": cursor}


class FeishuQueueTests(unittest.TestCase):
    def setUp(self):
        outside = TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        self.folder = Path(outside.name).resolve()
        self.workspace = self.folder / "workspace"
        self.workspace.mkdir()
        self.checkpoint = self.folder / "private" / "queue.json"
        self.scope = {"root": "root", "workspace": str(self.workspace), "prefix": "资料", "exclusions": []}
        self.state = API.empty_state(self.scope)

    def report(self, pairs=None, state=None):
        return API.queue(state or self.state, self.workspace, pairs or {}, 50)

    def test_resume_pages_after_process_restart_and_do_not_duplicate_shortcuts(self):
        original = child("docx", "report", "日志规范", "norms")
        shortcut = child("shortcut", "alias", "别名", "root",
                         shortcut_info={"target_type": "docx", "target_token": "report"})
        pages = {("root", None): page(child("folder", "norms", "规范", "root"), cursor="page2"),
                 ("root", "page2"): page(shortcut),
                 ("norms", None): page(original)}
        calls = []

        def fetch(token, cursor):
            calls.append((token, cursor))
            return pages[token, cursor]

        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.discover(state, fetch, 1, save_page=lambda: API.save(self.checkpoint, state))
            self.assertFalse(self.report(state=state)["discovery_complete"])
        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.discover(state, fetch, 10, next_pass=True, save_page=lambda: API.save(self.checkpoint, state))
            result = self.report(state=state)

        self.assertEqual(set(calls), set(pages))
        self.assertEqual(len(calls), len(pages))
        self.assertTrue(result["discovery_complete"])
        self.assertEqual(result["scan"], 1)
        self.assertEqual([i["key"] for i in result["ready"]], ["docx:report"])
        self.assertEqual(result["ready"][0]["local_path"], "资料/规范/日志规范.md")
        self.assertFalse(result["ready"][0]["paired"])
        self.assertEqual(list(self.workspace.iterdir()), [])

    def test_next_scheduled_pass_retries_saved_cursor_before_restarting(self):
        stages = []

        def list_drive(token, cursor):
            stages.append((token, cursor))
            if cursor is None:
                return page(cursor="page2")
            if len(stages) == 2:
                raise ValueError("transient page failure")
            return page(child("docx", "report", "日志规范", "root"))

        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.discover(state, list_drive, 10, save_page=lambda: API.save(self.checkpoint, state))
            self.assertEqual(self.report(state=state)["folders_blocked"]["root"]["cursor"], "page2")

        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.discover(state, list_drive, 10, next_pass=True, save_page=lambda: API.save(self.checkpoint, state))
            self.assertTrue(self.report(state=state)["discovery_complete"])
            self.assertEqual(self.report(state=state)["ready"][0]["key"], "docx:report")
            self.assertEqual(state["scan"], 1)
        self.assertEqual(stages, [("root", None), ("root", "page2"), ("root", "page2")])

    def test_denied_folder_does_not_stop_other_items_and_is_retried(self):
        available = child("docx", "report", "日志", "root")
        restricted = child("folder", "restricted", "受限", "root")

        def denied(token, _):
            if token == "restricted":
                raise ValueError("authorization/permission_denied")
            return page(available, restricted)

        API.discover(self.state, denied, 10)
        before = self.report()
        self.assertFalse(before["discovery_complete"])
        self.assertIn("restricted", before["folders_blocked"])
        self.assertEqual([i["key"] for i in before["ready"]], ["docx:report"])
        API.discover(self.state, lambda token, _: page(child("file", "binary", "paid.pdf", "restricted")), 4)
        after = self.report()
        self.assertTrue(after["discovery_complete"])
        self.assertEqual({i["route"] for i in after["ready"]}, {"document-sync", "drive-download"})

    def test_destination_collision_and_invalid_paths_are_retained(self):
        data = page(
            child("docx", "memo", "Memo", "root"),
            child("file", "attachment", "memo.md", "root"),
            child("docx", "untrusted", "../bad", "root"),
            child("folder", "hidden", ".git", "root"),
            child("docx", "rule", "AGENTS", "root"),
            child("docx", "elsewhere", "outside", "wrong-parent"),
            child("file", "local", "draft.md", "root"),
            child("mindnote", "unknown", "topic", "root"),
        )
        target = self.workspace / "资料/draft.md"
        target.parent.mkdir()
        target.write_text("existing draft", encoding="utf-8")
        API.discover(self.state, lambda *_: data, 10)
        outcome = self.report()
        self.assertEqual(outcome["ready_total"], 0)
        self.assertEqual(outcome["issues"]["docx:memo"]["keys"], ["docx:memo", "file:attachment"])
        self.assertIn("private", outcome["issues"]["folder:hidden"]["reason"])
        self.assertIn("configuration", outcome["issues"]["docx:rule"]["reason"])
        self.assertIn("different parent", outcome["issues"]["docx:elsewhere"]["reason"])
        self.assertIn("without a verified file pairing", outcome["issues"]["file:local"]["reason"])
        self.assertIn("faithful", outcome["issues"]["mindnote:unknown"]["reason"])
        self.assertEqual(target.read_text("utf-8"), "existing draft")

    def test_latest_path_and_validated_receipt_are_used_when_reading_again(self):
        actual = self.workspace / "existing.md"
        actual.write_bytes(b"local reviewed content")
        response = page(child("docx", "case", "Other title", "root", modified_time="same"))
        pair = {"docx:case": "existing.md"}
        API.discover(self.state, lambda *_: response, 5)
        item = self.report(pair)["ready"][0]
        self.assertEqual(item["local_path"], "existing.md")
        self.assertTrue(item["paired"])
        evidence = self.folder / "readback.json"
        evidence.write_text('{"status":"reused"}', "utf-8")
        receipt = {"key": item["key"], "scan": item["scan"], "local_path": item["local_path"],
                   "status": "reused", "evidence": str(evidence), "source_revision": 7,
                   "local_sha256": hashlib.sha256(actual.read_bytes()).hexdigest()}
        with self.assertRaisesRegex(ValueError, "differs from the transfer"):
            API.record(self.state, self.workspace, pair, {**receipt, "local_sha256": "f" * 64})
        API.record(self.state, self.workspace, pair, receipt)
        self.assertFalse(self.report(pair)["ready"])
        self.assertEqual(self.report(pair)["outcomes"]["docx:case"]["status"], "reused")
        API.discover(self.state, lambda *_: response, 5, next_pass=True)
        self.assertEqual(self.report(pair)["ready"][0]["local_path"], "existing.md")
        API.discover(self.state, lambda *_: page(), 5, next_pass=True)
        self.assertIn("retain local", self.report(pair)["issues"]["docx:case"]["reason"])
        self.assertEqual(actual.read_bytes(), b"local reviewed content")
        with self.assertRaisesRegex(ValueError, "does not match"):
            API.record(self.state, self.workspace, pair, receipt)

    def test_excluded_folders_and_scope_changes_are_explicit(self):
        self.scope["exclusions"] = ["folder:external"]
        seen = []

        def list_root(token, _):
            seen.append(token)
            return page(child("folder", "external", "External", "root"))

        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.discover(state, list_root, 5, save_page=lambda: API.save(self.checkpoint, state))
            self.assertTrue(API.queue(state, self.workspace, {}, 10)["discovery_complete"])
        self.assertEqual(seen, ["root"])
        with self.assertRaisesRegex(ValueError, "does not belong"):
            with API.checkpoint(self.checkpoint, {**self.scope, "root": "other"}, True):
                self.fail("Should not use a different root")

    def test_cursor_loop_keeps_pending_pages_without_claiming_discovery(self):
        root = child("docx", "one", "One", "root")
        API.discover(self.state, lambda *_: page(root, cursor="already"), 2)
        result = self.report()
        self.assertFalse(result["discovery_complete"])
        self.assertIn("repeated", result["folders_blocked"]["root"]["error"])
        self.assertEqual(result["ready_total"], 0)

    def test_denied_download_is_visible_and_does_not_own_a_local_file(self):
        entry = child("file", "media", "download.zip", "root")
        API.discover(self.state, lambda *_: page(entry), 2)
        item = self.report()["ready"][0]
        API.record(self.state, self.workspace, {}, {
            "key": item["key"], "scan": item["scan"], "local_path": item["local_path"],
            "status": "denied", "evidence": "Drive resource authorization failed",
        })
        self.assertEqual(self.report()["outcomes"]["file:media"]["status"], "denied")
        self.assertFalse(self.report()["ready"])
        API.discover(self.state, lambda *_: page(entry), 2, next_pass=True)
        self.assertEqual(self.report()["ready"][0]["key"], "file:media")
        self.assertFalse(self.report()["ready"][0]["paired"])

    def test_native_types_keep_their_respective_routes(self):
        rows = [child(kind, kind, kind, "root") for kind in ("file", "doc", "sheet", "bitable", "slides")]
        API.discover(self.state, lambda *_: page(*rows), 2)
        results = {i["type"]: i["local_path"] for i in self.report()["ready"]}
        self.assertEqual(results, {"file": "资料/file", "doc": "资料/doc.docx", "sheet": "资料/sheet.xlsx",
                                   "bitable": "资料/bitable.base", "slides": "资料/slides.pptx"})


    def binding(self, key="folder:daily", cloud="model/benchmark", local="model／benchmark", **extra):
        return {key: dict(cloud_name=cloud, local_name=local, **extra)}

    def test_exact_registered_folder_keeps_identity_and_input(self):
        API.register_names(self.state, self.binding(parent="root"))
        response = page(child("folder", "daily", "model/benchmark", "root"))
        API.discover(self.state, lambda token, _: response if token == "root" else
                     page(child("docx", "report", "Daily result", "daily")), 5)
        self.assertEqual(response["files"][0]["name"], "model/benchmark")
        self.assertEqual(self.state["folders"]["daily"]["path"], "资料/model／benchmark")
        self.assertEqual(self.report()["ready"][0]["key"], "docx:report")
        self.assertEqual(self.report()["ready"][0]["local_path"], "资料/model／benchmark/Daily result.md")

    def test_unregistered_other_identity_and_cloud_name_are_rejected(self):
        for token, name, parent in [("other", "model/benchmark", "root"),
                                     ("daily", "different/name", "root"),
                                     ("daily", "model/benchmark", "different-parent")]:
            with self.subTest(token=token, name=name, parent=parent):
                state = API.empty_state(self.scope)
                API.register_names(state, self.binding(parent="root"))
                API.start_pass(state)
                API.add_page(state, "root", page(child("folder", token, name, parent)))
                self.assertIn("folder:" + token, state["issues"])
                self.assertNotIn(token, state["folders"])

    def test_other_unsafe_names_stay_blocked(self):
        names = ["a/b", "a\\b", "bad:name", "..", "CON", "name.", "name ", "a\x01b"]
        API.register_names(self.state, self.binding())
        API.discover(self.state, lambda *_: page(*[
            child("folder", f"bad{i}", name, "root") for i, name in enumerate(names)]), 2)
        self.assertEqual(len(self.state["issues"]), len(names))
        self.assertFalse(self.report()["discovery_complete"])
        self.assertFalse(self.report()["ready"])

    def test_unsafe_mapping_targets_and_invalid_keys_do_not_modify_registry(self):
        API.register_names(self.state, self.binding())
        original = json.loads(json.dumps(self.state))
        for target in ["../escape", "a/b", "..", "CON", ".git", ".workspace", "USER.md", "name."]:
            with self.subTest(target=target), self.assertRaises(ValueError):
                API.register_names(self.state, self.binding(key="folder:other", local=target))
            self.assertEqual(self.state, original)
        for key in ["*", "folder:*", "folder:a:b"]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                API.register_names(self.state, self.binding(key=key))
        self.assertEqual(self.state, original)

    def test_registered_binding_cannot_be_silently_replaced(self):
        API.register_names(self.state, self.binding())
        with self.assertRaisesRegex(ValueError, "differs"):
            API.register_names(self.state, self.binding(local="different"))
        self.assertEqual(self.state["windows_names"]["folder:daily"]["local_name"], "model／benchmark")

    def test_saved_windows_names_and_pair_paths_are_preserved(self):
        self.state["windows_names"] = self.binding(key="docx:report", cloud="Cloud/report", local="Cloud／report", parent="root")
        API.register_names(self.state, {})
        API.discover(self.state, lambda *_: page(child("docx", "report", "Cloud/report", "root")), 2)
        result = self.report({"docx:report": "existing/kept.md"})
        self.assertEqual(result["ready"][0]["local_path"], "existing/kept.md")
        self.assertEqual(self.state["windows_names"]["docx:report"]["cloud_name"], "Cloud/report")

    def test_registered_mapping_survives_saved_cursor_restart(self):
        calls = []
        def fetch(token, cursor):
            calls.append((token, cursor))
            if (token, cursor) == ("root", None):
                return page(cursor="page2")
            if (token, cursor) == ("root", "page2"):
                return page(child("folder", "daily", "model/benchmark", "root"))
            return page(child("docx", "report", "Result", "daily"))
        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.register_names(state, self.binding())
            API.discover(state, fetch, 1, save_page=lambda: API.save(self.checkpoint, state))
        with API.checkpoint(self.checkpoint, self.scope, True) as state:
            API.register_names(state, {})
            API.discover(state, fetch, 10, next_pass=True)
            self.assertEqual(self.report(state=state)["ready"][0]["local_path"], "资料/model／benchmark/Result.md")
            self.assertEqual(state["scan"], 1)
        self.assertEqual(calls, [("root", None), ("root", "page2"), ("daily", None)])

    def test_file_name_collision_is_not_resolved_by_mapping(self):
        API.register_names(self.state, self.binding(key="docx:first", cloud="a/b", local="a／b"))
        API.discover(self.state, lambda *_: page(child("docx", "first", "a/b", "root"),
                                              child("docx", "second", "a／b", "root")), 2)
        self.assertFalse(self.report()["ready"])
        self.assertIn("docx:first", self.report()["issues"])
        self.assertIn("docx:second", self.report()["issues"])

    def test_folder_collision_blocks_both_descendant_routes(self):
        API.register_names(self.state, self.binding())
        API.start_pass(self.state)
        API.add_page(self.state, "root", page(child("folder", "daily", "model/benchmark", "root")))
        API.add_page(self.state, "daily", page(child("docx", "inside", "Already seen", "daily")))
        API.add_page(self.state, "root", page(child("folder", "other", "model／benchmark", "root")))
        self.assertFalse(self.report()["ready"])
        self.assertIn("folder:daily", self.state["issues"])
        self.assertIn("folder:other", self.state["issues"])
        self.assertIn("docx:inside", self.report()["issues"])

    def test_only_matching_prior_unsafe_issue_is_cleared(self):
        API.start_pass(self.state)
        response = page(child("folder", "daily", "model/benchmark", "root"))
        API.add_page(self.state, "root", response)
        API.register_names(self.state, self.binding())
        API.add_page(self.state, "root", response)
        self.assertNotIn("folder:daily", self.state["issues"])
        self.state["issues"]["folder:daily"] = {"parent": "root", "reason": "unrelated conflict"}
        API.add_page(self.state, "root", response)
        self.assertEqual(self.state["issues"]["folder:daily"]["reason"], "unrelated conflict")

    def test_cli_name_map_preview_does_not_write_checkpoint(self):
        import subprocess
        import sys
        API.register_names(self.state, self.binding())
        API.discover(self.state, lambda token, _: page(child("folder", "daily", "model/benchmark", "root"))
                     if token == "root" else page(child("docx", "report", "Result", "daily")), 5)
        self.checkpoint.parent.mkdir(parents=True)
        API.save(self.checkpoint, self.state)
        names = self.folder / "names.json"
        names.write_text(json.dumps(self.binding(), ensure_ascii=False), encoding="utf-8")
        before = self.checkpoint.read_bytes()
        script = ROOT / "skills/workspace-sync/scripts/feishu_pull_queue.py"
        run = subprocess.run([sys.executable, "-B", str(script), "--state", str(self.checkpoint),
                              "--workspace", str(self.workspace), "--root-token", "root", "--local-prefix", "资料",
                              "--name-map", str(names), "queue"], capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["ready"][0]["local_path"], "资料/model／benchmark/Result.md")
        self.assertEqual(self.checkpoint.read_bytes(), before)
        self.assertEqual(list(self.workspace.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
