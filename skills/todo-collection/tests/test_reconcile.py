import unittest,importlib.util,copy
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'scripts/reconcile.py';spec=importlib.util.spec_from_file_location('reconcile',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def item(oid,done=False,kind='ai',record='r'):
 return dict(matter_id='matter',obligation_id=oid,record_id=record,revision=1,source_ref='fixture:'+record,identity_basis='explicit shared id',title=oid,remaining='decision' if kind=='human' else 'deliver',completed=done,disposition=kind,progress='recording watched')
def page(items,**kw):return dict({'from':0,'to':1,'observed_at':'2026-12-20T00:00:00Z','complete':True,'has_more':False,'components':['body','comments','replies'],'items':items},**kw)
def data(items):return {'schema':'todo-collection/v1','now':'2026-12-20T00:00:01Z','sources':[{'id':'s','kind':'message','authorized':True,'pages':[page(items)]}],'hub':[]}
class T(unittest.TestCase):
 def test_decision_and_separate_delivery(self):
  x=m.reconcile(data([item('interview',kind='human'),item('communication')]));self.assertEqual(len(x['candidates']),2);self.assertEqual(x['candidates'][0]['disposition'],'human');self.assertFalse(x['candidates'][0]['executable'])
 def test_duplicate_two_sources_preserve_evidence(self):
  d=data([item('same')]);d['sources'].append({'id':'other','kind':'meeting','authorized':True,'pages':[dict(page([item('same',record='r2')]),components=['actions'])]});r=m.reconcile(d);self.assertEqual(len(r['candidates']),1);self.assertEqual(len(r['candidates'][0]['sources']),2)
 def test_existing_complete_suppresses_even_unchanged(self):
  d=data([item('x')]);first=m.reconcile(d);d['state']=first['next_state'];d['sources'][0]['pages']=[dict(page([]),**{'from':1,'to':1})];d['hub']=[dict(matter_id='matter',obligation_id='x',task_id='t',status='completed')];r=m.reconcile(d);self.assertFalse(r['candidates']);self.assertEqual(r['suppressed'][0]['reason'],'existing_completed')
 def test_gap_does_not_advance_page(self):
  d=data([item('x')]);d['sources'][0]['pages'][0]['components']=['body'];r=m.reconcile(d);self.assertEqual(r['coverage'][0]['status'],'gap');self.assertEqual(r['coverage'][0]['cursor'],0)
 def test_replay_stable_candidate_id(self):
  d=data([item('x')]);a=m.reconcile(d);d['state']=a['next_state'];d['sources'][0]['pages']=[dict(page([]),**{'from':1,'to':1})];b=m.reconcile(d);self.assertEqual(a['candidates'][0]['candidate_id'],b['candidates'][0]['candidate_id'])
 def test_failure_on_second_page_keeps_first_cursor(self):
  d=data([item('x')]);d['sources'][0]['pages'][0]['has_more']=True;d['sources'][0]['pages'].append(dict(page([]),**{'from':3,'to':4}));r=m.reconcile(d);self.assertEqual(r['coverage'][0]['cursor'],1);self.assertEqual(r['coverage'][0]['status'],'gap')
 def test_conflicting_revision_not_committed(self):
  d=data([item('x')]);a=m.reconcile(d);d['state']=a['next_state'];v=item('x');v['remaining']='changed';d['sources'][0]['pages']=[dict(page([v]),**{'from':1,'to':2})];r=m.reconcile(d);self.assertEqual(r['coverage'][0]['cursor'],1);self.assertIn('same_revision_changed',r['coverage'][0]['gap'])
 def test_conflicting_sources_require_review(self):
  d=data([item('x',done=True)]);d['sources'].append({'id':'other','kind':'meeting','authorized':True,'pages':[dict(page([item('x',record='other')]),components=['actions'])]});r=m.reconcile(d);self.assertTrue(r['candidates'][0]['completion_conflict']);self.assertEqual(r['candidates'][0]['disposition'],'review')
 def test_no_authorization_no_cursor(self):
  d=data([item('x')]);d['sources'][0]['authorized']=False;r=m.reconcile(d);self.assertFalse(r['candidates']);self.assertEqual(r['coverage'][0]['cursor'],0)
 def test_incomplete_pagination_is_gap(self):
  d=data([item('x')]);d['sources'][0]['pages'][0]['has_more']=True;r=m.reconcile(d);self.assertFalse(r['coverage_complete']);self.assertEqual(r['coverage'][0]['gap'],'pagination_not_finished')
 def test_revoke_hides_cache_and_reauthorization_requires_full_read(self):
  d=data([item('secret')]);a=m.reconcile(d);d['state']=a['next_state'];d['sources'][0]['authorized']=False;d['sources'][0]['pages']=[];b=m.reconcile(d);self.assertNotIn('fixture:r',str(b));self.assertFalse(b['candidates']);self.assertNotIn('s',b['next_state']['cursors']);d['state']=b['next_state'];d['sources'][0]['authorized']=True;d['sources'][0]['pages']=[dict(page([]),**{'from':1,'to':1})];c=m.reconcile(d);self.assertEqual(c['coverage'][0]['gap'],'cursor_gap')
 def test_revoked_one_source_keeps_only_authorized_other(self):
  d=data([item('secret')]);d['sources'].append({'id':'other','kind':'meeting','authorized':True,'pages':[dict(page([item('secret',record='safe')]),components=['actions'])]});a=m.reconcile(d);d['state']=a['next_state'];d['sources'][0]['authorized']=False;d['sources'][0]['pages']=[];d['sources'][1]['pages']=[dict(page([]),**{'from':1,'to':1,'components':['actions']})];b=m.reconcile(d);self.assertNotIn('fixture:r',str(b));self.assertIn('fixture:safe',str(b));self.assertEqual(len(b['candidates']),1)
if __name__=='__main__':unittest.main()
