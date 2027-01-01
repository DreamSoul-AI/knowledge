import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).parents[1] / "scripts/check_agents_budget.py"
spec = importlib.util.spec_from_file_location("agents_budget", SCRIPT)
budget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(budget)


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / ".git").mkdir()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def test_siblings_have_separate_budgets(self):
        self.write("AGENTS.md", "a" * 10)
        self.write("left/AGENTS.md", "b" * 20)
        self.write("right/AGENTS.md", "c" * 30)
        result = budget.inspect_project(self.root, budget_bytes=40)
        self.assertEqual(result["inventory_bytes"], 60)
        self.assertEqual(result["max_chain_bytes"], 40)
        self.assertTrue(all(x["within_budget"] for x in result["contexts"]))

    def test_override_masks_base_even_if_empty(self):
        self.write("AGENTS.md", "not selected")
        override = self.write("AGENTS.override.md", "")
        result = budget.inspect_chain(self.root, self.root, budget_bytes=0)
        self.assertEqual(result["contexts"][0]["selected_files"], [str(override)])
        self.assertEqual(result["max_chain_bytes"], 0)
        self.assertEqual(len(result["rule_files"]), 2)

    def test_utf8_uses_bytes_and_exact_boundary(self):
        self.write("AGENTS.md", "规则")
        result = budget.inspect_project(self.root, budget_bytes=6)
        self.assertEqual(result["max_chain_bytes"], 6)
        self.assertTrue(result["contexts"][0]["within_budget"])
        self.assertFalse(budget.inspect_project(self.root, budget_bytes=5)["contexts"][0]["within_budget"])

    def test_rust_trim_control_characters_are_not_discarded(self):
        self.write("child/AGENTS.md", "act")
        for character in ("\u001c", "\u001d", "\u001e", "\u001f"):
            self.write("AGENTS.md", character * 16)
            result = budget.inspect_project(self.root, budget_bytes=3)
            self.assertEqual(result["max_chain_bytes"], 19)
            self.assertFalse(result["contexts"][-1]["within_budget"])

    def test_nested_git_resets_project_chain(self):
        self.write("AGENTS.md", "a" * 10)
        self.write("child/.git", "gitdir: other")
        self.write("child/AGENTS.md", "b" * 20)
        result = budget.inspect_project(self.root, budget_bytes=20)
        self.assertEqual(result["max_chain_bytes"], 20)
        self.assertEqual(result["contexts"][-1]["project_root"], str(self.root / "child"))

    def test_no_marker_only_selects_cwd(self):
        (self.root / ".git").rmdir()
        self.write("AGENTS.md", "a" * 10)
        self.write("child/AGENTS.md", "b" * 20)
        self.assertEqual(budget.inspect_project(self.root)["max_chain_bytes"], 20)

    def test_custom_markers_and_disabled_traversal(self):
        (self.root / ".git").rmdir()
        self.write("ROOT", "")
        self.write("AGENTS.md", "a" * 10)
        self.write("child/AGENTS.md", "b" * 20)
        self.assertEqual(budget.inspect_project(self.root, root_markers=("ROOT",))["max_chain_bytes"], 30)
        self.assertEqual(budget.inspect_project(self.root, root_markers=())["max_chain_bytes"], 20)

    def test_fallback_and_invalid_path(self):
        self.write("RULES.md", "fallback")
        self.assertEqual(budget.inspect_project(self.root, fallback_filenames=("RULES.md",))["max_chain_bytes"], 8)
        with self.assertRaises(ValueError):
            budget.inspect_project(self.root, fallback_filenames=("../outside",))

    def test_default_exclusion_is_explicit(self):
        self.write("AGENTS.md", "root")
        self.write("node_modules/package/AGENTS.md", "x" * 100)
        result = budget.inspect_project(self.root)
        self.assertEqual(result["max_chain_bytes"], 4)
        self.assertEqual(len(result["excluded"]), 2)  # .git and node_modules
        self.assertEqual(budget.inspect_project(self.root, exclude_names=(".git",))["max_chain_bytes"], 104)

    def test_unknown_read_never_claims_budget_pass(self):
        target = self.write("AGENTS.md", "rules")
        read = Path.read_bytes
        def read_or_fail(path):
            if path == target:
                raise PermissionError("controlled unreadable rule")
            return read(path)
        with mock.patch.object(Path, "read_bytes", read_or_fail):
            result = budget.inspect_project(self.root, budget_bytes=100)
        self.assertFalse(result["complete"])
        self.assertIsNone(result["max_chain_bytes"])
        self.assertIsNone(result["contexts"][0]["within_budget"])

    def test_invalid_utf8_is_incomplete(self):
        self.write("AGENTS.md", "").write_bytes(b"\xff")
        result = budget.inspect_project(self.root, budget_bytes=100)
        self.assertFalse(result["complete"])

    def test_chain_does_not_scan_siblings_or_modify_config(self):
        self.write("AGENTS.md", "root")
        self.write("child/AGENTS.md", "child")
        self.write("other/AGENTS.md", "unrelated")
        config = self.write(".codex/config.toml", "project_doc_max_bytes = 3\n")
        before = config.read_bytes()
        result = budget.inspect_chain(self.root, self.root / "child", budget_bytes=3)
        self.assertEqual(result["max_chain_bytes"], 9)
        self.assertEqual(len(result["rule_files"]), 2)
        self.assertEqual(before, config.read_bytes())
        self.assertFalse(result["configuration_written"])

    def test_bad_cwd_or_budget_rejected(self):
        with self.assertRaises(ValueError):
            budget.inspect_chain(self.root, self.root.parent)
        for value in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                budget.inspect_project(self.root, budget_bytes=value)

    def test_cli_batch_exit_and_structured_output(self):
        self.write("AGENTS.md", "rules")
        command = [sys.executable, "-B", "-X", "utf8", str(SCRIPT), "--root", str(self.root)]
        result = subprocess.run(command + ["--root", str(self.root), "--budget-bytes", "5"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["projects"]), 2)
        summary = subprocess.run(command + ["--summary"], capture_output=True, text=True, encoding="utf-8")
        item = json.loads(summary.stdout)["projects"][0]
        self.assertEqual(item["rule_file_count"], 1)
        self.assertNotIn("rule_files", item)
        result = subprocess.run(command + ["--budget-bytes", "4"], capture_output=True)
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
