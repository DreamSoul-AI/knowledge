"""Adjacent synthetic sources and real isolated filesystem writes; no live installations."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('update_adoption', REPO / 'skills/knowledge-update/scripts/update_adoption.py')
api = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api)
REV = 'b' * 40

class AdoptionTests(unittest.TestCase):
    def test_published_legacy_mirrors_match_canonical_packages(self):
        rules = api.catalogue.manifest(REPO)
        catalog = api.catalogue.primary_catalog(REPO, rules)
        for name in rules.get('legacy_mirrors', []):
            self.assertEqual(catalog[name], REPO / rules['paths'][name])

    def test_grok_compatibility_does_not_alias_either_executor(self):
        rules = api.catalogue.manifest(REPO)
        primary = api.catalogue.primary_catalog(REPO, rules)
        self.assertNotIn('grok', primary)
        self.assertTrue({'grok-bot', 'grok-build'} <= set(primary))
        self.assertEqual(api.catalogue.canonical('grok', REPO, rules), 'grok')
        self.assertTrue((api.catalogue.package_path(REPO, 'grok', rules) / 'SKILL.md').is_file())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.old, self.new = self.root / 'old', self.root / 'new'
        for source in [self.old, self.new]:
            p = source / 'skills/knowledge-update/references/skill-catalog.json'
            p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'compatibility_entries': ['compat-entry'], 'renames': {'old-name': 'new-name'}}))
        self.package(self.old, 'old-name', 'version one')
        self.package(self.new, 'new-name', 'version two')
        self.package(self.old, 'stable-name', 'version one')
        self.package(self.new, 'stable-name', 'version two')
        self.package(self.new, 'new-addition', 'new capability')
        self.package(self.new, 'compat-entry', 'retained compatibility')
        self.user = self.root / 'user/skills'
        self.project = self.root / 'project/.agents/skills'
        self.user.mkdir(parents=True); self.project.mkdir(parents=True)
        self.record = {'repository': 'Synthetic/knowledge', 'selection': {'mode': 'all'},
                       'layers': [{'path': str(self.user), 'writable': True, 'adopted': ['old-name', 'stable-name']}]}
        self.state = self.root / 'state'
        # The unit suite uses a filesystem adapter. The host test uses the real installer.
        self.installer = SimpleNamespace(
            _validate_skill=lambda package, _: (Path(package) / 'SKILL.md').read_bytes(),
            _copy_skill=shutil.copytree,
        )

    def package(self, source, name, version):
        p = source / 'skills' / name
        p.mkdir(parents=True, exist_ok=True)
        (p / 'SKILL.md').write_text('---\nname: '+name+'\ndescription: Synthetic migration fixture.\n---\n\n# '+name+'\n\n'+version+'\n\nStable local notes below.\n', encoding='utf-8')
        (p / 'references').mkdir(exist_ok=True)
        (p / 'references/data.txt').write_text(version, encoding='utf-8')
        return p

    def seed(self, name, root=None):
        target = (root or self.user) / name
        shutil.copytree(self.old / 'skills' / name, target)
        return target

    def run_update(self, apply=True, record=None):
        return self.reconcile(self.new, REV, record or self.record, apply, self.old)

    def reconcile(self, source, revision, record, apply, base):
        load_module = api.load_module
        with patch.object(api, 'load_module', side_effect=lambda name, path: (
            self.installer if name == 'existing_skill_installer' else load_module(name, path)
        )):
            return api.reconcile(source, revision, record, self.state, self.root / 'work',
                                 apply, base, self.root / 'installer-placeholder')

    def snapshot(self, path):
        return {p.relative_to(path).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in path.rglob('*') if p.is_file()} if path.exists() else {}

    def test_previously_adopted_compatibility_entry_keeps_local_files(self):
        self.package(self.old, 'compat-entry', 'old compatibility')
        target = self.seed('compat-entry')
        (target / 'local-note.txt').write_text('personal addition', encoding='utf-8')
        self.record['layers'][0]['adopted'].append('compat-entry')
        result = self.run_update()
        self.assertEqual(result['status'], 'complete')
        self.assertIn('retained compatibility', (target / 'SKILL.md').read_text())
        self.assertEqual((target / 'local-note.txt').read_text(), 'personal addition')
        self.assertFalse((self.user / 'grok-bot').exists())
        self.assertFalse((self.user / 'grok-build').exists())

    def test_check_mode_never_mutates_targets_or_durable_state(self):
        self.seed('old-name')
        before = self.snapshot(self.user)
        result = self.run_update(False)
        self.assertEqual(result['status'], 'complete')
        self.assertTrue(any(i['skill'] == 'new-addition' for i in result['layers'][0]['items']))
        self.assertEqual(self.snapshot(self.user), before)
        self.assertFalse(self.state.exists())

    def test_mapped_source_updates_flat_install_from_old_flat_baseline(self):
        self.seed('stable-name')
        moved = self.new / 'skills/work/stable-name'
        moved.parent.mkdir(parents=True)
        shutil.move(self.new / 'skills/stable-name', moved)
        manifest = self.new / 'skills/knowledge-update/references/skill-catalog.json'
        rules = json.loads(manifest.read_text())
        rules['paths'] = {'stable-name': 'skills/work/stable-name'}
        manifest.write_text(json.dumps(rules))
        result = self.run_update()
        self.assertEqual(result['status'], 'complete')
        self.assertIn('version two', (self.user / 'stable-name/SKILL.md').read_text())
        self.assertFalse((self.user / 'work').exists())

    def test_reject_mapped_escape_and_missing_leaf(self):
        manifest = self.new / 'skills/knowledge-update/references/skill-catalog.json'
        rules = json.loads(manifest.read_text())
        for value in ('skills/../stable-name', 'skills/work/stable-name'):
            with self.subTest(value=value):
                rules['paths'] = {'stable-name': value}
                manifest.write_text(json.dumps(rules))
                with self.assertRaises(ValueError):
                    self.run_update(False)

    def test_reject_duplicate_root_and_mapped_identity(self):
        nested = self.new / 'skills/work/stable-name'
        nested.parent.mkdir(parents=True)
        shutil.copytree(self.new / 'skills/stable-name', nested)
        manifest = self.new / 'skills/knowledge-update/references/skill-catalog.json'
        rules = json.loads(manifest.read_text())
        rules['paths'] = {'stable-name': 'skills/work/stable-name'}
        manifest.write_text(json.dumps(rules))
        with self.assertRaisesRegex(ValueError, 'Duplicate root'):
            self.run_update(False)

    def test_explicit_legacy_mirror_is_deduplicated_and_must_match(self):
        nested = self.new / 'skills/work/stable-name'
        nested.parent.mkdir(parents=True)
        shutil.copytree(self.new / 'skills/stable-name', nested)
        manifest = self.new / 'skills/knowledge-update/references/skill-catalog.json'
        rules = json.loads(manifest.read_text())
        rules['paths'] = {'stable-name': 'skills/work/stable-name'}
        rules['legacy_mirrors'] = ['stable-name']
        manifest.write_text(json.dumps(rules))
        result = self.run_update(False)
        self.assertEqual(sum(i['skill'] == 'stable-name' for i in result['layers'][0]['items']), 1)
        (self.new / 'skills/stable-name/references/data.txt').write_text('diverged')
        with self.assertRaisesRegex(ValueError, 'Legacy mirror differs'):
            self.run_update(False)

    def test_all_adds_complete_packages_migrates_custom_and_rerun_is_noop(self):
        old = self.seed('old-name'); self.seed('stable-name')
        with (old / 'SKILL.md').open('a', encoding='utf-8') as f: f.write('\nPersonal note preserved.\n')
        (old / 'extra.txt').write_text('local extra')
        result = self.run_update()
        self.assertEqual(result['status'], 'complete')
        self.assertFalse(old.exists())
        self.assertIn('Personal note preserved.', (self.user/'new-name/SKILL.md').read_text())
        self.assertEqual((self.user/'new-name/extra.txt').read_text(), 'local extra')
        self.assertTrue((self.user/'new-addition/references/data.txt').is_file())
        self.assertFalse((self.user/'compat-entry').exists())
        before = self.snapshot(self.user); state = self.snapshot(self.state)
        second = self.run_update()
        self.assertTrue(all(i['status']=='unchanged' for i in second['layers'][0]['items']))
        self.assertEqual(self.snapshot(self.user), before)
        self.assertEqual(self.snapshot(self.state), state)

    def test_cross_layer_new_and_old_retire_only_old_in_its_layer(self):
        self.seed('old-name')
        shutil.copytree(self.new/'skills/new-name', self.project/'new-name')
        self.record['layers'].append({'path':str(self.project),'writable':False,'adopted':['new-name']})
        self.record['selection']={'mode':'selected','skills':['new-name']}
        self.record['skills_dir'] = str(self.project)
        before=self.snapshot(self.project)
        result=self.run_update()
        self.assertEqual(result['status'],'complete')
        self.assertFalse((self.user/'old-name').exists())
        self.assertTrue((self.user/'new-name').exists())
        self.assertEqual(before,self.snapshot(self.project))

    def test_catalog_expansion_only_at_the_adopted_root(self):
        self.seed('old-name')
        shutil.copytree(self.new / 'skills/new-name', self.project / 'new-name')
        self.record['skills_dir'] = str(self.project)
        self.record['layers'].append({'path': str(self.project), 'writable': True, 'adopted': ['new-name']})

        result = self.run_update()

        self.assertEqual(result['status'], 'complete')
        self.assertEqual({p.name for p in self.user.iterdir()}, {'new-name', 'stable-name'})
        self.assertEqual({p.name for p in self.project.iterdir()}, {'new-name', 'stable-name', 'new-addition'})
        self.assertFalse((self.user / 'new-addition').exists())

    def test_selected_additions_only_at_the_adopted_root(self):
        self.seed('old-name')
        self.record['selection'] = {'mode': 'selected', 'skills': ['new-addition'], 'path': str(self.project)}
        self.record['layers'][0]['adopted'] = ['old-name']
        self.record['layers'].append({'path': str(self.project), 'writable': True, 'adopted': []})

        self.assertEqual(self.run_update()['status'], 'complete')
        self.assertEqual({p.name for p in self.user.iterdir()}, {'new-name'})
        self.assertEqual({p.name for p in self.project.iterdir()}, {'new-addition'})

    def test_ambiguous_multi_layer_scope_keeps_known_items_without_expansion(self):
        self.seed('old-name')
        self.record['layers'][0]['adopted'] = ['old-name']
        self.record['layers'].append({'path': str(self.project), 'writable': True, 'adopted': []})

        result = self.run_update()

        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['scope_status'], 'missing-selection-path')
        self.assertEqual({p.name for p in self.user.iterdir()}, {'new-name'})
        self.assertEqual(list(self.project.iterdir()), [])

    def test_undeclared_selection_path_fails_before_write(self):
        self.record['selection']['path'] = str(self.project)
        before = self.snapshot(self.user)
        with self.assertRaisesRegex(ValueError, 'declared installation layer'):
            self.run_update()
        self.assertEqual(self.snapshot(self.user), before)
        self.assertFalse(self.state.exists())

    def test_known_legacy_caller_holds_only_the_affected_package(self):
        old = self.seed('old-name')
        self.record['layers'][0]['keep_legacy'] = ['old-name']
        before = self.snapshot(old)

        result = self.run_update()

        legacy = next(item for item in result['layers'][0]['items'] if item['skill'] == 'new-name')
        self.assertEqual(legacy['status'], 'legacy-references-pending')
        self.assertEqual(legacy['reference_review'], ['old-name'])
        self.assertEqual(self.snapshot(old), before)
        self.assertFalse((self.user / 'new-name').exists())
        self.assertTrue((self.user / 'new-addition').exists())

    def test_non_authorized_layer_is_unchanged(self):
        self.seed('old-name')
        self.record['layers'][0]['writable']=False
        before=self.snapshot(self.user)
        self.assertEqual(self.run_update()['status'],'partial')
        self.assertEqual(before,self.snapshot(self.user))

    def test_selected_and_unrecorded_do_not_expand(self):
        self.seed('stable-name')
        self.record['selection']={'mode':'selected','skills':['stable-name']}
        self.run_update()
        self.assertEqual({p.name for p in self.user.iterdir()},{'stable-name'})
        self.record.pop('selection')
        self.record['layers'][0]['adopted']=['stable-name']
        self.assertEqual([i['skill'] for i in self.run_update()['layers'][0]['items']],['stable-name'])

    def test_published_compatibility_is_preserved_and_explicitly_selectable(self):
        self.package(self.new,'old-name','still published compatibility')
        self.seed('old-name')
        self.record['selection']={'mode':'selected','skills':['old-name']}
        self.assertEqual(self.run_update()['status'],'complete')
        self.assertTrue((self.user/'old-name').is_dir())
        self.assertFalse((self.user/'new-name').exists())

    def test_exclusions_and_local_untracked_skills(self):
        (self.user/'unrelated').mkdir();(self.user/'unrelated/note').write_text('keep')
        self.record['selection']['exclusions']=['new-addition']
        self.run_update()
        self.assertFalse((self.user/'new-addition').exists())
        self.assertEqual((self.user/'unrelated/note').read_text(),'keep')

    def test_conflict_keeps_legacy_and_other_work_continues(self):
        self.seed('old-name')
        (self.user/'old-name/references/data.txt').write_text('human conflict')
        result=self.run_update()
        self.assertEqual(result['status'],'partial')
        self.assertTrue((self.user/'old-name').exists())
        self.assertFalse((self.user/'new-name').exists())
        self.assertTrue((self.user/'new-addition').exists())

    def test_backups_outside_discovery_preserve_original_package(self):
        self.seed('old-name')
        original=api.updater.inventory(self.user/'old-name')
        result=self.run_update()
        item=next(i for i in result['layers'][0]['items'] if i['skill']=='new-name')
        self.assertEqual(api.updater.inventory(Path(item['backup'])/'retired-old-name'),original)
        self.assertFalse(Path(item['backup']).is_relative_to(self.user))

    def test_concurrent_change_after_backup_is_not_overwritten(self):
        self.seed('stable-name')
        self.record['selection']={'mode':'selected','skills':['stable-name']}
        original=api.shutil.copytree
        def copy(src,dst,*args,**kwargs):
            result=original(src,dst,*args,**kwargs)
            if 'backups' in Path(dst).parts:
                (self.user/'stable-name/references/data.txt').write_text('parallel human')
            return result
        with patch.object(api.shutil,'copytree',side_effect=copy): result=self.run_update()
        self.assertEqual(result['status'],'partial')
        self.assertEqual((self.user/'stable-name/references/data.txt').read_text(),'parallel human')

    def test_installer_adoption_record_is_accepted_conservatively(self):
        self.seed('stable-name')
        record={'versions':{'knowledge':{'repository':'Synthetic/knowledge'}},'skills_dir':str(self.user),
                'knowledge':[{'skill':'stable-name','status':'adopted'},
                             {'skill':'new-addition','status':'failed'}]}
        self.assertEqual([i['skill'] for i in self.run_update(False,record)['layers'][0]['items']],['stable-name'])

    def test_tracked_old_state_key_migrates_and_does_not_reappear(self):
        self.seed('old-name')
        self.record.pop('selection')
        self.record['layers'][0]['adopted']=['old-name']
        first=self.reconcile(self.old,'a'*40,self.record,True,None)
        self.assertEqual(first['status'],'complete')
        second=self.run_update()
        self.assertEqual(second['status'],'complete')
        state=json.loads((self.state/'adoption-update.json').read_text())
        self.assertNotIn('old-name',state['layers'][str(self.user.resolve())])
        again=self.run_update()
        self.assertEqual(again['status'],'complete')
        self.assertEqual([i['skill'] for i in again['layers'][0]['items']],['new-name'])

    def test_product_steps_install_independently_and_old_collection_selects_trial(self):
        for requested, expected in [('product-search', 'product-search'),
                                    ('product-analysis', 'product-analysis'),
                                    ('product-trial', 'product-trial'),
                                    ('product-usability-test', 'product-trial'),
                                    ('product-trial-collection', 'product-trial')]:
            with self.subTest(requested=requested):
                self.record['selection'] = {'mode': 'selected', 'skills': [requested]}
                result = self.reconcile(REPO, REV, self.record, False, None)
                self.assertEqual(result['status'], 'complete')
                self.assertEqual([i['skill'] for i in result['layers'][0]['items']], [expected])

    def old_trial_suite(self):
        parent = self.package(self.old, 'product-usability-test', 'coordinator')
        for child in ('product-trial-collection', 'product-trial-analysis'):
            old = self.package(self.old, child, 'old phase')
            shutil.move(str(old), str(parent / child))
        self.record['selection'] = {'mode': 'selected', 'skills': [parent.name]}
        return self.seed(parent.name)

    def test_nested_trial_upgrade_uses_saved_parent_when_old_source_is_offline(self):
        parent = self.old_trial_suite()
        self.record['layers'][0]['adopted'] = [parent.name]
        initial = self.reconcile(self.old, 'a' * 40, self.record, True, None)
        self.assertEqual(initial['status'], 'complete', initial)
        (parent / 'product-trial-collection/notes.md').write_text('trial notes')
        (parent / 'product-trial-analysis/notes.md').write_text('analysis notes')
        before = self.snapshot(self.user)
        preview = self.reconcile(REPO, REV, self.record, False, None)
        self.assertEqual(preview['status'], 'complete', preview)
        self.assertEqual(before, self.snapshot(self.user))
        result = self.reconcile(REPO, REV, self.record, True, None)
        self.assertEqual(result['status'], 'complete', result)
        self.assertFalse(parent.exists())
        self.assertEqual((self.user / 'product-trial/notes.md').read_text(), 'trial notes')
        self.assertEqual((self.user / 'product-analysis/notes.md').read_text(), 'analysis notes')

    def test_old_trial_merges_collection_into_parent_and_promotes_analysis_once(self):
        parent = self.old_trial_suite()
        preference = 'trial-reader-preferences.local.md'
        (parent / 'product-trial-collection' / preference).write_text('plain language')
        (parent / 'product-trial-analysis' / 'notes.md').write_text('keep analysis notes')
        before = self.snapshot(self.user)
        preview = self.reconcile(REPO, REV, self.record, False, self.old)
        self.assertEqual(preview['status'], 'complete')
        self.assertEqual(before, self.snapshot(self.user))
        result = self.reconcile(REPO, REV, self.record, True, self.old)
        self.assertEqual(result['status'], 'complete', result)
        self.assertFalse(parent.exists())
        trial = self.user / 'product-trial'
        self.assertEqual((trial / preference).read_text(), 'plain language')
        self.assertEqual((self.user / 'product-analysis/notes.md').read_text(), 'keep analysis notes')
        self.assertFalse((self.user / 'product-search').exists())
        self.assertEqual(list(trial.rglob('SKILL.md')), [trial / 'SKILL.md'])
        after = self.snapshot(self.user)
        repeat = self.reconcile(REPO, REV, self.record, True, self.old)
        self.assertEqual(repeat['status'], 'complete')
        self.assertEqual(after, self.snapshot(self.user))

    def test_conflicting_nested_trial_preferences_leave_original_suite_intact(self):
        parent = self.old_trial_suite()
        preference = 'trial-reader-preferences.local.md'
        (parent / preference).write_text('local parent preference')
        (parent / 'product-trial-collection' / preference).write_text('different child preference')
        before = self.snapshot(parent)
        result = self.reconcile(REPO, REV, self.record, True, self.old)
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(before, self.snapshot(parent))

    def test_held_trial_parent_keeps_both_embedded_stages(self):
        parent = self.old_trial_suite()
        self.record['layers'][0]['keep_legacy'] = [parent.name]
        before = self.snapshot(self.user)
        result = self.reconcile(REPO, REV, self.record, True, self.old)
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(before, self.snapshot(self.user))

    def test_flat_trial_rename_merges_both_personalizations_without_extra_packages(self):
        legacy = 'product-usability-test'
        self.package(self.old, legacy, 'old independent trial')
        old = self.seed(legacy)
        (old / 'trial-reader-preferences.local.md').write_text('plain language')
        trial = self.user / 'product-trial'
        shutil.copytree(REPO / 'skills/product/product-trial', trial)
        (trial / 'local-notes.md').write_text('existing notes')
        self.record['selection'] = {'mode': 'selected', 'skills': [legacy, trial.name]}
        result = self.reconcile(REPO, REV, self.record, True, self.old)
        self.assertEqual(result['status'], 'complete', result)
        self.assertEqual(list(self.user.iterdir()), [trial])
        self.assertEqual((trial / 'trial-reader-preferences.local.md').read_text(), 'plain language')
        self.assertEqual((trial / 'local-notes.md').read_text(), 'existing notes')
        item, = result['layers'][0]['items']
        self.assertIn(legacy, item['reference_review'])
        self.assertTrue((Path(item['backup']) / legacy / 'SKILL.md').is_file())

    def bundled_parent(self):
        old_parent = self.package(self.old, 'parent-skill', 'old parent')
        self.package(self.new, 'parent-skill', 'new parent')
        shutil.move(str(self.old/'skills/old-name'), str(old_parent/'old-name'))
        path=self.new/'skills/knowledge-update/references/skill-catalog.json'
        rules=json.loads(path.read_text())
        rules.update(historical_paths={'old-name':'skills/parent-skill/old-name'},
                     bundled_migrations=[{'parent':'parent-skill','path':'old-name','legacy':'old-name','skill':'new-name'}],
                     skill_dependencies={'parent-skill':['new-name']})
        path.write_text(json.dumps(rules))
        self.record.pop('selection')
        self.record['layers'][0]['adopted']=['parent-skill']
        self.seed('parent-skill')
        return self.user/'parent-skill'

    def test_bundled_child_migrates_customization_before_parent_and_rerun_is_noop(self):
        parent=self.bundled_parent()
        child=parent/'old-name'
        with (child/'SKILL.md').open('a') as file: file.write('\nPersonal appended note.\n')
        (child/'local-profile.md').write_text('private preference')
        preview=self.run_update(False)
        self.assertEqual(preview['status'],'complete')
        self.assertTrue((child/'SKILL.md').is_file())
        result=self.run_update()
        self.assertEqual(result['status'],'complete')
        self.assertFalse((child/'SKILL.md').exists())
        self.assertIn('Personal appended note.',(self.user/'new-name/SKILL.md').read_text())
        self.assertEqual((self.user/'new-name/local-profile.md').read_text(),'private preference')
        self.assertIn('new parent',(parent/'SKILL.md').read_text())
        before=self.snapshot(self.user); state=self.snapshot(self.state)
        again=self.run_update()
        self.assertEqual(again['status'],'complete')
        self.assertTrue(all(i['status']=='unchanged' for i in again['layers'][0]['items']))
        self.assertEqual(self.snapshot(self.user),before)
        self.assertEqual(self.snapshot(self.state),state)

    def test_bundled_child_conflict_preserves_parent_and_original_child(self):
        parent=self.bundled_parent()
        (parent/'old-name/references/data.txt').write_text('local conflicting edit')
        before=self.snapshot(parent)
        result=self.run_update()
        self.assertEqual(result['status'],'partial')
        self.assertEqual(self.snapshot(parent),before)
        self.assertFalse((self.user/'new-name').exists())
        self.assertEqual(next(i for i in result['layers'][0]['items'] if i['skill']=='parent-skill')['status'],'dependency-pending')

    def test_parent_conflict_retains_nested_package_after_child_promotion(self):
        parent=self.bundled_parent()
        (parent/'references/data.txt').write_text('parent conflicting edit')
        before=self.snapshot(parent)
        result=self.run_update()
        self.assertEqual(result['status'],'partial')
        self.assertTrue((self.user/'new-name/SKILL.md').is_file(), result)
        self.assertEqual(self.snapshot(parent),before)

    def test_held_bundled_legacy_does_not_change_parent(self):
        parent=self.bundled_parent()
        self.record['layers'][0]['keep_legacy']=['old-name']
        before=self.snapshot(parent)
        self.assertEqual(self.run_update()['status'],'partial')
        self.assertEqual(self.snapshot(parent),before)

    def test_excluded_dependency_does_not_remove_old_bundle(self):
        parent=self.bundled_parent()
        self.record['selection']={'mode':'selected','skills':['parent-skill'],'exclusions':['new-name']}
        before=self.snapshot(parent)
        self.assertEqual(self.run_update()['status'],'partial')
        self.assertEqual(self.snapshot(parent),before)


    def baseline_path(self, name):
        return self.state / 'baselines' / api.hashlib_key(str(self.user.resolve())) / name / REV

    def check_line_ending_baseline(self, initial, subsequent):
        self.record['selection'] = {'mode': 'selected', 'skills': ['stable-name']}
        self.record['layers'][0]['adopted'] = []
        source = self.new / 'skills/stable-name'
        for path in source.rglob('*'):
            if path.is_file():
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', initial))
        self.assertEqual(self.run_update()['status'], 'complete')
        before_state, before_install = self.snapshot(self.state), self.snapshot(self.user)
        for path in source.rglob('*'):
            if path.is_file():
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', subsequent))
        result = self.run_update()
        self.assertEqual(result['status'], 'complete', result)
        self.assertEqual(self.snapshot(self.state), before_state)
        self.assertEqual(self.snapshot(self.user), before_install)

    def test_lf_source_accepts_crlf_saved_baseline_without_rewriting_it(self):
        self.check_line_ending_baseline(b'\r\n', b'\n')

    def test_crlf_source_accepts_lf_saved_baseline_without_rewriting_it(self):
        self.check_line_ending_baseline(b'\n', b'\r\n')

    def test_invalid_baseline_reports_partial_and_resumes_completed_packages(self):
        self.record['selection'] = {'mode': 'selected', 'skills': ['new-addition', 'stable-name']}
        self.record['layers'][0]['adopted'] = []
        self.seed('stable-name')
        baseline = self.baseline_path('stable-name')
        shutil.copytree(self.new / 'skills/stable-name', baseline)
        (baseline / 'references/data.txt').write_bytes(b'actually different body')
        original_target, original_baseline = self.snapshot(self.user), self.snapshot(baseline)
        self.assertEqual(self.run_update(False)['status'], 'partial')
        self.assertEqual(self.snapshot(self.user), original_target)
        self.assertEqual(self.snapshot(baseline), original_baseline)
        result = self.run_update()
        self.assertEqual(result['status'], 'partial', result)
        items = {i['skill']: i for i in result['layers'][0]['items']}
        self.assertEqual(items['new-addition']['status'], 'installed')
        self.assertEqual(items['stable-name']['status'], 'conflict')
        self.assertIn('Saved baseline changed', items['stable-name']['reason'])
        self.assertEqual(self.snapshot(self.user / 'stable-name'),
                         {k.removeprefix('stable-name/'): v for k, v in original_target.items()})
        self.assertEqual(self.snapshot(baseline), original_baseline)
        saved = json.loads((self.state / 'adoption-update.json').read_text())
        self.assertEqual(set(saved['layers'][str(self.user.resolve())]), {'new-addition'})
        completed = self.snapshot(self.user / 'new-addition')
        (baseline / 'references/data.txt').write_bytes((self.new / 'skills/stable-name/references/data.txt').read_bytes())
        again = self.run_update()
        self.assertEqual(again['status'], 'complete', again)
        self.assertEqual(next(i for i in again['layers'][0]['items'] if i['skill'] == 'new-addition')['status'], 'unchanged')
        self.assertEqual(self.snapshot(self.user / 'new-addition'), completed)


    def test_source_identity_rejects_body_encoding_and_binary_changes(self):
        for left, right in [(b'text\n', b'changed\r\n'),
                            (b'\x00data\n', b'\x00data\r\n'),
                            (b'\xffdata\n', b'\xffdata\r\n'),
                            (b'text\n', b'\xef\xbb\xbftext\n')]:
            with self.subTest(left=left):
                self.assertFalse(api.source_bytes_equal(left, right))
        self.assertTrue(api.source_bytes_equal(b'\x00raw', b'\x00raw'))
        self.assertTrue(api.source_bytes_equal(b'UTF-8 text\r\n', b'UTF-8 text\n'))
        left = self.new / 'skills/stable-name'
        right = self.root / 'package-copy'
        shutil.copytree(left, right)
        (right / 'extra.txt').write_bytes(b'extra')
        self.assertFalse(api.same_source_package(left, right))
        (right / 'extra.txt').unlink()
        (right / 'references/data.txt').unlink()
        self.assertFalse(api.same_source_package(left, right))

    def test_raw_blob_frames_reject_missing_wrong_or_truncated_objects(self):
        oid = b'a' * 40
        payload = b'\x00\n\t\xff\n'
        batch = [('skills/space name', oid, len(payload)), ('skills/empty', oid, 0)]
        header = oid + b' blob 5\n'
        frame = header + payload + b'\n' + oid + b' blob 0\n\n'
        self.assertEqual(list(api.framed_blobs(batch, frame)),
                         [('skills/space name', payload), ('skills/empty', b'')])
        for broken in (oid + b' missing\n', b'b' + frame[1:], frame[:-1], frame + b'\n',
                       frame.replace(b'blob 5', b'blob 4'), frame.replace(b'blob', b'tree'),
                       frame.replace(payload + b'\n', payload + b'X')):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                list(api.framed_blobs(batch, broken))

    def test_blob_batches_keep_all_paths_with_bounded_groups(self):
        entries = [(str(i), b'a' * 40, size) for i, size in enumerate([2, 1, 0, 8, 2, 3])]
        batches = list(api.blob_batches(entries, max_count=2, max_bytes=4))
        self.assertEqual([len(b) for b in batches], [2, 1, 1, 1, 1])
        self.assertEqual([entry for batch in batches for entry in batch], entries)

    def test_fixed_git_crlf_and_lf_download_receipt_use_source_identity(self):
        def git(*args):
            return subprocess.check_output(['git', '-C', str(self.new), *args], stderr=subprocess.DEVNULL)
        binary = self.new / 'skills/stable-name/binary.dat'
        binary.write_bytes(b'\x00image\r\n')
        named = self.new / 'skills/new-addition/示例 with spaces.txt'
        named.write_bytes(b'raw $Format:%H$\n')
        (named.parent / '.gitattributes').write_bytes(b'*.txt export-ignore export-subst\n')
        for path in (self.new / 'skills').rglob('*'):
            if path.is_file() and path != binary:
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))
        git('init', '-q')
        git('-c', 'core.autocrlf=false', 'add', 'skills')
        git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '-qm', 'Pinned source fixture')
        revision = git('rev-parse', 'HEAD').decode().strip()
        for path in (self.new / 'skills').rglob('*'):
            if path.is_file() and path != binary:
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        api.verify_source(self.new, revision)
        cache = self.root / 'cache'
        shutil.copytree(self.new / 'skills', cache / 'skills')
        for path in (cache / 'skills').rglob('*'):
            if path.is_file() and path.name != 'binary.dat':
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))
        cache.with_suffix('.json').write_text(json.dumps({'commit': revision, 'files': api.updater.inventory(cache)}))
        api.verify_source(cache, revision)
        # A download receipt stays byte-exact even for a text-only transport change.
        cached_skill = cache / 'skills/stable-name/SKILL.md'
        cached_skill.write_bytes(cached_skill.read_bytes().replace(b'\n', b'\r\n'))
        with self.assertRaisesRegex(ValueError, 'download receipt'):
            api.verify_source(cache, revision)
        saved = named.read_bytes()
        named.write_bytes(b'different\n')
        with self.assertRaisesRegex(ValueError, 'fixed Git tree'):
            api.verify_source(self.new, revision)
        named.unlink()
        with self.assertRaisesRegex(ValueError, 'inventory'):
            api.verify_source(self.new, revision)
        named.write_bytes(saved)
        binary.write_bytes(b'\x00image\n')
        with self.assertRaisesRegex(ValueError, 'fixed Git tree'):
            api.verify_source(self.new, revision)

    def test_receipt_failure_after_write_reports_actual_installation_and_recovers(self):
        self.record['selection'] = {'mode': 'selected', 'skills': ['new-addition', 'stable-name']}
        self.record['layers'][0]['adopted'] = []
        self.seed('stable-name')
        real_save = api.save_if_changed
        def fail_second_receipt(path, value):
            if 'stable-name' in value['layers'].get(str(self.user.resolve()), {}):
                raise OSError('injected receipt write failure')
            real_save(path, value)
        with patch.object(api, 'save_if_changed', side_effect=fail_second_receipt):
            result = self.run_update()
        self.assertEqual(result['status'], 'partial')
        items = {i['skill']: i for i in result['layers'][0]['items']}
        self.assertEqual(items['new-addition']['status'], 'installed')
        self.assertEqual(items['stable-name']['status'], 'failed')
        self.assertEqual(items['stable-name']['installation_status'], 'updated')
        self.assertTrue(items['stable-name']['installation_written'])
        saved = json.loads((self.state / 'adoption-update.json').read_text())
        self.assertEqual(set(saved['layers'][str(self.user.resolve())]), {'new-addition'})
        before = self.snapshot(self.user)
        again = self.run_update()
        self.assertEqual(again['status'], 'complete')
        self.assertTrue(all(i['status'] == 'unchanged' for i in again['layers'][0]['items']))
        self.assertEqual(self.snapshot(self.user), before)


    def test_interrupted_baseline_copy_does_not_poison_retry(self):
        self.record['selection'] = {'mode': 'selected', 'skills': ['stable-name']}
        self.record['layers'][0]['adopted'] = []
        self.seed('stable-name')
        original_copy = api.shutil.copytree
        def interrupted_copy(source, target, *args, **kwargs):
            target = Path(target)
            if target.name == 'snapshot' and target.parent.name.startswith('baseline-'):
                target.mkdir()
                shutil.copy2(Path(source) / 'SKILL.md', target / 'SKILL.md')
                raise OSError('injected interrupted baseline copy')
            return original_copy(source, target, *args, **kwargs)
        with patch.object(api.shutil, 'copytree', side_effect=interrupted_copy):
            result = self.run_update()
        self.assertEqual(result['status'], 'partial')
        item = result['layers'][0]['items'][0]
        self.assertEqual(item['status'], 'failed')
        self.assertTrue(item['installation_written'])
        self.assertEqual(item['installation_status'], 'updated')
        self.assertFalse(self.baseline_path('stable-name').exists())
        self.assertEqual(list(self.baseline_path('stable-name').parent.glob('baseline-*')), [])
        installed = self.snapshot(self.user)
        again = self.run_update()
        self.assertEqual(again['status'], 'complete')
        self.assertEqual(again['layers'][0]['items'][0]['status'], 'unchanged')
        self.assertEqual(self.snapshot(self.user), installed)
        self.assertTrue(api.same_source_package(self.baseline_path('stable-name'), self.new / 'skills/stable-name'))


    @unittest.skipUnless(os.name == 'nt', 'Windows extended-path integration')
    def test_deep_backup_and_state_keep_existing_layer_identity(self):
        self.record['selection'] = {'mode': 'selected', 'skills': ['stable-name']}
        self.record['layers'][0]['adopted'] = ['stable-name']
        self.user = self.root.joinpath(*(['installation-root-' + 'x' * 28] * 5))
        self.record['layers'][0]['path'] = str(self.user)
        installed = api.updater.io_path(self.user / 'stable-name')
        shutil.copytree(self.old / 'skills/stable-name', installed)
        local = installed / '__pycache__' / ('cache-' + 'x' * 70 + '.pyc')
        local.parent.mkdir()
        local.write_bytes(b'preserved local cache')
        self.state = self.root.joinpath(*(['virtualized-state-' + 's' * 30] * 6))
        self.addCleanup(lambda: shutil.rmtree(api.updater.io_path(self.root), ignore_errors=True))
        self.assertGreater(len(str(self.state)), 260)
        self.assertGreater(len(str(local)), 260)
        result = self.run_update()
        self.assertEqual(result['status'], 'complete', result)
        item = result['layers'][0]['items'][0]
        backup = api.updater.io_path(Path(item['backup'])) / 'stable-name'
        self.assertEqual((backup / '__pycache__' / local.name).read_bytes(), b'preserved local cache')
        self.assertEqual(local.read_bytes(), b'preserved local cache')
        receipt = api.updater.io_path(self.state / 'adoption-update.json')
        state_before = receipt.read_bytes()
        saved = json.loads(state_before)
        self.assertEqual(list(saved['layers']), [str(self.user.resolve())])
        self.assertEqual(self.run_update()['status'], 'complete')
        self.assertEqual(receipt.read_bytes(), state_before)
        self.assertFalse((self.root / '.workspace').exists())

    @unittest.skipUnless(os.name == 'nt', 'Windows path aliases')
    def test_extended_path_alias_cannot_bypass_overlap(self):
        self.state = api.updater.io_path(self.user / 'state')
        with self.assertRaisesRegex(ValueError, 'must be separate'):
            self.run_update()
        self.assertFalse(self.state.exists())

    def test_extended_staging_keeps_bundled_child_exclusion(self):
        installed = self.seed('stable-name')
        child = installed / 'nested-child'
        child.mkdir()
        (child / 'SKILL.md').write_text('child remains separate')
        destination = self.root / 'stage'
        api.stage_package(installed, destination, None,
                          [{'parent': 'stable-name', 'path': 'nested-child'}])
        self.assertTrue((destination / 'SKILL.md').is_file())
        self.assertFalse((destination / 'nested-child').exists())
        self.assertTrue((child / 'SKILL.md').is_file())

    def test_receipt_busy_replace_retries_and_preserves_concurrent_edit(self):
        target = self.root / 'receipt.json'
        target.write_text('original', encoding='utf-8')
        actual_replace = api.os.replace
        calls = []
        def busy_once(source, dest):
            calls.append(dest)
            if len(calls) == 1:
                error = OSError('injected busy handle'); error.winerror = 32
                raise error
            return actual_replace(source, dest)
        with patch.object(api.os, 'replace', side_effect=busy_once), patch.object(api.updater.time, 'sleep'):
            api.save_if_changed(target, {'revision': REV})
        self.assertEqual(len(calls), 2)
        self.assertEqual(json.loads(target.read_text()), {'revision': REV})
        def edited_while_busy(source, dest):
            Path(dest).write_text('other writer', encoding='utf-8')
            error = OSError('injected busy handle'); error.winerror = 5
            raise error
        with patch.object(api.os, 'replace', side_effect=edited_while_busy), patch.object(api.updater.time, 'sleep'):
            with self.assertRaisesRegex(RuntimeError, 'Concurrent change'):
                api.save_if_changed(target, {'revision': 'new'})
        self.assertEqual(target.read_text(), 'other writer')
        self.assertEqual(list(self.root.glob('receipt.json.pending-*')), [])

    def test_receipt_busy_replace_exhaustion_reports_partial_and_resumes(self):
        self.record['layers'] = self.record['layers'][:1]
        self.record['selection'] = {'mode': 'selected', 'skills': ['new-addition', 'stable-name']}
        self.record['layers'][0]['adopted'] = []
        self.seed('stable-name')
        actual_replace = api.os.replace
        calls = []
        def busy_second_receipt(source, dest):
            if (Path(dest).name == 'adoption-update.json'
                    and 'stable-name' in json.loads(Path(source).read_text())['layers'].get(str(self.user.resolve()), {})):
                calls.append(dest)
                error = OSError('injected busy handle'); error.winerror = 5
                raise error
            return actual_replace(source, dest)
        with patch.object(api.os, 'replace', side_effect=busy_second_receipt), patch.object(api.updater.time, 'sleep'):
            result = self.run_update()
        self.assertEqual(len(calls), 4)
        self.assertEqual(result['status'], 'partial', result)
        items = {x['skill']: x for x in result['layers'][0]['items']}
        self.assertEqual(items['new-addition']['status'], 'installed')
        self.assertEqual(items['stable-name']['status'], 'failed')
        self.assertTrue(items['stable-name']['installation_written'])
        before = self.snapshot(self.user)
        self.assertEqual(self.run_update()['status'], 'complete')
        self.assertEqual(self.snapshot(self.user), before)

    def test_backup_copy_failure_reports_no_target_write_and_resumes(self):
        self.record['selection'] = {'mode': 'selected', 'skills': ['stable-name']}
        self.record['layers'][0]['adopted'] = ['stable-name']
        self.seed('stable-name')
        before = self.snapshot(self.user)
        actual_copy = api.copy_tree
        def fail_backup(source, dest, **kwargs):
            if 'backups' in Path(dest).parts:
                raise OSError('injected backup I/O failure')
            return actual_copy(source, dest, **kwargs)
        with patch.object(api, 'copy_tree', side_effect=fail_backup):
            result = self.run_update()
        self.assertEqual(result['status'], 'partial', result)
        item = result['layers'][0]['items'][0]
        self.assertEqual(item['status'], 'failed')
        self.assertFalse(item['installation_written'])
        self.assertEqual(self.snapshot(self.user), before)
        self.assertEqual(self.run_update()['status'], 'complete')


if __name__=='__main__': unittest.main()
