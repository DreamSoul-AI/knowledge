"""Real temporary TOML writes; never use the machine's actual Codex configuration."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "skills/workspace/workspace-maintenance/scripts/manage_agents_budget.py"
SPEC = importlib.util.spec_from_file_location("managed_agents_budget", SCRIPT)
manager = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manager)


class ManageBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("AGENTS_BUDGET_TEST_TMP"))
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "project"
        self.root.mkdir()
        (self.root / ".git").mkdir()
        (self.root / "AGENTS.md").write_bytes(b"a" * 600)
        self.config = self.root / ".codex/config.toml"
        self.receipt = self.base / "receipts/first.json"

    def write(self, data):
        self.config.parent.mkdir(exist_ok=True)
        self.config.write_bytes(data)

    def plan(self, **changes):
        args = dict(config_path=self.config, policy="fill-missing", effective_budget_bytes=128,
                    effective_budget_source="test caller verified default", headroom_bytes=0,
                    quantum_bytes=1, max_budget_bytes=10000)
        args.update(changes)
        return manager.plan_budget(self.root, **args)

    def apply(self, plan=None, **changes):
        return manager.apply_budget(plan or self.plan(), receipt_path=changes.get("receipt", self.receipt),
                                    authorization="test-only previously confirmed project maintenance")

    def read(self):
        return tomllib.loads(self.config.read_text(encoding="utf-8-sig"))

    def test_max_chain_not_sibling_inventory(self):
        for name, size in (("a", 100), ("b", 200)):
            child = self.root / name
            child.mkdir()
            (child / "AGENTS.md").write_bytes(b"b" * size)
        p = self.plan()
        self.assertEqual(p["measurement"]["max_chain_bytes"], 800)
        self.apply(p)
        self.assertEqual(self.read()[manager.KEY], 800)

    def test_empty_and_missing_config_real_write_and_restore(self):
        for exists in (False, True):
            with self.subTest(exists=exists):
                if exists:
                    self.write(b"")
                receipt = self.base / ("empty.json" if exists else "missing.json")
                self.apply(receipt=receipt)
                self.assertEqual(self.read()[manager.KEY], 600)
                manager.restore_budget(receipt, authorization="test restore")
                self.assertEqual(self.config.exists(), exists)
                if exists:
                    self.assertEqual(self.config.read_bytes(), b"")

    def test_tables_comments_crlf_bom_and_permission_fields_preserved(self):
        original = b'\xef\xbb\xbf# keep\r\nsandbox_mode = "workspace-write"\r\napproval_policy="on-request"\r\napprovals_reviewer="auto_review"\r\n[tools]\r\nproject_doc_max_bytes = 3 # not top level\r\n'
        self.write(original)
        self.apply()
        after = self.config.read_bytes()
        self.assertTrue(after.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", after.replace(b"\r\n", b""))
        self.assertIn(b"project_doc_max_bytes = 600\r\n[tools]", after)
        parsed = self.read()
        del parsed[manager.KEY]
        self.assertEqual(parsed, tomllib.loads(original.decode("utf-8-sig")))

    def test_quoted_key_hex_value_only_and_comment_preserved(self):
        self.write(b'"project_doc_max_bytes" = 0x80  # retain\n[other]\nx=1\n')
        self.apply(self.plan(policy="raise-explicit"))
        self.assertEqual(self.config.read_bytes(), b'"project_doc_max_bytes" = 600  # retain\n[other]\nx=1\n')

    def test_table_text_inside_multiline_string_array_and_comments(self):
        self.write(b'example="""\n[not_a_table]\nproject_doc_max_bytes=999\nends in quote""""\nlist=[\n"[also not a table]",\n]\n# [not_a_table]\n[real]\nx=1\n')
        self.apply()
        self.assertEqual(self.read()[manager.KEY], 600)
        self.assertEqual(self.read()["real"], {"x": 1})
        self.assertIn('project_doc_max_bytes=999', self.read()["example"])

    def test_explicit_zero_and_higher_values_preserved(self):
        for value in (0, 9000):
            self.write(f'project_doc_max_bytes={value}\n'.encode())
            original = self.config.read_bytes()
            self.apply(self.plan(policy="raise-explicit"), receipt=self.base / f"keep-{value}.json")
            self.assertEqual(self.config.read_bytes(), original)

    def test_inherited_effective_budget_avoids_project_override(self):
        self.write(b'sandbox_mode="workspace-write"\n')
        original = self.config.read_bytes()
        p = self.plan(effective_budget_bytes=65536)
        self.assertEqual(p["action"], "unchanged")
        self.apply(p)
        self.assertEqual(self.config.read_bytes(), original)
        self.assertNotIn(manager.KEY, self.read())

    def test_inherited_zero_never_enables_project_loading(self):
        for initial in (None, b'sandbox_mode="workspace-write"\n'):
            if initial is not None:
                self.write(initial)
            for policy in manager.POLICIES:
                plan = self.plan(policy=policy, effective_budget_bytes=0)
                self.assertEqual(plan["action"], "preserve")
                self.assertEqual(plan["reason"], "explicit_or_inherited_zero_preserved")
                receipt = self.base / f"zero-{initial is not None}-{policy}.json"
                result = self.apply(plan, receipt=receipt)
                self.assertFalse(result["configuration_written"])
                self.assertEqual(self.config.read_bytes() if self.config.exists() else None, initial)

    def test_low_explicit_requires_selected_policy_not_just_apply_flag(self):
        self.write(b'project_doc_max_bytes=128\n')
        for policy in ("preserve", "fill-missing", "raise-managed"):
            self.assertEqual(self.plan(policy=policy)["action"], "preserve")
        self.apply(self.plan(policy="raise-explicit"))
        self.assertEqual(self.read()[manager.KEY], 600)

    def test_owned_value_can_grow_but_other_manual_change_blocks_claim(self):
        self.apply()
        (self.root / "AGENTS.md").write_bytes(b"x" * 900)
        owned = self.plan(policy="raise-managed", managed_receipt=self.receipt)
        self.assertEqual(owned["action"], "update")
        self.write(self.config.read_bytes() + b'other="manual"\n')
        self.assertEqual(self.plan(policy="raise-managed", managed_receipt=self.receipt)["action"], "preserve")

    def test_same_version_replay_preserves_receipt_and_config(self):
        self.apply()
        before, receipt = self.config.read_bytes(), self.receipt.read_bytes()
        self.apply()
        self.assertEqual(self.config.read_bytes(), before)
        self.assertEqual(self.receipt.read_bytes(), receipt)

    def test_headroom_quantum_and_explicit_policy_ceiling(self):
        p = self.plan(headroom_bytes=100, quantum_bytes=256)
        self.assertEqual(p["proposed_value"], 768)
        self.assertEqual(self.plan(max_budget_bytes=700, headroom_bytes=100, quantum_bytes=256)["action"], "blocked")
        self.assertEqual(self.plan(max_budget_bytes=None)["action"], "blocked")
        self.assertEqual(self.plan(effective_budget_bytes=None, effective_budget_source=None)["action"], "blocked")

    def test_dry_run_cli_has_zero_filesystem_writes(self):
        self.write(b'key="private-content"\n')
        before = {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob('*') if p.is_file()}
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--root", str(self.root),
                                 "--config", str(self.config), "--policy", "fill-missing",
                                 "--effective-budget-bytes", "128", "--effective-budget-source", "test",
                                 "--headroom-bytes", "0", "--quantum-bytes", "1", "--max-budget-bytes", "10000"],
                                capture_output=True, text=True, check=True)
        self.assertNotIn("private-content", result.stdout)
        self.assertEqual(before, {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob('*') if p.is_file()})

    def test_changed_config_cas_refuses_and_preserves_user_edit(self):
        self.write(b'key="old"\n')
        p = self.plan()
        self.write(b'key="manual"\n')
        with self.assertRaisesRegex(ValueError, "CAS"):
            self.apply(p)
        self.assertEqual(self.config.read_bytes(), b'key="manual"\n')
        self.assertFalse(self.receipt.exists())

    def test_changed_rule_chain_requires_replan(self):
        p = self.plan()
        (self.root / "AGENTS.md").write_bytes(b"new" * 900)
        with self.assertRaisesRegex(ValueError, "replan"):
            self.apply(p)
        self.assertFalse(self.config.exists())

    def test_commit_time_cas_preserves_an_edit_after_planning(self):
        self.write(b'key="old"\n')
        real = manager._copy_permissions
        def edit_before_commit(source, destination):
            real(source, destination)
            if destination.name.startswith('.agents-budget-'):
                self.write(b'key="manual during commit"\n')
        with mock.patch.object(manager, '_copy_permissions', side_effect=edit_before_commit):
            with self.assertRaisesRegex(ValueError, 'CAS'):
                self.apply()
        self.assertEqual(self.config.read_bytes(), b'key="manual during commit"\n')
        self.assertEqual(json.loads(self.receipt.read_text())["status"], 'recovery_required')

    def test_file_permissions_and_backup_are_preserved(self):
        self.write(b'key="same"\n')
        def permissions(path):
            if os.name != 'nt':
                return stat.S_IMODE(path.stat().st_mode)
            api = manager.ctypes.WinDLL('advapi32', use_last_error=True)
            needed = manager.ctypes.c_ulong()
            api.GetFileSecurityW(str(path), 7, None, 0, manager.ctypes.byref(needed))
            buffer = manager.ctypes.create_string_buffer(needed.value)
            self.assertTrue(api.GetFileSecurityW(str(path), 7, buffer, needed.value, manager.ctypes.byref(needed)))
            return bytes(buffer)
        if os.name != 'nt':
            os.chmod(self.config, 0o640)
        before = permissions(self.config)
        self.apply()
        self.assertEqual(permissions(self.config), before)
        entry = json.loads(self.receipt.read_text())
        self.assertEqual(permissions(Path(entry['backup_path'])), before)

    def test_duplicate_toml_key_and_invalid_type_fail_closed(self):
        for text in ('project_doc_max_bytes=1\nproject_doc_max_bytes=2', 'project_doc_max_bytes=true', 'project_doc_max_bytes=-1'):
            self.write(text.encode())
            with self.assertRaises(ValueError):
                self.plan()

    def test_receipt_commit_failure_rolls_back_and_retains_backup(self):
        self.write(b'key="original"\n')
        real = manager._receipt
        def fail_once(path, data, create=False):
            if data["status"] == "applied":
                raise OSError("controlled receipt failure")
            return real(path, data, create)
        with mock.patch.object(manager, "_receipt", side_effect=fail_once), self.assertRaises(OSError):
            self.apply()
        self.assertEqual(self.config.read_bytes(), b'key="original"\n')
        entry = json.loads(self.receipt.read_text())
        self.assertEqual(entry["status"], "rolled_back")
        self.assertEqual(Path(entry["backup_path"]).read_bytes(), self.config.read_bytes())

    def test_failure_after_concurrent_edit_does_not_overwrite_it(self):
        self.write(b'key="original"\n')
        real = manager._receipt
        def edit_then_fail(path, data, create=False):
            if data["status"] == "applied":
                self.write(self.config.read_bytes() + b'other="manual"\n')
                raise OSError("controlled after-write edit")
            return real(path, data, create)
        with mock.patch.object(manager, "_receipt", side_effect=edit_then_fail), self.assertRaises(OSError):
            self.apply()
        self.assertEqual(json.loads(self.receipt.read_text())["status"], "recovery_required")
        manager.restore_budget(self.receipt, authorization="test recover only managed key")
        self.assertEqual(self.read(), {"key": "original", "other": "manual"})

    def test_restore_retains_other_manual_fields_and_rejects_changed_budget(self):
        self.write(b'project_doc_max_bytes=128 # note\nother="before"\n')
        self.apply(self.plan(policy="raise-explicit"))
        self.write(self.config.read_bytes().replace(b'other="before"', b'other="manual"'))
        manager.restore_budget(self.receipt, authorization="test restore")
        self.assertEqual(self.read(), {manager.KEY: 128, "other": "manual"})
        second = self.base / "second.json"
        self.apply(self.plan(policy="raise-explicit"), receipt=second)
        self.write(self.config.read_bytes().replace(b"=600", b"=700"))
        with self.assertRaisesRegex(ValueError, "manually_changed"):
            manager.restore_budget(second, authorization="test restore")

    def test_readonly_file_is_not_made_writable(self):
        self.write(b'key="same"\n')
        os.chmod(self.config, stat.S_IREAD)
        try:
            with self.assertRaises(PermissionError):
                self.apply()
            self.assertFalse(self.config.stat().st_mode & stat.S_IWUSR)
        finally:
            os.chmod(self.config, stat.S_IREAD | stat.S_IWRITE)

    def test_scope_authorization_and_receipt_guards(self):
        with self.assertRaises(ValueError):
            manager.plan_budget(self.root, config_path=self.base / 'global.toml')
        with self.assertRaises(ValueError):
            manager.plan_budget(Path.home(), config_path=Path.home() / '.codex/config.toml')
        with self.assertRaises(ValueError):
            manager.apply_budget(self.plan(), receipt_path=self.receipt, authorization="")
        self.write(b'key="same"\n')
        with self.assertRaises(ValueError):
            manager.apply_budget(self.plan(), receipt_path=self.config, authorization="test")
        with self.assertRaises(ValueError):
            manager.apply_budget(self.plan(fallback_filenames=('RULES.md',)),
                                 receipt_path=self.base / 'RULES.md', authorization='test')

    def test_rust_nonwhitespace_controls_are_measured(self):
        (self.root / 'AGENTS.md').write_bytes(b'\x1c')
        p = self.plan(effective_budget_bytes=0)
        self.assertEqual(p['measurement']['max_chain_bytes'], 1)

    def test_retired_workspace_receipt_does_not_create_or_modify_config(self):
        receipt = self.root / '.workspace/receipts/new.json'
        for initial in (None, b'key="untouched"\n'):
            if initial is not None:
                self.write(initial)
            for budget in (128, 65536):
                with self.assertRaisesRegex(ValueError, 'retired_project_workspace'):
                    self.apply(self.plan(effective_budget_bytes=budget), receipt=receipt)
                self.assertFalse((self.root / '.workspace').exists())
                self.assertEqual(self.config.read_bytes() if self.config.exists() else None, initial)
        with self.assertRaises(FileNotFoundError):
            manager.restore_budget(receipt, authorization='read absent historical receipt')
        self.assertFalse((self.root / '.workspace').exists())
        self.apply(receipt=self.root / '.tmp/budget/receipt.json')
        self.assertEqual(self.read()[manager.KEY], 600)
        self.assertFalse((self.root / '.workspace').exists())


if __name__ == "__main__":
    unittest.main()
