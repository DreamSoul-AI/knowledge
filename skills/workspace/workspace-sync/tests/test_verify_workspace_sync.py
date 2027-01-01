"""Isolated semantic tests; never reads production data."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import verify_workspace_sync as verifier


def sha(data):
    return hashlib.sha256(data).hexdigest()


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.state = self.write("state.json", {"scan": 2, "objects": {"docx:abc": {"seen_scan": 2}}})
        self.xml = self.write("xml.json", {"ok": True, "identity": "user", "data": {"document": {"document_id": "abc", "revision_id": 1, "content": '<title id="abc">Sample</title>'}}})
        (self.workspace / "body.md").write_bytes(b"body\n")
        (self.workspace / "resource.bin").write_bytes(b"asset")
        self.row = {"key": "docx:abc", "source_revision": 1, "local_path": "body.md", "local_sha256": sha(b"body\n"), "status": "reused", "resources": [{"path": "resource.bin", "sha256": sha(b"asset")}]}
        self.receipts = self.write("receipts.json", [self.row])
        self.request = {"workspace": str(self.workspace), "source_state": str(self.state), "observations": [{"key": "docx:abc", "path": str(self.xml)}], "receipt_files": [str(self.receipts)]}

    def write(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_check(self):
        self.write("receipts.json", [self.row])
        return verifier.verify(self.request)

    def test_clean_and_resource_dictionary(self):
        result = self.run_check()
        self.assertTrue(result["passed"])
        size = sum(path.stat().st_size for path in self.workspace.iterdir())
        self.assertEqual(result["counts"]["hash_bytes"], result["counts"]["json_parse_bytes"] + size)
        self.row["resources"] = {"resource.bin": sha(b"asset")}
        self.assertTrue(self.run_check()["passed"])
        self.row["resources"] = {"resource.bin": {"sha256": sha(b"asset")}}
        self.assertTrue(self.run_check()["passed"])

    def test_missing_observation(self):
        self.request["observations"] = []
        self.assertFalse(self.run_check()["passed"])

    def test_wrong_identity_token_and_missing_full_content(self):
        original = json.loads(self.xml.read_bytes())
        for change in ["identity", "token", "content"]:
            data = copy.deepcopy(original)
            if change == "identity":
                data["identity"] = "bot"
            elif change == "token":
                data["data"]["document"]["document_id"] = "other"
            else:
                del data["data"]["document"]["content"]
            self.write("xml.json", data)
            self.assertFalse(self.run_check()["passed"])

    def test_resource_missing_hash_mismatch_unknown_shape(self):
        (self.workspace / "resource.bin").unlink()
        self.assertFalse(self.run_check()["passed"])
        (self.workspace / "resource.bin").write_bytes(b"wrong")
        self.assertFalse(self.run_check()["passed"])
        self.row["resources"] = ["unrecognized"]
        self.assertFalse(self.run_check()["passed"])

    def test_author_preserved_does_not_claim_source_equal(self):
        self.row["status"] = "authoring-preserved"
        self.request["exceptions"] = [{"key": "docx:abc", "kind": "author", "reason": "author manuscript preserved", "proof": str(self.xml)}]
        result = self.run_check()
        self.assertTrue(result["passed"])
        self.assertEqual(result["preserved"][0]["source_equivalence"], "not_assessed")
        (self.workspace / "body.md").write_bytes(b"later")
        self.assertFalse(self.run_check()["passed"])
        self.request["exceptions"][0]["kind"] = "active"
        self.assertTrue(self.run_check()["passed"])

    def test_hash_cache_detects_change(self):
        cache = verifier.FileHashes()
        path = self.workspace / "body.md"
        cache.sha256(path)
        path.write_bytes(b"edited")
        with self.assertRaises(ValueError):
            cache.sha256(path)
        with self.assertRaises(ValueError):
            cache.finish()

    def test_dependency_advance_requires_current_document_and_proof(self):
        self.row["resources"] = [{"path": "body.md", "sha256": sha(b"old")}]
        self.assertFalse(self.run_check()["passed"])
        self.row["evidence"] = str(self.xml)
        result = self.run_check()
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["controlled_dependency_advances"]), 1)

    def test_retired_directory_and_outside_payload_rejected(self):
        (self.workspace / ".workspace").mkdir()
        self.assertFalse(self.run_check()["passed"])
        (self.workspace / ".workspace").rmdir()
        self.row["local_path"] = "../outside.md"
        with self.assertRaises(ValueError):
            self.run_check()

    def test_xml_extra_requires_explicit_allowance(self):
        self.write("state.json", {"scan": 2, "objects": {}})
        self.assertFalse(self.run_check()["passed"])
        self.request["extra_allowed"] = [{"key": "docx:abc", "reason": "existing paired object outside tree"}]
        self.assertTrue(self.run_check()["passed"])

    def test_revision_mismatch(self):
        self.row["source_revision"] = 2
        self.assertFalse(self.run_check()["passed"])

    def test_external_resource_exact_path_allowlist(self):
        outside = self.root / "registered-resource.md"
        outside.write_bytes(b"registered")
        self.row["resources"] = [{"path": str(outside), "sha256": sha(b"registered")}]
        self.assertFalse(self.run_check()["passed"])
        self.request["external_resource_paths"] = [dict(path=str(outside), reason="existing registered tool record", proof=str(self.xml))]
        self.assertTrue(self.run_check()["passed"])
        other = self.root / "other.md"
        other.write_bytes(b"registered")
        self.row["resources"][0]["path"] = str(other)
        self.assertFalse(self.run_check()["passed"])

    def test_prepare_keeps_fixed_inputs_and_detects_drift(self):
        frozen = verifier.prepare(self.request)
        self.assertTrue(verifier.verify(frozen)["passed"])
        incomplete = copy.deepcopy(frozen)
        del incomplete["input_pins"][str(self.xml)]
        self.assertFalse(verifier.verify(incomplete)["passed"])
        self.state.write_bytes(self.state.read_bytes() + b" ")
        self.assertEqual(verifier.verify(frozen)["errors"][0]["kind"], "fixed_input_changed")
        with self.assertRaises(ValueError):
            verifier.prepare(frozen)

    def test_duplicate_id_is_not_silently_overwritten(self):
        self.request["observations"] *= 2
        self.assertEqual(self.run_check()["errors"][0]["kind"], "duplicate_observation_id")

    def test_git_exact_payload_eol_and_old_path_absence(self):
        checkout = self.root / "checkout"
        checkout.mkdir()
        def git(*args):
            return subprocess.check_output(["git", "-C", str(checkout), *args], stderr=subprocess.DEVNULL).decode().strip()
        git("init")
        git("config", "user.name", "Fixture")
        git("config", "user.email", "fixture@example.invalid")
        git("config", "core.autocrlf", "false")
        (checkout / "old.md").write_bytes(b"old")
        git("add", "old.md")
        git("commit", "-m", "base")
        base = git("rev-parse", "HEAD")
        (checkout / "old.md").unlink()
        (checkout / "body.md").write_bytes(b"body\r\n\r\n")
        git("add", "old.md", "body.md")
        git("commit", "-m", "new path")
        head = git("rev-parse", "HEAD")
        self.request["git"] = dict(checkout=str(checkout), head=head, base=base, payload_paths=["old.md", "body.md"], absent_paths=["old.md"], allow_eol=True, allow_trailing_newlines=True, rows=[dict(path="body.md", source_sha256=sha(b"body\n"), target_sha256=sha(b"body\r\n\r\n"), blob_oid=git("rev-parse", head + ":body.md"))])
        self.assertTrue(self.run_check()["passed"])
        self.request["git"]["remote_check"] = True
        self.assertFalse(self.run_check()["passed"])
        del self.request["git"]["remote_check"]
        self.request["git"]["commits"] = [base, head]
        proof = self.write("move.json", dict(self.row, previous_local_path="old.md", moved=True))
        move = dict(key=self.row["key"], old_path="old.md", path="body.md",
                    source_proof=str(proof), sha256=self.row["local_sha256"])
        receipt = self.write("moves.json", dict(base=base, head=head, renames=[move]))
        self.request["rename_receipt"] = str(receipt)
        self.assertEqual(len(self.run_check()["renames"]), 1)
        (self.workspace / "body.md").unlink()
        missing = self.run_check()
        self.assertFalse(missing["passed"])
        self.assertEqual(missing["counts"]["git_targets"], 1)
        self.assertEqual(missing["counts"]["git_payloads"], 0)
        self.assertEqual(missing["counts"]["renames"], 1)
        (self.workspace / "body.md").write_bytes(b"body\n")
        self.write("move.json", dict(self.row, key="docx:other", previous_local_path="old.md", moved=True))
        self.assertFalse(self.run_check()["passed"])
        del self.request["rename_receipt"]
        self.request["git"]["payload_paths"].append("extra.md")
        self.assertFalse(self.run_check()["passed"])
        self.request["git"]["payload_paths"].pop()
        self.request["git"]["rows"][0]["blob_oid"] = base
        self.assertFalse(self.run_check()["passed"])
        self.request["git"]["rows"][0]["blob_oid"] = git("rev-parse", head + ":body.md")
        self.request["git"]["allow_trailing_newlines"] = False
        self.assertFalse(self.run_check()["passed"])
        self.request["git"]["allow_trailing_newlines"] = True
        self.request["git"]["absent_paths"] = ["body.md"]
        self.assertFalse(self.run_check()["passed"])


if __name__ == "__main__":
    unittest.main()
