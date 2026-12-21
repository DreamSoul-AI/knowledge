import copy
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
spec = importlib.util.spec_from_file_location("prepare_sources", Path(__file__).resolve().parents[1] / "scripts" / "prepare_sources.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def config(channel="im", **fields):
    return dict(channel=channel, account_id="fixture-account", object_id=channel,
                since="2026-12-20T00:00:00Z", until="2026-12-21T00:00:00Z",
                scope_basis="fixture:explicit object and time authorization", authorized=True, **fields)


def record(oid="delivery", **fields):
    row = dict(id="msg-1", sender_id="fixture-sender", source_ref="fixture:message-1",
               created_at="2026-12-20T01:00:00Z", modified_at="2026-12-20T02:00:00Z",
               signal="explicit_assignment", responsibility_basis="fixture:assigned reviewer owns delivery",
               obligation=dict(matter_id="matter", obligation_id=oid, revision=1,
                               identity_basis="fixture:explicit shared deliverable ID", title="deliver",
                               remaining="deliver revised draft", completed=False, disposition="ai"))
    row.update(fields)
    return row


def page(records, channel="im", **fields):
    row = dict({"from": 0, "to": 1, "observed_at": "2026-12-20T03:00:00Z", "complete": True,
                "has_more": False, "components": list(m.CHANNELS[channel][1]), "records": records})
    row.update(fields)
    return row


def data(records=None):
    c = config()
    return dict(schema="todo-message-snapshots/v1", now="2026-12-20T03:00:01Z",
                configured_sources=[c], reads={m.source_id(c): {"pages": [page(records or [record()])]}})


class MessageCoverage(unittest.TestCase):
    def test_four_sources_are_separate_and_missing_read_is_gap(self):
        d=data();d["configured_sources"] += [config(c) for c in ("work_message", "document_comment", "notification")]
        r=m.prepare(d)
        self.assertEqual(len(r["coverage"]),4)
        self.assertEqual([x["channel"] for x in r["coverage"]],["im","work_message","document_comment","notification"])
        self.assertEqual(sum(x["status"]=="gap" for x in r["coverage"]),3)

    def test_source_metadata_survives_empty_increment(self):
        d=data();a=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=a["next_state"]
        d["reads"][sid]["pages"]=[page([],**{"from":1,"to":1})]
        b=m.prepare(d);self.assertEqual(a["message_records"],b["message_records"])
        self.assertEqual(b["message_records"][0]["sender_id"],"fixture-sender")

    def test_share_is_not_obligation(self):
        r=m.prepare(data([record(obligation=None,exclusion_basis="fixture:only shares a document")]))
        self.assertFalse(r["candidates"]);self.assertTrue(r["coverage_complete"])

    def test_missing_reply_page_does_not_advance(self):
        d=data();sid=m.source_id(d["configured_sources"][0]);d["reads"][sid]["pages"][0]["components"]=["messages"]
        r=m.prepare(d);self.assertEqual(r["coverage"][0]["cursor"],0);self.assertFalse(r["message_records"])

    def test_notification_is_only_locator(self):
        c=config("notification");d=data();d["configured_sources"]=[c]
        d["reads"]={m.source_id(c):{"pages":[page([record(obligation=None,exclusion_basis="locator only")],"notification")]}}
        r=m.prepare(d);self.assertIn("unresolved",r["coverage"][0]["gap"])
        row=d["reads"][m.source_id(c)]["pages"][0]["records"][0];row["resolved_original_ref"]="fixture:original"
        r=m.prepare(d);self.assertTrue(r["coverage_complete"]);self.assertFalse(r["candidates"])
        row["obligation"]=record()["obligation"];self.assertFalse(m.prepare(d)["coverage_complete"])

    def test_transposted_explicit_identity_merges_and_retains_both_refs(self):
        d=data();c=config("work_message");d["configured_sources"].append(c)
        d["reads"][m.source_id(c)]={"pages":[page([record(id="comment-1",source_ref="fixture:repost")],"work_message")]}
        r=m.prepare(d);self.assertEqual(len(r["candidates"]),1);self.assertEqual(len(r["candidates"][0]["sources"]),2)

    def test_edit_with_new_revision_updates_same_identity(self):
        d=data();a=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=a["next_state"]
        row=record();row["obligation"].update(revision=2,remaining="updated current deliverable")
        d["reads"][sid]["pages"]=[page([row],**{"from":1,"to":2})]
        r=m.prepare(d);self.assertEqual(r["candidates"][0]["outstanding"],["updated current deliverable"])

    def test_same_message_cannot_remap_live_obligation(self):
        d=data();first=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=first["next_state"]
        replacement=record("replacement");replacement["obligation"]["revision"]=2
        d["reads"][sid]["pages"]=[page([replacement],**{"from":1,"to":2})]
        r=m.prepare(d)
        self.assertFalse(r["coverage_complete"])
        self.assertEqual(r["coverage"][0]["gap"],"record_identity_remap_requires_withdrawal")
        self.assertEqual(r["coverage"][0]["cursor"],1)
        self.assertEqual(r["candidates"],first["candidates"])
        self.assertEqual(r["message_records"],first["message_records"])

    def test_withdraw_then_remap_same_message_in_one_page(self):
        d=data();first=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=first["next_state"]
        withdrawal=record();withdrawal["obligation"].update(revision=2,withdrawn=True,withdrawal_basis="fixture:replace old deliverable")
        d["reads"][sid]["pages"]=[page([withdrawal,record("replacement")],**{"from":1,"to":2})]
        r=m.prepare(d)
        self.assertTrue(r["coverage_complete"])
        self.assertEqual([x["obligation_id"] for x in r["candidates"]],["replacement"])
        self.assertEqual(r["suppressed"][0]["reason"],"obligation_withdrawn")

    def test_withdraw_committed_before_later_identity_change(self):
        d=data();first=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=first["next_state"]
        withdrawal=record();withdrawal["obligation"].update(revision=2,withdrawn=True,withdrawal_basis="fixture:explicit cancellation")
        d["reads"][sid]["pages"]=[page([withdrawal],**{"from":1,"to":2})]
        second=m.prepare(d);d["state"]=second["next_state"]
        d["reads"][sid]["pages"]=[page([record("replacement")],**{"from":2,"to":3})]
        r=m.prepare(d)
        self.assertTrue(r["coverage_complete"])
        self.assertEqual([x["obligation_id"] for x in r["candidates"]],["replacement"])

    def test_failed_withdrawal_page_cannot_enable_later_remap(self):
        d=data();first=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=first["next_state"]
        withdrawal=record();withdrawal["obligation"].update(revision=2,withdrawn=True,withdrawal_basis="fixture:explicit replacement")
        invalid=record("invalid");invalid["obligation"]["revision"]=-1
        d["reads"][sid]["pages"]=[page([withdrawal,record("replacement"),invalid],**{"from":1,"to":2})]
        failed=m.prepare(d)
        self.assertEqual(failed["coverage"][0]["cursor"],1)
        d["state"]=failed["next_state"]
        d["reads"][sid]["pages"]=[page([record("replacement")],**{"from":1,"to":2})]
        r=m.prepare(d)
        self.assertEqual(r["coverage"][0]["gap"],"record_identity_remap_requires_withdrawal")
        self.assertEqual(r["candidates"],first["candidates"])

    def test_multiple_deliverables_initially_extracted_can_be_updated(self):
        d=data([record("first"),record("second")]);first=m.prepare(d)
        self.assertEqual(len(first["candidates"]),2)
        sid=m.source_id(d["configured_sources"][0]);d["state"]=first["next_state"]
        changed=record("second");changed["obligation"].update(revision=2,remaining="revised second deliverable")
        d["reads"][sid]["pages"]=[page([changed],**{"from":1,"to":2})]
        r=m.prepare(d)
        self.assertTrue(r["coverage_complete"])
        self.assertEqual(len(r["candidates"]),2)

    def test_failed_page_preserves_cursor_and_candidate(self):
        d=data();a=m.prepare(d);sid=m.source_id(d["configured_sources"][0]);d["state"]=a["next_state"]
        d["reads"][sid]["pages"]=[page([],**{"from":1,"to":2,"error":"access_denied"})]
        r=m.prepare(d);self.assertEqual(r["coverage"][0]["cursor"],1);self.assertEqual(len(r["candidates"]),1)

    def test_deleted_or_inaccessible_is_not_completion(self):
        for status in ("deleted","inaccessible"):
            r=m.prepare(data([record(status=status)]));self.assertFalse(r["coverage_complete"]);self.assertFalse(r["candidates"])

    def test_explicit_withdrawal_and_completed_reply_remain_distinct(self):
        row=record(status="deleted");row["obligation"].update(withdrawn=True,withdrawal_basis="fixture:obligation cancelled")
        r=m.prepare(data([row]));self.assertEqual(r["suppressed"][0]["reason"],"obligation_withdrawn")
        row=record(reply_to="msg-0");row["obligation"].update(completed=True)
        r=m.prepare(data([row]));self.assertEqual(r["suppressed"][0]["reason"],"obligation_completed")

    def test_changed_account_does_not_reuse_old_checkpoint(self):
        d=data();a=m.prepare(d);d["state"]=a["next_state"];d["configured_sources"][0]["account_id"]="other-account"
        r=m.prepare(d);self.assertFalse(r["candidates"]);self.assertFalse(r["message_records"])
        self.assertEqual(r["coverage"][0]["cursor"],0)

    def test_revocation_removes_metadata_and_candidate(self):
        d=data();a=m.prepare(d);d["state"]=a["next_state"];d["configured_sources"][0]["authorized"]=False
        r=m.prepare(d);self.assertFalse(r["candidates"]);self.assertFalse(r["message_records"])

    def test_unconfigured_reads_not_ingested(self):
        d=data();d["reads"]["unconfigured"]={"pages":[page([record("other")])]}
        r=m.prepare(d);self.assertEqual(r["ignored_unconfigured_read_count"],1);self.assertEqual(len(r["candidates"]),1)

    def test_second_page_gap_does_not_publish_uncommitted_metadata(self):
        d=data();sid=m.source_id(d["configured_sources"][0]);d["reads"][sid]["pages"][0]["has_more"]=True
        d["reads"][sid]["pages"].append(page([record(id="not-committed")],**{"from":8,"to":9}))
        r=m.prepare(d);self.assertEqual(r["coverage"][0]["cursor"],1)
        self.assertEqual([x["id"] for x in r["message_records"]],["msg-1"])

    def test_failed_item_validation_does_not_commit_metadata(self):
        row=record();row["obligation"]["revision"]=-1
        r=m.prepare(data([row]));self.assertFalse(r["message_records"]);self.assertEqual(r["coverage"][0]["cursor"],0)

    def test_failed_equal_cursor_page_never_commits_metadata(self):
        for changes in ({"to":0},{"to":0,"observed_at":"2026-12-25T00:00:00Z"}):
            d=data();sid=m.source_id(d["configured_sources"][0]);d["reads"][sid]["pages"][0].update(changes)
            r=m.prepare(d);self.assertFalse(r["message_records"]);self.assertEqual(r["coverage"][0]["committed_pages"],0)


if __name__=="__main__":
    unittest.main()
