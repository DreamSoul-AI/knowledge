"""Isolated orchestration regressions; real transport coverage is recorded separately."""
import argparse
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / 'skills/knowledge-install/scripts/install.py'
SPEC = importlib.util.spec_from_file_location('first_install', SCRIPT)
entry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(entry)
COMMIT = 'a' * 40
REAL_RUN = subprocess.run


class FirstInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'source'
        for name in ('knowledge-update', 'workspace-sync', 'workspace-maintenance'):
            target = self.source / 'skills' / name
            target.mkdir(parents=True)
            (target / 'SKILL.md').write_text('# synthetic ' + name, encoding='utf-8')
        target = self.source / 'skills/knowledge-update/scripts'
        target.mkdir()
        original = (REPO / 'skills/knowledge-update/scripts/update_package.py').read_bytes().replace(b'\r\n', b'\n')
        (target / 'update_package.py').write_bytes(original)
        self.installer = self.root / 'installer/install-skill-from-github.py'
        self.installer.parent.mkdir()
        self.installer.write_text('# simulated external installer', encoding='utf-8')
        (self.installer.parent / 'github_utils.py').write_text('# dependency', encoding='utf-8')

    def args(self, **kwargs):
        values = dict(work_dir=str(self.root / 'work'), skills_dir=str(self.root / 'skills'),
                      workspace=str(self.root / 'workspace'), target_type='general',
                      installer=str(self.installer), knowledge_repo='Owner/knowledge', knowledge_ref=COMMIT,
                      workspace_repo='Owner/workspace', workspace_ref=COMMIT,
                      knowledge_only=False, skills=None, all_skills=False, apply=False, record=None)
        values.update(kwargs)
        return argparse.Namespace(**values)

    def fetch(self, repository, commit, destination, private=False):
        if private:
            raise PermissionError('private source denied in this fixture')
        return self.source

    def external_install(self, command, **kwargs):
        if command[0] == 'git':
            return REAL_RUN(command, **kwargs)
        self.assertEqual(command[2], str(self.installer))
        dest = Path(command[command.index('--dest') + 1])
        for path in command[command.index('--path') + 1:command.index('--dest')]:
            shutil.copytree(self.source / path, dest / Path(path).name)
        return subprocess.CompletedProcess(command, 0, stdout=b'installed', stderr=b'')

    def workspace_source(self):
        root = self.root / 'workspace-source'
        files = {'AGENTS.md': 'Read .workspace/repo/资料入口.md and .workspace/repo/目录映射.json\n',
                 'USER.template.md': 'optional profile\n', 'USER.example.md': 'anonymous example\n',
                 '管理/公司方向.md': 'direction\n', '资料/规范/example.md': 'source rule\n',
                 'templates/general-workspace/REPO.template.md': 'Use .workspace/repo/资料入口.md\n',
                 'templates/general-workspace/资料入口.template.md': '# Entry\n\n[Rule](../../资料/规范/example.md)\n\n## Business\n\nSource guidance.\n',
                 'templates/general-workspace/目录映射.example.json': '{"files": [{"previous_path": ".workspace/repo/资料入口.md", "path": "docs/资料入口.md"}]}\n',
                 'templates/general-workspace/.gitignore.example': '/.tmp/\n',
                 'templates/software-engineering/REPO.template.md': '# Engineering repository\n',
                 'templates/software-engineering/AGENTS.template.md': '# Engineering rules\n'}
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
        return root

    def run_workspace(self, source, **args):
        with patch.object(entry, 'fetch', side_effect=lambda repo, commit, dest, private=False: source if private else self.source), patch.object(
            entry.subprocess, 'run', side_effect=self.external_install
        ):
            return entry.install(self.args(**args))

    def seed_legacy_workspace(self, source):
        workspace, base = self.root / 'workspace', self.root / 'work/workspace-base'
        workspace.mkdir()
        stage_base = self.root / 'seed-base'
        stage_base.mkdir()
        entry.workspace_incoming(source, 'general', workspace, self.root / 'absent', stage_base)
        for old, new in entry.NAVIGATION.items():
            path = workspace / old
            path.parent.mkdir(parents=True, exist_ok=True)
            origin = source / 'templates/general-workspace' / ('资料入口.template.md' if old.endswith('.md') else '目录映射.example.json')
            path.write_bytes(origin.read_bytes())
            (workspace / new).unlink()
        for name, origin in [('AGENTS.md', source / 'AGENTS.md'), ('REPO.md', source / 'templates/general-workspace/REPO.template.md')]:
            (workspace / name).write_bytes(origin.read_bytes())
        base.parent.mkdir(parents=True)
        shutil.copytree(workspace, base)
        return workspace, base

    def test_receipt_keeps_explicit_scope_and_installation_root(self):
        for mode, arguments in (
            ('all', {'all_skills': True}),
            ('selected', {'skills': ['knowledge-update']}),
        ):
            with self.subTest(mode=mode):
                work = self.root / f'work-{mode}'
                dest = self.root / f'skills-{mode}'
                args = self.args(work_dir=str(work), skills_dir=str(dest), apply=True,
                                 knowledge_only=True, **arguments)
                with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(
                    entry.subprocess, 'run', side_effect=self.external_install
                ):
                    entry.install(args)

                receipt = json.loads((work / 'adoption.json').read_text(encoding='utf-8'))
                self.assertEqual(receipt['selection']['mode'], mode)
                self.assertEqual(Path(receipt['skills_dir']), dest)
                self.assertEqual(set(receipt['selection']['skills']), {p.name for p in dest.iterdir()})

    def test_minimal_workspace_bootstrap_preserves_other_selection_modes(self):
        cases = [({}, {'workspace-maintenance', 'workspace-sync', 'knowledge-update'}),
                 ({'knowledge_only': True}, {'workspace-sync', 'knowledge-update'}),
                 ({'skills': ['knowledge-update']}, {'knowledge-update'}),
                 ({'all_skills': True}, {'workspace-maintenance', 'workspace-sync', 'knowledge-update'})]
        for options, expected in cases:
            with self.subTest(options=options), patch.object(entry, 'fetch', side_effect=self.fetch):
                result = entry.install(self.args(**options))
                self.assertEqual(set(result['selected']), expected)
                self.assertFalse(result['scheduler_enabled'])
                self.assertFalse((self.root / 'skills').exists())

    def test_permission_failure_does_not_block_public_first_install(self):
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run', side_effect=self.external_install):
            result = entry.install(self.args(apply=True))
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['workspace']['status'], 'unavailable')
        self.assertTrue(all(x['status'] == 'installed' for x in result['knowledge']))
        self.assertFalse((self.root / 'workspace').exists())

    def test_existing_old_catalog_without_dependency_api_remains_installable(self):
        helper=self.source/'skills/knowledge-update/scripts/catalog.py'
        helper.write_text("from pathlib import Path\ndef primary_catalog(source):\n    return {p.name:p for p in (Path(source)/'skills').iterdir() if (p/'SKILL.md').is_file()}\n",encoding='utf-8')
        with patch.object(entry,'fetch',side_effect=self.fetch), patch.object(entry.subprocess,'run',side_effect=self.external_install):
            result=entry.install(self.args(knowledge_only=True,apply=True))
        self.assertEqual(result['status'],'complete')
        self.assertEqual({p.name for p in (self.root/'skills').iterdir()},{'workspace-sync','knowledge-update'})
        self.assertNotIn('workspace-maintenance', result['selected'])

    def test_installer_uses_mapped_source_path_but_flat_destination(self):
        scripts = self.source / 'skills/knowledge-update/scripts'
        shutil.copy2(REPO / 'skills/knowledge-update/scripts/catalog.py', scripts / 'catalog.py')
        manifest = self.source / 'skills/knowledge-update/references/skill-catalog.json'
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({'compatibility_entries': [], 'renames': {},
                                        'paths': {'workspace-sync': 'skills/workspace/workspace-sync'}}))
        nested = self.source / 'skills/workspace/workspace-sync'
        nested.parent.mkdir()
        shutil.move(self.source / 'skills/workspace-sync', nested)
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run', side_effect=self.external_install):
            result = entry.install(self.args(apply=True, knowledge_only=True, skills=['workspace-sync']))
        self.assertEqual(result['knowledge'][0]['status'], 'installed')
        self.assertTrue((self.root / 'skills/workspace-sync/SKILL.md').is_file())
        self.assertFalse((self.root / 'skills/workspace').exists())

    def test_knowledge_only_preview_does_not_attempt_workspace_or_write_targets(self):
        with patch.object(entry, 'fetch', side_effect=self.fetch) as fetch:
            result = entry.install(self.args(knowledge_only=True, workspace=None))
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(result['status'], 'preview-ready')
        self.assertFalse((self.root / 'skills').exists())

    def test_repeat_keeps_local_extras_and_existing_packages(self):
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run', side_effect=self.external_install):
            entry.install(self.args(apply=True, knowledge_only=True))
        note = self.root / 'skills/knowledge-update/local.md'
        note.write_text('keep custom note', encoding='utf-8')
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (self.root / 'skills').rglob('*') if p.is_file()}
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run') as installer:
            result = entry.install(self.args(apply=True, knowledge_only=True))
        installer.assert_not_called()
        self.assertEqual(result['status'], 'complete')
        self.assertEqual({p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before}, before)
        self.assertEqual(result['knowledge'][1]['status'], 'existing-preserved')

    def archive(self, name, data=b'fixture'):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, 'w') as archive:
            archive.writestr('sample-' + COMMIT + '/' + name, data)
        return raw.getvalue()

    def test_archive_escape_rejected_before_target_creation(self):
        output = self.root / 'cache/tree'
        with patch.object(entry, 'request', return_value=self.archive('../outside.md')):
            with self.assertRaisesRegex(ValueError, 'Unsafe'):
                entry.fetch('Owner/sample', COMMIT, output)
        self.assertFalse(output.exists())
        self.assertFalse((self.root / 'outside.md').exists())

    def test_changed_cached_source_rejected(self):
        output = self.root / 'cache/tree'
        with patch.object(entry, 'request', return_value=self.archive('SKILL.md')):
            entry.fetch('Owner/sample', COMMIT, output)
        (output / 'SKILL.md').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Cached source differs'):
            entry.fetch('Owner/sample', COMMIT, output)

    def test_pinned_commit_is_reused_without_resolving_again(self):
        with patch.object(entry, 'fetch', side_effect=self.fetch):
            entry.install(self.args(knowledge_only=True))
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry, 'fixed_ref', side_effect=AssertionError('must reuse pin')):
            self.assertEqual(entry.install(self.args(knowledge_only=True))['status'], 'preview-ready')

    def test_work_directory_cannot_reuse_another_targets_baseline(self):
        with patch.object(entry, 'fetch', side_effect=self.fetch):
            entry.install(self.args(knowledge_only=True))
        with self.assertRaisesRegex(ValueError, 'different targets'):
            entry.install(self.args(knowledge_only=True, skills_dir=str(self.root / 'other-skills')))
        self.assertFalse((self.root / 'other-skills').exists())

    def test_general_and_engineering_install_use_visible_navigation_without_old_root(self):
        source = self.workspace_source()
        for kind in ('general', 'engineering'):
            dest = self.root / ('workspace-' + kind)
            work = self.root / ('work-' + kind)
            result = self.run_workspace(source, workspace=str(dest), work_dir=str(work), target_type=kind, apply=True)
            self.assertEqual(result['workspace']['status'], 'updated')
            self.assertFalse((dest / '.workspace').exists())
            self.assertEqual((dest / 'docs/资料入口.md').exists(), kind == 'general')
            if kind == 'general':
                self.assertIn('../资料/规范/example.md', (dest / 'docs/资料入口.md').read_text(encoding='utf-8'))
                self.assertNotIn('.workspace/repo/', (dest / 'AGENTS.md').read_text(encoding='utf-8'))
                mapping = json.loads((dest / 'docs/目录映射.json').read_text(encoding='utf-8'))
                self.assertEqual(mapping['files'][0]['previous_path'], '.workspace/repo/资料入口.md')

    def test_legacy_navigation_customization_migrates_with_backup_and_repeats(self):
        source = self.workspace_source()
        workspace, base = self.seed_legacy_workspace(source)
        legacy = workspace / '.workspace/repo/资料入口.md'
        legacy.write_text(legacy.read_text(encoding='utf-8') + '\nPersonal business note.\n', encoding='utf-8')
        raw = legacy.read_bytes()
        original_base = (base / '.workspace/repo/资料入口.md').read_bytes()
        incoming = source / 'templates/general-workspace/资料入口.template.md'
        incoming.write_text(incoming.read_text(encoding='utf-8').replace('# Entry', '# Updated entry'), encoding='utf-8')
        before = entry.fingerprint(workspace)
        preview = self.run_workspace(source)
        self.assertEqual(preview['workspace']['status'], 'changes')
        self.assertEqual(entry.fingerprint(workspace), before)
        result = self.run_workspace(source, apply=True)
        self.assertEqual(result['workspace']['status'], 'updated')
        installed = (workspace / 'docs/资料入口.md').read_text(encoding='utf-8')
        self.assertIn('Personal business note.', installed)
        self.assertIn('# Updated entry', installed)
        self.assertNotIn('Personal business note.', (base / 'docs/资料入口.md').read_text(encoding='utf-8'))
        self.assertEqual((base / '.workspace/repo/资料入口.md').read_bytes(), original_base)
        backup = Path(result['workspace']['backup']) / '.workspace/repo/资料入口.md'
        self.assertEqual(backup.read_bytes(), raw)
        self.assertFalse((workspace / '.workspace').exists())
        stable = entry.fingerprint(workspace)
        self.assertEqual(self.run_workspace(source, apply=True)['workspace']['status'], 'unchanged')
        self.assertEqual(entry.fingerprint(workspace), stable)
        self.assertFalse((workspace / '.workspace').exists())

    def test_different_old_and_new_navigation_blocks_workspace_without_touching_either(self):
        source = self.workspace_source()
        workspace, _ = self.seed_legacy_workspace(source)
        (workspace / 'docs/资料入口.md').write_text('Independent new entry.\n', encoding='utf-8')
        before = entry.fingerprint(workspace)
        result = self.run_workspace(source, apply=True)
        self.assertEqual(result['workspace']['status'], 'conflict')
        self.assertEqual(entry.fingerprint(workspace), before)

    def test_missing_legacy_baseline_does_not_discard_custom_navigation(self):
        source = self.workspace_source()
        workspace, base = self.seed_legacy_workspace(source)
        (base / '.workspace/repo/资料入口.md').unlink()
        legacy = workspace / '.workspace/repo/资料入口.md'
        legacy.write_text('Unbased personal navigation.\n', encoding='utf-8')
        before = entry.fingerprint(workspace)
        self.assertEqual(self.run_workspace(source, apply=True)['workspace']['status'], 'conflict')
        self.assertEqual(entry.fingerprint(workspace), before)

    def test_older_workspace_without_mapping_example_gets_empty_visible_mapping_in_preview(self):
        source = self.workspace_source()
        (source / 'templates/general-workspace/目录映射.example.json').unlink()
        result = self.run_workspace(source)
        self.assertEqual(result['workspace']['status'], 'changes')
        self.assertFalse((self.root / 'workspace').exists())
        self.run_workspace(source, apply=True)
        mapping = json.loads((self.root / 'workspace/docs/目录映射.json').read_text(encoding='utf-8'))
        self.assertEqual(mapping['files'], [])
        self.assertFalse((self.root / 'workspace/.workspace').exists())

    def test_existing_native_adoption_record_preserves_layers_baselines_and_exclusions(self):
        shutil.copy2(REPO / 'skills/knowledge-update/scripts/catalog.py', self.source / 'skills/knowledge-update/scripts/catalog.py')
        manifest = self.source / 'skills/knowledge-update/references/skill-catalog.json'
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({'compatibility_entries': [], 'renames': {'workspace-old': 'workspace-sync'}}), encoding='utf-8')
        native = self.root / 'native-state'
        native.mkdir()
        record = native / 'record.json'
        value = {'repository': 'Owner/knowledge', 'selection': {'mode': 'all', 'path': str(self.root / 'skills'), 'exclusions': ['workspace-old']},
                 'layers': [{'path': str(self.root / 'skills'), 'writable': True, 'adopted': ['knowledge-update']},
                            {'path': str(self.root / 'other-layer'), 'writable': False, 'adopted': ['workspace-sync']}],
                 'personal_options': {'retain': True}}
        record.write_text(json.dumps(value), encoding='utf-8')
        (native / 'baselines').mkdir()
        (native / 'baselines/original.bin').write_bytes(b'original baseline\r\n')
        (native / 'adoption-update.json').write_text('{"layers": {"kept": {}}}', encoding='utf-8')
        before = entry.fingerprint(native)
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run', side_effect=self.external_install):
            result = entry.install(self.args(record=str(record), apply=True, knowledge_only=True))
        self.assertEqual(result['selected'], ['knowledge-update', 'workspace-maintenance'])
        self.assertEqual(result['adoption_record']['path'], str(record))
        self.assertEqual(result['adoption_record']['selection'], value['selection'])
        self.assertEqual(entry.fingerprint(native), before)
        self.assertFalse((self.root / 'other-layer').exists())
        self.assertFalse((self.root / 'work/adoption.json').exists())
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run') as installer:
            entry.install(self.args(record=str(record), apply=True, knowledge_only=True))
        installer.assert_not_called()
        self.assertEqual(entry.fingerprint(native), before)

    def test_adoption_layer_or_repository_mismatch_is_rejected_before_targets(self):
        record = self.root / 'record.json'
        for value in ({'repository': 'Other/knowledge', 'skills_dir': str(self.root / 'skills')},
                      {'repository': 'Owner/knowledge', 'skills_dir': str(self.root / 'different')}):
            record.write_text(json.dumps(value), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'repository|layer'):
                entry.install(self.args(record=str(record), knowledge_only=True, apply=True))
            self.assertFalse((self.root / 'skills').exists())

    def test_existing_record_source_override_is_not_installed_from_generic_source(self):
        record = self.root / 'record.json'
        record.write_text(json.dumps({'repository': 'Owner/knowledge', 'skills_dir': str(self.root / 'skills'),
                                     'selection': {'mode': 'all'}, 'source_overrides': {'workspace-sync': {'branch': 'personal'}}}), encoding='utf-8')
        with patch.object(entry, 'fetch', side_effect=self.fetch), patch.object(entry.subprocess, 'run', side_effect=self.external_install):
            result = entry.install(self.args(record=str(record), knowledge_only=True, apply=True))
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(next(x for x in result['knowledge'] if x['skill'] == 'workspace-sync')['status'], 'source-override-pending')
        self.assertFalse((self.root / 'skills/workspace-sync').exists())


if __name__ == '__main__':
    unittest.main()
