"""Synthetic preview only: no network or real skill installation."""
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch
import unittest

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('preview_fixture', HERE / 'test_install.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)

class CompatibilityPreviewTests(unittest.TestCase):
    args = fixture.FirstInstallTests.args
    fetch = fixture.FirstInstallTests.fetch
    def setUp(self):
        fixture.FirstInstallTests.setUp(self)
        self.rules = {'compatibility_entries': [], 'legacy_mirrors': [],
                      'paths': {'old-name': 'skills/old-name', 'new-name': 'skills/new-name'},
                      'renames': {'old-name': 'new-name'},
                      'skill_dependencies': {'old-name': ['new-name'], 'new-name': ['knowledge-update']}}
        for name in ['old-name', 'new-name']:
            p = self.source / 'skills' / name
            p.mkdir()
            (p / 'SKILL.md').write_text('# synthetic ' + name, encoding='utf-8')
        helper = self.source / 'skills/knowledge-update/scripts/catalog.py'
        helper.write_bytes((fixture.REPO / 'skills/knowledge-update/scripts/catalog.py').read_bytes())
        self.manifest = self.source / 'skills/knowledge-update/references/skill-catalog.json'
        self.manifest.parent.mkdir()
        self.manifest.write_text(json.dumps(self.rules), encoding='utf-8')
    def preview(self, **kwargs):
        with patch.object(fixture.entry, 'fetch', side_effect=self.fetch):
            return fixture.entry.install(self.args(knowledge_only=True, apply=False, **kwargs))
    def test_explicit_old_name_preview_preserves_both_package_paths(self):
        result = self.preview(skills=['old-name'])
        self.assertEqual(result['selected'], ['knowledge-update', 'new-name', 'old-name'])
        self.assertFalse((self.root / 'skills').exists())
        self.assertTrue((self.source / 'skills/old-name/SKILL.md').is_file())
    def test_default_all_excludes_old_compatibility_package(self):
        self.assertNotIn('old-name', self.preview(all_skills=True)['selected'])
    def test_duplicate_explicit_selection_rejected(self):
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.preview(skills=['old-name', 'old-name'])
    def test_unknown_selection_rejected(self):
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.preview(skills=['not-configured'])
    def test_unknown_dependency_rejected(self):
        self.rules['skill_dependencies']['new-name'] = ['missing-package']
        self.manifest.write_text(json.dumps(self.rules), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.preview(skills=['old-name'])
