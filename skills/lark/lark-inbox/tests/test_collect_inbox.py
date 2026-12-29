import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("reader",Path(__file__).resolve().parents[1]/"scripts/collect_inbox.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Fake:
    def __init__(self,pages):self.pages=list(pages);self.calls=[]
    def identity(self,account):self.calls.append(["identity",account])
    def data(self,args):self.calls.append(args);r=self.pages.pop(0);return r
class Readers(unittest.TestCase):
    def test_opaque_paging(self):
        c=Fake([{"items":[1],"has_more":True,"page_token":"opaque+/="},{"items":[2],"has_more":False}]);self.assertEqual(m.paged(c,["read"]),[1,2]);self.assertEqual(c.calls[1][-1],"opaque+/=")
    def test_missing_terminal(self):
        with self.assertRaises(ValueError):m.paged(Fake([{"items":[]}]),["read"])
    def test_loop(self):
        with self.assertRaises(ValueError):m.paged(Fake([{"items":[],"has_more":True,"page_token":"x"}]*2),["read"])
    def test_old_root_new_reply(self):
        root={"message_id":"root","thread_id":"t","create_time":"1000","body":{"content":"old"}}
        reply={"message_id":"reply","root_id":"root","create_time":"2000","update_time":"3000","body":{"content":"new"}}
        c=Fake([{"items":[root],"has_more":False},{"items":[root,reply],"has_more":False}]);items,_=m.read_im({"object_ref":"chat","start_at":"1970-01-01T00:49:00+00:00"},c);self.assertEqual([x["record_id"] for x in items],["root","reply"]);self.assertNotIn("--start",c.calls[0])
    def test_edit_conflict(self):
        a={"message_id":"r","thread_id":"t","body":{"content":"old"}};b=dict(a,body={"content":"edited"})
        with self.assertRaises(ValueError):m.read_im({"object_ref":"chat"},Fake([{"items":[a],"has_more":False},{"items":[b],"has_more":False}]))
    def test_doc_unknown_version(self):
        with self.assertRaises(ValueError):m.read_document({"object_ref":"url"},Fake([{"document":{"content":"x"}}]))
    def test_doc_version(self):
        items,_=m.read_document({"object_ref":"url"},Fake([{"document":{"content":"x","document_id":"d","revision_id":7}}]));self.assertEqual(items[0]["version"],7);self.assertIsNone(items[0]["updated_at"])
    def test_failure_isolation_and_disabled(self):
        profile={"schema":"lark-inbox-profile/v1","timezone":"UTC","account_id":"user","sources":[{"id":"a","reader":"agent","kind":"mail","object_ref":"approved-mail"},{"id":"b","reader":"document","kind":"document","object_ref":"url"},{"id":"c","enabled":False}]};b=m.collect(profile,Fake([{"document":{"content":"x","document_id":"d","revision_id":1}}]));self.assertEqual([x["status"] for x in b],["failed","complete"])
    def test_wrong_identity_stops(self):
        c=Fake([])
        with patch.object(c,"identity",side_effect=ValueError("wrong user")):
            with self.assertRaises(ValueError):m.collect({"schema":"lark-inbox-profile/v1","timezone":"UTC","account_id":"user","sources":[{"id":"d","kind":"document","object_ref":"url","reader":"document"}]},c)
        self.assertEqual(c.calls,[])
    def test_comments_reuse(self):
        class M:
            @staticmethod
            def collect(scope,state,adapter,solved):return {"last_run":{"statuses":{"url":{"complete":True}}}}
            @staticmethod
            def search(state):return []
        with patch.object(m,"comment_module",return_value=M):self.assertEqual(m.read_comments({"account_id":"user"},{"object_ref":"url"},Fake([]))[0],[])
    def test_nonempty_scope_does_not_broaden(self):
        p={"schema":"lark-inbox-profile/v1","timezone":"UTC","account_id":"u","sources":[{"id":"narrow","kind":"document","reader":"document","object_ref":"url","scope":{"keyword":"limited"}}]};c=Fake([]);b=m.collect(p,c);self.assertEqual(b[0]["status"],"failed");self.assertIn("narrowing not supported",b[0]["error"]);self.assertEqual(len(c.calls),1)
    def test_naive_window_rejected(self):
        with self.assertRaises(ValueError):m.window_context([{"record_id":"x","created_at":"2026-01-01T00:00:00Z"}],{"start_at":"2026-01-01T00:00:00"})
    def test_distinct_work_runs(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            a,b=m.CLI(d),m.CLI(d);self.assertNotEqual(a.work,b.work)
    def test_scope_bound_base_cursor(self):
        source={"id":"d","kind":"document","reader":"document","object_ref":"url"}
        p={"schema":"lark-inbox-profile/v1","timezone":"UTC","account_id":"u","sources":[source]}
        old={"sources":{"d":{"scope_key":"same","cursor":{"opaque":"new+/="}}}}
        c=Fake([{"document":{"content":"x","document_id":"d","revision_id":1}}])
        b=m.collect(p,c,old,lambda p,s:"same")[0];self.assertEqual(b["base_cursor"],{"opaque":"new+/="});self.assertEqual(b["scope_key"],"same")
        c=Fake([{"document":{"content":"x","document_id":"d","revision_id":1}}])
        b=m.collect(p,c,old,lambda p,s:"different")[0];self.assertIsNone(b["base_cursor"])
    def test_revoked_no_network(self):
        p={"schema":"lark-inbox-profile/v1","timezone":"UTC","account_id":"u","sources":[{"id":"off","authorized":False}]};c=Fake([]);self.assertEqual(m.collect(p,c),[]);self.assertEqual(c.calls,[])
    def test_core_gap_cli_nonzero(self):
        import tempfile,sys,json,types
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"profile").write_text("{}");(p/"batch").write_text(json.dumps([{"status":"complete"}]))
            core=types.SimpleNamespace(ensure_distinct_paths=lambda *a:None,ingest=lambda *a:{"coverage_complete":False})
            with patch.dict(sys.modules,{"inbox":core}),patch.object(sys,"argv",["collect","--profile",str(p/"profile"),"--batches",str(p/"batch"),"--snapshot",str(p/"snap"),"--report",str(p/"report")]):self.assertEqual(m.main(),2)
    def test_actual_im_link_and_missing_gap(self):
        self.assertEqual(m.im_record({"message_id":"x","message_app_link":"https://example.invalid/message"},"")["url"],"https://example.invalid/message")
        rows,cursor=m.read_im({"object_ref":"chat"},Fake([{"items":[{"message_id":"x"}],"has_more":False}]));self.assertEqual(rows[0]["url"],"");self.assertEqual(cursor["link_gaps"],1)
if __name__=="__main__":unittest.main()
