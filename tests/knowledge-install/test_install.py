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


class FirstInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'source'
        for name in ('knowledge-update', 'workspace-sync'):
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
                      knowledge_only=False, skills=None, all_skills=False, apply=False)
        values.update(kwargs)
        return argparse.Namespace(**values)

    def fetch(self, repository, commit, destination, private=False):
        if private:
            raise PermissionError('private source denied in this fixture')
        return self.source

    def external_install(self, command, **kwargs):
        self.assertEqual(command[2], str(self.installer))
        dest = Path(command[command.index('--dest') + 1])
        for path in command[command.index('--path') + 1:command.index('--dest')]:
            shutil.copytree(self.source / path, dest / Path(path).name)
        return subprocess.CompletedProcess(command, 0, stdout=b'installed', stderr=b'')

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


if __name__ == '__main__':
    unittest.main()
