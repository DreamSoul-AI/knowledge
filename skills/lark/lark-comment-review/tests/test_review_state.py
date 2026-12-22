import copy
import importlib.util
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("state",Path(__file__).resolve().parents[1]/"scripts/review_state.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def reply(rid="r",text="question",author="human"):
    return dict(reply_id=rid,user_id=author,update_time=1,content={"elements":[{"text_run":{"text":text},"type":"text_run"}]})
def card():
    return dict(comment_id="c",quote="quote",is_solved=False,is_whole=False,reply_list={"replies":[reply()]})
def page(rows,cursor="",more=False,next_cursor=""):
    return dict(request_cursor=cursor,response=dict(ok=True,identity="user",data=dict(file_token="doc",file_type="docx",comment_id="c",items=rows,has_more=more,page_token=next_cursor)))
class Tests(unittest.TestCase):
    def setUp(self):
        self.c=card();self.draft="Codex 回复：answer"
        self.base=dict(fingerprint=m.fingerprint(self.c),reply_ids=["r"])
    def decide(self,c=None,**kw):
        return m.decide(c or self.c,self.draft,"me",self.base,complete=kw.pop("complete",True),**kw)["status"]
    def test_ready(self):self.assertEqual(self.decide(),"draft_ready")
    def test_root_edit(self):
        c=copy.deepcopy(self.c);c["reply_list"]["replies"][0]["content"]["elements"][0]["text_run"]["text"]="new question"
        self.assertEqual(self.decide(c),"review_changed_context")
    def test_new_reply(self):
        c=copy.deepcopy(self.c);c["reply_list"]["replies"].append(reply("r2"))
        self.assertEqual(self.decide(c),"review_changed_context")
    def test_document_revision(self):self.assertEqual(self.decide(document_revision=2),"review_changed_context")
    def test_long_pages(self):
        pages=[page([reply(str(i))],str(i-1) if i else "",i<119,str(i)) for i in range(120)]
        out=m.merge_pages(pages);self.assertEqual(len(out["items"]),120);self.assertTrue(out["complete"])
    def test_overlap(self):
        out=m.merge_pages([page([reply()],more=True,next_cursor="a"),page([reply(),reply("b")],"a")])
        self.assertEqual(len(out["items"]),2)
    def test_missing_tail(self):
        with self.assertRaises(m.IncompleteRead):m.merge_pages([page([reply()],more=True,next_cursor="a")])
    def test_cursor_loop(self):
        with self.assertRaises(m.IncompleteRead):m.merge_pages([page([],more=True,next_cursor="a"),page([],"a",True,"a")])
    def test_scope_changed(self):
        p=page([],"a");p["response"]["data"]["file_token"]="other"
        with self.assertRaises(m.IncompleteRead):m.merge_pages([page([],more=True,next_cursor="a"),p])
    def test_page_conflict(self):
        with self.assertRaises(m.IncompleteRead):m.merge_pages([page([reply()],more=True,next_cursor="a"),page([reply(text="edited")],"a")])
    def test_failed_page(self):
        p=page([]);p["response"]["ok"]=False
        with self.assertRaises(m.IncompleteRead):m.merge_pages([p])
    def test_unknown_committed(self):
        c=copy.deepcopy(self.c);c["reply_list"]["replies"].append(reply("new",self.draft,"me"))
        self.assertEqual(self.decide(c,write_unknown=True),"recovered_present")
    def test_unknown_absent(self):self.assertEqual(self.decide(write_unknown=True),"hold_unknown_write")
    def test_unknown_incomplete(self):self.assertEqual(self.decide(write_unknown=True,complete=False),"hold_incomplete")
    def test_other_author(self):
        c=copy.deepcopy(self.c);c["reply_list"]["replies"].append(reply("new",self.draft,"someone"))
        self.assertEqual(self.decide(c,write_unknown=True),"hold_unknown_write")
    def test_duplicate_matches(self):
        c=copy.deepcopy(self.c);c["reply_list"]["replies"] += [reply("a",self.draft,"me"),reply("b",self.draft,"me")]
        self.assertEqual(self.decide(c,write_unknown=True),"hold_duplicate_matches")
    def test_already_present(self):
        self.c["reply_list"]["replies"][0]=reply("r",self.draft,"me")
        self.assertEqual(self.decide(),"already_present")
    def test_closed(self):
        self.c["is_solved"]=True
        self.assertEqual(self.decide(),"not_replyable")
if __name__=="__main__":unittest.main()
