import copy
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location("source_list", Path(__file__).parents[1] / "scripts/resolve_source_list.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SourceListTests(unittest.TestCase):
    def config(self):
        return {"schema": "todo-source-list/v1", "sources": [{"id": "tasks", "kind": "base", "enabled": True, "aliases": ["My Tasks"], "locator": {"url": "<private-source-url>"}, "access_mode": "metadata_only", "scope_basis": "explicit metadata inspection only"}], "references": [" my   tasks "]}

    def test_explicit_alias_only(self):
        r = MODULE.resolve(self.config())
        self.assertEqual(r["decisions"][0]["status"], "resolved")
        self.assertEqual(r["selected_sources"][0]["access_mode"], "metadata_only")
        self.assertFalse(r["executable"])
        self.assertFalse(r["fetch_performed"])

    def test_disabled_not_promoted(self):
        c = self.config(); c["sources"][0]["enabled"] = False
        self.assertEqual(MODULE.resolve(c)["decisions"][0]["status"], "disabled")
        self.assertEqual(MODULE.resolve(c)["selected_sources"], [])

    def test_ambiguous_including_disabled(self):
        c = self.config(); other = copy.deepcopy(c["sources"][0]); other.update(id="other", enabled=False); c["sources"].append(other)
        self.assertEqual(MODULE.resolve(c)["decisions"][0]["status"], "ambiguous")
        self.assertEqual(MODULE.resolve(c)["selected_sources"], [])

    def test_no_fuzzy_guess_or_url_expansion(self):
        c = self.config(); c["references"] = ["tasks today", "https://unconfigured.invalid/"]
        self.assertEqual([d["status"] for d in MODULE.resolve(c)["decisions"]], ["unknown", "unknown"])

    def test_index_is_locator_not_fetch(self):
        c = self.config(); c.update(index_ref="<private-index>", semantic_refs=[{"label": "current work", "source_ids": ["tasks"]}], references=["current work"])
        r = MODULE.resolve(c); self.assertEqual(r["decisions"][0]["source_ids"], ["tasks"]); self.assertFalse(r["fetch_performed"])

    def test_empty_requests_select_nothing(self):
        c = self.config(); c["references"] = []
        self.assertEqual(MODULE.resolve(c)["selected_sources"], [])

    def test_missing_scope_rejected(self):
        c = self.config(); c["sources"][0].pop("scope_basis")
        with self.assertRaisesRegex(ValueError, "missing_scope_basis"): MODULE.resolve(c)

    def test_unknown_index_target_rejected(self):
        c = self.config(); c["semantic_refs"] = [{"label": "x", "source_ids": ["missing"]}]
        with self.assertRaisesRegex(ValueError, "unknown_index_target"): MODULE.resolve(c)

    def test_duplicate_source_identity_rejected(self):
        c = self.config(); c["sources"].append(copy.deepcopy(c["sources"][0]))
        with self.assertRaisesRegex(ValueError, "invalid_or_duplicate_source_id"): MODULE.resolve(c)

    def test_alias_changes_do_not_mutate_input(self):
        c = self.config(); old = copy.deepcopy(c); MODULE.resolve(c); self.assertEqual(c, old)


if __name__ == "__main__": unittest.main()


class PersonalProfileTests(unittest.TestCase):
    def config(self):
        return {"schema": "personal-todo-collection-profile/v1", "sources": [{"id": "a", "label": "My work", "enabled": True, "adapter": "configured_reader", "reference": "<private-reference>", "scope": "explicit limited scope", "destination": "<private-destination>"}], "semantic_index": {"work": ["a"]}, "references": ["work"], "incremental": {"checkpoint": "<do-not-open>"}, "rules": {"selection": "not completion"}, "disabled_unconfigured": [{"id": "private-chat", "reason": "not configured"}]}

    def test_existing_profile_alias(self):
        r = MODULE.resolve(self.config())
        self.assertEqual(r["decisions"][0]["status"], "resolved")
        self.assertEqual(r["selected_sources"][0]["access_mode"], "metadata_only")
        self.assertFalse(r["fetch_performed"])

    def test_options_and_context_preserved(self):
        c = self.config(); r = MODULE.resolve(c)
        self.assertEqual(r["selected_sources"][0]["destination"], "<private-destination>")
        self.assertEqual(r["profile_context"]["rules"], c["rules"])
        self.assertEqual(r["profile_context"]["incremental"], c["incremental"])

    def test_no_reference_no_implicit_all(self):
        c = self.config(); c.pop("references")
        self.assertEqual(MODULE.resolve(c)["selected_sources"], [])

    def test_disabled_unconfigured_not_enabled(self):
        c = self.config(); c["references"] = ["private-chat"]
        self.assertEqual(MODULE.resolve(c)["decisions"][0]["status"], "unknown")

    def test_profile_disabled_preserved(self):
        c = self.config(); c["sources"][0]["enabled"] = False
        self.assertEqual(MODULE.resolve(c)["decisions"][0]["status"], "disabled")

    def test_missing_reference_is_error(self):
        c = self.config(); c["sources"][0].pop("reference")
        with self.assertRaisesRegex(ValueError, "missing_profile_reference"): MODULE.resolve(c)

    def test_index_not_followed_and_group_not_guessed(self):
        c = self.config(); b = copy.deepcopy(c["sources"][0]); b["id"] = "b"; c["sources"].append(b); c["semantic_index"]["work"] = ["a", "b"]
        self.assertEqual(MODULE.resolve(c)["decisions"][0]["status"], "ambiguous")

    def test_input_profile_not_modified(self):
        c = self.config(); old = copy.deepcopy(c); MODULE.resolve(c)
        self.assertEqual(c, old)


class PendingPersonalProfileTests(unittest.TestCase):
    def profile(self):
        return {"schema": "personal-todo-collection-profile/v1", "sources": [
            {"id": "ready", "enabled": True, "reference": "<configured>", "scope": "bounded"},
            {"id": "pending", "label": "Later", "enabled": False, "reference": None,
             "setup_status": "needs_configuration", "reason": "scope not chosen"}],
            "semantic_index": {"later": ["pending"]}, "references": ["ready", "later"]}

    def test_disabled_missing_reference_does_not_block_active_source(self):
        c = self.profile(); old = copy.deepcopy(c); result = MODULE.resolve(c)
        self.assertEqual([d["status"] for d in result["decisions"]], ["resolved", "disabled"])
        self.assertEqual([s["id"] for s in result["selected_sources"]], ["ready"])
        pending = MODULE.adapt_personal_profile(c)["sources"][1]
        self.assertEqual(pending["locator"], {})
        self.assertEqual(pending["setup_status"], "needs_configuration")
        self.assertEqual(pending["reason"], "scope not chosen")
        self.assertEqual(c, old); self.assertFalse(result["executable"])

    def test_enabling_pending_source_still_requires_reference(self):
        c = self.profile(); c["sources"][1]["enabled"] = True
        with self.assertRaisesRegex(ValueError, "missing_profile_reference"): MODULE.resolve(c)

    def test_disabled_pending_source_with_no_reference_key_is_preserved(self):
        c = self.profile(); c["sources"][1].pop("reference"); c["references"] = ["pending"]
        r = MODULE.resolve(c); self.assertEqual(r["decisions"][0]["status"], "disabled")
        self.assertEqual(r["selected_sources"], [])
