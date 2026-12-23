import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("system_fixture", Path(__file__).with_name("test_prepare_sources.py"))
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)


def system(**updates):
    result = f.record(sender_id=None, sender_status="unknown", message_type="system",
                      status="available", obligation=None, exclusion_basis="native system event; no personal duty")
    result.update(updates)
    return result


class UnknownSystemSenderTests(unittest.TestCase):
    def test_known_existing_record_unchanged(self):
        result = f.m.prepare(f.data())
        self.assertTrue(result["coverage_complete"])
        self.assertEqual(len(result["candidates"]), 1)

    def test_unknown_system_retains_null_and_no_obligation(self):
        result = f.m.prepare(f.data([system()]))
        self.assertTrue(result["coverage_complete"])
        self.assertEqual(result["candidates"], [])
        row = result["message_records"][0]
        self.assertIsNone(row["sender_id"])
        self.assertEqual(row["sender_status"], "unknown")
        self.assertEqual(row["message_type"], "system")
        self.assertEqual(row["id"], "msg-1")

    def test_obligation_or_ordinary_message_cannot_use_unknown(self):
        for updates in ({"obligation": f.record()["obligation"]}, {"message_type": "text"},
                        {"sender_id": "unknown"}, {"sender_id": ""},
                        {"status": "inaccessible"}, {"status": "deleted"}):
            with self.subTest(updates=updates):
                result = f.m.prepare(f.data([system(**updates)]))
                self.assertFalse(result["coverage_complete"])
                self.assertEqual(result["message_records"], [])
                self.assertEqual(result["candidates"], [])

    def test_missing_identity_time_or_exclusion_stays_gap(self):
        for field in ("id", "source_ref", "created_at", "modified_at", "exclusion_basis", "sender_id", "obligation"):
            with self.subTest(field=field):
                row = system()
                row.pop(field)
                result = f.m.prepare(f.data([row]))
                self.assertFalse(result["coverage_complete"])
                self.assertEqual(result["message_records"], [])

    def test_non_im_channel_cannot_use_exception(self):
        value = f.data([system()])
        old = value["configured_sources"][0]
        read = value["reads"].pop(f.m.source_id(old))
        old["channel"] = "work_message"
        read["pages"][0]["components"] = list(f.m.CHANNELS["work_message"][1])
        value["reads"][f.m.source_id(old)] = read
        self.assertFalse(f.m.prepare(value)["coverage_complete"])

    def test_unknown_author_does_not_mean_unknown_availability(self):
        self.assertFalse(f.m.prepare(f.data([system(status="unknown")]))["coverage_complete"])
        self.assertFalse(f.m.prepare(f.data([f.record(sender_id=None)]))["coverage_complete"])

    def test_empty_increment_preserves_metadata_and_state(self):
        value = f.data([system()])
        before = f.m.prepare(value)
        value["state"] = copy.deepcopy(before["next_state"])
        value["reads"][f.m.source_id(value["configured_sources"][0])]["pages"] = [f.page([], **{"from": 1, "to": 1})]
        after = f.m.prepare(value)
        self.assertEqual(before["next_state"], after["next_state"])
        self.assertEqual(before["message_records"], after["message_records"])

    def test_failed_page_does_not_commit_prior_system_record(self):
        invalid = f.record()
        invalid.pop("created_at")
        result = f.m.prepare(f.data([system(), invalid]))
        self.assertFalse(result["coverage_complete"])
        self.assertEqual(result["message_records"], [])
        self.assertEqual(result["candidates"], [])


if __name__ == "__main__":
    unittest.main()
