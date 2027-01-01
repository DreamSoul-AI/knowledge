import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).parents[1] / "scripts/check_codex_config.py"
spec = importlib.util.spec_from_file_location("codex_config_check", SCRIPT)
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)
PROFILE = {"sandbox_mode": "workspace-write", "approval_policy": "on-request",
           "approvals_reviewer": "auto_review"}


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / ".codex/config.toml"
        self.path.parent.mkdir()

    def write_profile(self, extra=""):
        self.path.write_bytes(("\n".join(f'{k} = "{v}"' for k, v in PROFILE.items()) + "\n" + extra).encode())

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=True)

    def test_matching_profile_does_not_export_other_fields_or_write(self):
        self.write_profile('private_value = "DO_NOT_EXPORT"\n')
        before = self.path.read_bytes()
        result = config.inspect_config(self.root, expected=PROFILE)
        self.assertEqual(result["issues"], [])
        self.assertTrue(result["complete"])
        self.assertNotIn("DO_NOT_EXPORT", json.dumps(result))
        self.assertEqual(before, self.path.read_bytes())

    def test_difference_is_reported_without_overwrite(self):
        self.write_profile()
        result = config.inspect_config(self.root, expected={"sandbox_mode": "read-only"})
        self.assertIn("profile_difference:sandbox_mode", result["issues"])
        self.assertEqual(result["observed"]["sandbox_mode"], "workspace-write")

    def test_nested_keys_do_not_replace_top_level(self):
        self.path.write_bytes(b'[other]\nsandbox_mode = "workspace-write"\n')
        result = config.inspect_config(self.root, expected=PROFILE)
        self.assertEqual(len(result["issues"]), 3)

    def test_missing_file_is_explicit(self):
        result = config.inspect_config(self.root, expected=PROFILE)
        self.assertEqual(result["issues"], ["project_config_missing"])

    def test_invalid_toml_is_incomplete(self):
        self.path.write_bytes(b'a = 1\na = 2\n')
        result = config.inspect_config(self.root)
        self.assertFalse(result["complete"])

    def test_private_config_git_boundary(self):
        self.write_profile()
        self.git("init", "-q")
        result = config.inspect_config(self.root, expected=PROFILE, require_local=True)
        self.assertIn("personal_config_not_ignored", result["issues"])
        (self.root / ".git/info/exclude").write_bytes(b"/.codex/config.toml\n")
        result = config.inspect_config(self.root, expected=PROFILE, require_local=True)
        self.assertEqual(result["issues"], [])

    def test_ignored_but_tracked_is_still_reported(self):
        self.write_profile()
        self.git("init", "-q")
        self.git("add", ".codex/config.toml")
        (self.root / ".git/info/exclude").write_bytes(b"/.codex/config.toml\n")
        result = config.inspect_config(self.root, expected=PROFILE, require_local=True)
        self.assertIn("personal_config_is_tracked", result["issues"])

    def test_cli_only_uses_selected_expected_fields(self):
        self.write_profile()
        command = [sys.executable, "-B", "-X", "utf8", str(SCRIPT), "--root", str(self.root)]
        run = subprocess.run(command + ["--expected", "approval_policy=on-request"], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        run = subprocess.run(command + ["--expected", "unrelated=x"], capture_output=True)
        self.assertEqual(run.returncode, 2)


if __name__ == "__main__":
    unittest.main()
