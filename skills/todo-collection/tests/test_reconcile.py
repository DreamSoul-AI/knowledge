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
class WithdrawalAndSelection(unittest.TestCase):
 def advance(self,d,state,items):
  d=copy.deepcopy(d);d['state']=state;cursor=state['cursors']['s']
  d['sources'][0]['pages']=[dict(page(items),**{'from':cursor,'to':cursor+1 if items else cursor})]
  return d
 def withdrawn(self,oid='x',revision=2):
  return dict(item(oid),revision=revision,withdrawn=True,withdrawal_basis='fixture:user explicitly cancelled')
 def selection(self,oid='x',**kwargs):
  return dict(matter_id='matter',obligation_id=oid,selected_today=True,selection_basis='fixture:chosen today',**kwargs)
 def test_old_checkpoint_receives_withdrawal_then_no_change_retry(self):
  d=data([item('x')]);old=m.reconcile(d)['next_state']
  update=self.advance(d,old,[self.withdrawn()]);a=m.reconcile(update)
  self.assertFalse(a['candidates']);self.assertEqual(a['suppressed'][0]['reason'],'obligation_withdrawn')
  self.assertEqual(a,m.reconcile(update))
  b=m.reconcile(self.advance(d,a['next_state'],[]));self.assertFalse(b['candidates'])
  self.assertEqual(a['next_state'],b['next_state'])
 def test_stale_revision_cannot_resurrect_tombstone(self):
  d=data([self.withdrawn()]);a=m.reconcile(d)
  b=m.reconcile(self.advance(d,a['next_state'],[item('x')]))
  self.assertFalse(b['candidates']);self.assertEqual(b['coverage'][0]['gap'],'revision_regression')
 def test_later_decision_retires_one_shared_comment_obligation_on_old_checkpoint(self):
  d=data([item('materials-review',kind='human'),item('market-trial-review',kind='human')])
  old=m.reconcile(d)['next_state']
  decision=dict(self.withdrawn('materials-review'),disposition='human',remaining='decision',
                withdrawal_basis='fixture:later confirmed meeting decision cancels materials only')
  update=self.advance(d,old,[decision]);a=m.reconcile(update)
  self.assertEqual([v['obligation_id'] for v in a['candidates']],['market-trial-review'])
  self.assertEqual(a['suppressed'][0]['reason'],'obligation_withdrawn')
  self.assertEqual(a,m.reconcile(update))
  unchanged=m.reconcile(self.advance(d,a['next_state'],[]))
  self.assertEqual(a['next_state'],unchanged['next_state'])
  stale=m.reconcile(self.advance(d,a['next_state'],[item('materials-review',kind='human')]))
  self.assertEqual(stale['coverage'][0]['gap'],'revision_regression')
  self.assertEqual([v['obligation_id'] for v in stale['candidates']],['market-trial-review'])
 def test_reopening_requires_higher_revision_and_explicit_basis(self):
  d=data([self.withdrawn()]);a=m.reconcile(d)
  b=m.reconcile(self.advance(d,a['next_state'],[dict(item('x'),revision=3)]));self.assertFalse(b['candidates'])
  c=m.reconcile(self.advance(d,a['next_state'],[dict(item('x'),revision=3,reopening_basis='fixture:new explicit obligation')]))
  self.assertEqual(len(c['candidates']),1)
 def test_withdraw_one_source_preserves_other_obligation(self):
  d=data([self.withdrawn()]);d['sources'].append(dict(id='other',kind='meeting',authorized=True,pages=[dict(page([item('x',record='other')]),components=['actions'])]))
  r=m.reconcile(d);self.assertEqual(len(r['candidates']),1);self.assertEqual(r['candidates'][0]['outstanding'],['deliver'])
 def test_failure_and_empty_page_do_not_cancel(self):
  d=data([item('x')]);a=m.reconcile(d)
  for pages in ([dict(page([]),**{'from':1,'to':1})],[dict(page([]),**{'from':1,'to':2,'error':'denied'})]):
   q=copy.deepcopy(d);q['state']=a['next_state'];q['sources'][0]['pages']=pages
   self.assertEqual(len(m.reconcile(q)['candidates']),1)
 def test_withdrawal_needs_evidence_and_is_not_completion(self):
  for v in (dict(self.withdrawn(),withdrawal_basis=''),dict(self.withdrawn(),completed=True)):
   r=m.reconcile(data([v]));self.assertFalse(r['candidates']);self.assertEqual(r['coverage'][0]['cursor'],0)
  r=m.reconcile(data([item('x',done=True)]));self.assertEqual(r['suppressed'][0]['reason'],'obligation_completed')
 def test_selection_only_is_unchecked_and_preserves_hand_edits(self):
  d=data([item('x'),item('unselected')]);d['selection']=[self.selection()]
  a=m.reconcile(d);h=a['log_handover'][0]
  self.assertFalse(h['new_item_checked']);self.assertEqual(h['existing_item_action'],'preserve_existing_progress')
  self.assertEqual(len(a['candidates']),2);self.assertEqual(len(a['next_state']['candidates']),2)
  self.assertEqual(a,m.reconcile(d))
 def test_confirmed_actual_progress_does_not_depend_on_selection_symbol(self):
  d=data([item('x')]);d['selection']=[self.selection(actual_progress_confirmed=True,progress_basis='fixture:actual delivered draft')]
  h=m.reconcile(d)['log_handover'][0];self.assertTrue(h['new_item_checked']);self.assertEqual(h['existing_item_action'],'apply_confirmed_progress')
 def test_selection_does_not_imply_destination_or_dispatch(self):
  d=data([item('x')]);d['selection']=[self.selection()];h=m.reconcile(d)['log_handover'][0]
  self.assertFalse(h['executable']);self.assertNotIn('destination',h)
 def test_bad_selection_fails_closed(self):
  for choice in (self.selection('unknown'),dict(self.selection(),selection_basis=''),self.selection(actual_progress_confirmed=True)):
   d=data([item('x')]);d['selection']=[choice]
   with self.assertRaises(ValueError):m.reconcile(d)
 def test_unselected_not_cancelled_and_cannot_select_withdrawn(self):
  d=data([item('x')]);d['selection']=[dict(self.selection(),selected_today=False)]
  self.assertEqual(len(m.reconcile(d)['candidates']),1)
  d=data([self.withdrawn()]);d['selection']=[self.selection()]
  with self.assertRaises(ValueError):m.reconcile(d)
 def test_page_validation_is_atomic_for_withdrawals(self):
  d=data([item('x')]);a=m.reconcile(d);bad=dict(item('y'),withdrawn=True)
  r=m.reconcile(self.advance(d,a['next_state'],[self.withdrawn(),bad]))
  self.assertEqual(len(r['candidates']),1);self.assertEqual(r['coverage'][0]['cursor'],1)

if __name__=='__main__':unittest.main()
