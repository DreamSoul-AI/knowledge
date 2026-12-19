import importlib.util,sys,unittest,tempfile,json,copy
from pathlib import Path
import xml.etree.ElementTree as E
P=Path(__file__).resolve().parents[2]/'skills/personal-log/scripts/plan-alignment.py'
s=importlib.util.spec_from_file_location('plan',P);m=importlib.util.module_from_spec(s);sys.modules['plan']=m;s.loader.exec_module(m)
def snap(rev,done='true',note='original'):
 return m.Snapshot(rev,E.fromstring(f'<root><h1>TODO</h1><h2>12/19/2026</h2><checkbox id="task" done="false">work</checkbox><h1>对齐</h1><p>handwritten</p><checkbox id="a" done="{done}"><b>{note}</b><a href="https://example.org">link</a></checkbox><h1>12/2026</h1><h2>12/19/2026</h2><p>TODO</p><checkbox id="old" done="true">old</checkbox></root>'))
class Tests(unittest.TestCase):
 def test_same_day_transition_and_hand_edit(self):
  a,b=snap(1,'false'),snap(2);self.assertEqual(m.select(b,a,'12/19/2026',set())[0],{'a':'same_day_unchecked_to_checked'});self.assertFalse(m.select(snap(2,note='hand edit'),a,'12/19/2026',set())[0])
 def test_move_preview_is_pure_and_retry_idempotent(self):
  a=snap(2);before=E.tostring(a.root);root,moved,already,stale=m.preview(a,snap(3),'12/19/2026',{'a':'explicit_today'});self.assertEqual(moved,['a']);self.assertEqual(before,E.tostring(a.root));self.assertIn(b'handwritten',E.tostring(root));self.assertIn(b'https://example.org',E.tostring(root));self.assertEqual(m.preview(a,m.Snapshot(4,root),'12/19/2026',{'a':'explicit_today'})[2],['a'])
 def test_concurrent_manual_change_retained(self):
  a=snap(2);b=snap(3,note='manual');root,moved,_,stale=m.preview(a,b,'12/19/2026',{'a':'explicit_today'});self.assertEqual(moved,[]);self.assertEqual(stale,['a']);self.assertEqual(E.tostring(root),E.tostring(b.root))
 def test_wrong_day_and_revision_fail(self):
  with self.assertRaises(ValueError):m.select(snap(1),None,'12/20/2026',set())
  with self.assertRaises(ValueError):m.preview(snap(3),snap(2),'12/19/2026',{'a':'explicit_today'})
 def test_user_document_and_identity_isolation(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'synthetic.json';p.write_text(json.dumps({'ok':True,'identity':'user','data':{'document':{'document_id':'synthetic-a','revision_id':1,'content':'<h1>TODO</h1>'}}}));self.assertEqual(m.load_snapshot(p,'synthetic-a').revision,1)
   with self.assertRaises(ValueError):m.load_snapshot(p,'synthetic-b')
 def test_distribution_has_no_personal_identifiers(self):
  root=P.parents[1]
  for p in root.rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:
    text=p.read_text(encoding='utf8');self.assertNotIn('diaoenmao',text);self.assertNotIn('刁恩茂',text);self.assertNotIn('tree/diaoenmao',text);self.assertNotIn('按北京时间',text)
if __name__=='__main__':unittest.main()
