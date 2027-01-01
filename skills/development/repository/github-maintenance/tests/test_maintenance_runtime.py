"""Portable runtime regression tests; fake mutation backends only."""
import json,os,subprocess,sys,tempfile,time,unittest
from datetime import datetime,timezone
from pathlib import Path
SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS));import maintenance_runtime as m

def item(**extra):
 x=dict(scope='scope-a',repo='Example/Repo',kind='pr',identity='2',version='a'*40,evidence_complete=True,checks_passed=True,reviews_satisfied=True,scope_accepted=True,authorized=True,target='dev',expected_target_version='b'*40)
 x.update(extra);return x
class Backend:
 offline_fixture=True
 def __init__(self):self.writes=0;self.done=False;self.raise_after=False;self.confirm=True
 def observe(self,i,op):return dict(confirmed=self.done and self.confirm,version=i['version'],target='dev',intent_signature=m.intent_signature(item(),op))
 def mutate(self,i,op):
  self.writes+=1;self.done=True
  if self.raise_after:raise TimeoutError('already merged acknowledgement lost')
  return {'ok':True}
class RuntimeTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
 def test_destination_change_never_reuses_success_for_other_target(self):
  b=Backend();j=m.OfflineMutationJournal(self.p/'journal.json','scope-a')
  self.assertEqual(j.execute(item(),'merge',b)['state'],'confirmed')
  try:changed=j.execute(item(target='main'),'merge',b)
  except ValueError:return
  self.assertNotEqual(changed['state'],'confirmed','dev success cannot authorize/confirm main merge')
 def test_schema_validator_typeerror_is_not_secondary_crash(self):
  result=m.read_request(lambda:[None],lambda v:all(row['id'] for row in v),sleep=lambda _:None)
  self.assertFalse(result['ok']);self.assertEqual(result['error']['kind'],'invalid_response')
 def test_same_target_new_baseline_or_parameters_do_not_reuse_confirmation(self):
  for delta in [{'expected_target_version':'c'*40},{'parameters':{'new_name':'main'}}]:
   b=Backend();j=m.OfflineMutationJournal(self.p/('j'+str(len(list(self.p.iterdir())))+'.json'),'scope-a')
   self.assertEqual(j.execute(item(),'merge',b)['state'],'confirmed')
   changed=j.execute(item(**delta),'merge',b)
   self.assertNotEqual(changed['state'],'confirmed');self.assertEqual(b.writes,1)
 def test_superseded_pr_does_not_authorize_merge(self):
  b=Backend();j=m.OfflineMutationJournal(self.p/'superseded.json','scope-a')
  r=j.execute(item(superseded_verified=True,checks_passed=False,reviews_satisfied=False,scope_accepted=False),'merge',b)
  self.assertNotEqual(r['state'],'confirmed');self.assertEqual(b.writes,0)
 def test_unknown_operation_never_mutates(self):
  b=Backend();j=m.OfflineMutationJournal(self.p/'unknown-op.json','scope-a')
  try:r=j.execute(item(),'delete-all',b)
  except ValueError:return
  self.assertEqual(b.writes,0);self.assertNotEqual(r['state'],'confirmed')
 def test_merge_missing_target_identity_is_not_authorized(self):
  b=Backend();j=m.OfflineMutationJournal(self.p/'missing-target.json','scope-a')
  x=item();x.pop('target');x.pop('expected_target_version')
  try:r=j.execute(x,'merge',b)
  except ValueError:return
  self.assertEqual(b.writes,0);self.assertNotEqual(r['state'],'confirmed')
 def test_bad_error_headers_do_not_trigger_secondary_crash(self):
  result=m.read_request(lambda:{'error':'HTTP 500','http_status':500,'headers':None},sleep=lambda _:None)
  self.assertFalse(result['ok'])
 def test_scope_rejects_previous_journal(self):
  b=Backend();m.OfflineMutationJournal(self.p/'j.json','scope-a').execute(item(),'merge',b)
  with self.assertRaises(ValueError):m.OfflineMutationJournal(self.p/'j.json','scope-b').execute(item(scope='scope-b'),'merge',b)
  self.assertEqual(b.writes,1)
 def test_unknown_then_stale_readback_does_not_repeat_write(self):
  b=Backend();b.raise_after=True;b.confirm=False;j=m.OfflineMutationJournal(self.p/'j.json','scope-a')
  self.assertEqual(j.execute(item(),'merge',b)['state'],'unknown')
  for _ in range(3):self.assertNotEqual(j.execute(item(),'merge',b)['state'],'confirmed')
  self.assertEqual(b.writes,1)
 def test_already_merged_error_text_is_not_terminal_proof(self):
  b=Backend();b.raise_after=True;b.confirm=False
  r=m.OfflineMutationJournal(self.p/'j.json','scope-a').execute(item(superseded_verified=True),'close',b)
  self.assertEqual(r['state'],'unknown')
 def test_success_ack_lost_is_confirmed_once_by_exact_readback(self):
  b=Backend();b.raise_after=True;j=m.OfflineMutationJournal(self.p/'j.json','scope-a')
  self.assertEqual(j.execute(item(),'merge',b)['state'],'confirmed')
  self.assertEqual(j.execute(item(),'merge',b)['state'],'confirmed');self.assertEqual(b.writes,1)
 def test_auth_and_environment_errors_are_not_retried(self):
  for error in ['HTTP 403 forbidden','socket access forbidden','HTTP 401 Bad credentials']:
   calls=[];r=m.read_request(lambda:(calls.append(1)or {'error':error}),sleep=lambda _:None)
   self.assertFalse(r['ok']);self.assertEqual(len(calls),1)
 def test_transient_read_retries_are_bounded(self):
  calls=[];r=m.read_request(lambda:(calls.append(1)or {'error':'HTTP 429 rate limit'}),max_attempts=3,sleep=lambda _:None)
  self.assertFalse(r['ok']);self.assertEqual(len(calls),3)
 def test_preflight_observer_timeout_is_typed_and_never_writes(self):
  class Broken(Backend):
   def observe(self,i,op):raise subprocess.TimeoutExpired('fake-read',.01)
  b=Broken();j=m.OfflineMutationJournal(self.p/'observe-pre.json','scope-a')
  result=j.execute(item(),'merge',b)
  self.assertIn(result['state'],['unknown','unverified','read_failed']);self.assertEqual(b.writes,0)
 def test_postflight_observer_error_preserves_unknown_without_resend(self):
  class Broken(Backend):
   def observe(self,i,op):
    if self.done:raise OSError('readback network interrupted')
    return super().observe(i,op)
  b=Broken();j=m.OfflineMutationJournal(self.p/'observe-post.json','scope-a')
  result=j.execute(item(),'merge',b);self.assertEqual(result['state'],'unknown')
  again=j.execute(item(),'merge',b);self.assertEqual(again['state'],'unknown');self.assertEqual(b.writes,1)
 def test_busy_save_preserves_concurrent_writer(self):
  t=self.p/'s.json';t.write_text('before')
  def collision(source,target):
   Path(target).write_text('other writer');e=PermissionError('busy');e.winerror=5;raise e
  with self.assertRaises(m.ConcurrentChange):m.safe_save(t,{'new':1},replace=collision,sleep=lambda _:None)
  self.assertEqual(t.read_text(),'other writer');self.assertEqual(list(self.p.glob('*.pending')),[])
 def test_cursor_offset_partial_and_late_window(self):
  old={'scope':'s','cursors':{'r':{'issues':'2027-01-01T03:00:00Z','status':'2027-01-01T03:00:00Z'}}}
  cats={'r':{'issues':{'complete':True,'observed_until':'2027-01-01T05:00:00Z','late_updates':['changed']},'status':{'complete':True,'observed_until':'2027-01-01T04:00:00Z'}}}
  r=m.advance_cursors(old,'s','2027-01-01T12:00:00+08:00',cats,now=datetime(2027,1,1,5,tzinfo=timezone.utc))
  self.assertEqual(r['cursors']['r']['issues'],old['cursors']['r']['issues']);self.assertEqual(r['cursors']['r']['status'],'2027-01-01T12:00:00+08:00')
  with self.assertRaises(ValueError):m.advance_cursors(old,'s','2027-01-01T06:00:00Z',cats,now=datetime(2027,1,1,5,tzinfo=timezone.utc))
 def test_permanent_save_busy_is_bounded_and_keeps_old_then_recovers(self):
  target=self.p/'busy.json';target.write_text('old');calls=[]
  def busy(source,dest):
   calls.append(1);e=PermissionError('busy');e.winerror=5;raise e
  with self.assertRaises(PermissionError):m.safe_save(target,{'new':1},replace=busy,max_attempts=3,sleep=lambda _:None)
  self.assertEqual(len(calls),3);self.assertEqual(target.read_text(),'old');self.assertEqual(list(self.p.glob('*.pending')),[])
  m.safe_save(target,{'new':1});self.assertEqual(json.loads(target.read_text()),{'new':1})
 def test_one_repo_failure_does_not_reset_or_hold_other_complete_category(self):
  old={'scope':'s','cursors':{'bad':{'issues':'2027-01-01T03:00:00Z'},'good':{'status':'2027-01-01T03:00:00Z'}}}
  cats={'bad':{'issues':{'complete':False}},'good':{'status':{'complete':True,'observed_until':'2027-01-01T04:00:00Z'}}}
  r=m.advance_cursors(old,'s','2027-01-01T04:00:00Z',cats,now=datetime(2027,1,1,5,tzinfo=timezone.utc))
  self.assertEqual(r['cursors']['bad']['issues'],'2027-01-01T03:00:00Z');self.assertEqual(r['cursors']['good']['status'],'2027-01-01T04:00:00Z')
 def test_cursor_missing_watermark_is_explicit_schema_error_not_keyerror(self):
  old={'scope':'s','cursors':{'r':{'issues':'2027-01-01T03:00:00Z'}}}
  with self.assertRaises(ValueError):
   m.advance_cursors(old,'s','2027-01-01T04:00:00Z',{'r':{'issues':{'complete':True}}},now=datetime(2027,1,1,5,tzinfo=timezone.utc))
  self.assertEqual(old['cursors']['r']['issues'],'2027-01-01T03:00:00Z')
 def test_branch_protection_or_open_pr_dependency_never_writes(self):
  for extra in [{'protected':True},{'open_pr_dependency':True}]:
   x=item(kind='branch',identity='codex/test',exact_head_received=True,dependencies_clear=True,recovery_verified=True,**extra)
   b=Backend();j=m.OfflineMutationJournal(self.p/('protected'+str(len(list(self.p.iterdir())))+'.json'),'scope-a')
   r=j.execute(x,'delete',b);self.assertEqual(b.writes,0);self.assertNotEqual(r['state'],'confirmed')
 def test_current_source_head_advanced_never_writes(self):
  class Advanced(Backend):
   def observe(self,i,op):
    r=super().observe(i,op);r['version']='c'*40;return r
  b=Advanced();r=m.OfflineMutationJournal(self.p/'advanced.json','scope-a').execute(item(),'merge',b)
  self.assertEqual(b.writes,0);self.assertEqual(r['state'],'stale')
 def test_pause_and_new_head_never_write(self):
  for flags in [{'paused':True},{'unique_work':True}]:
   b=Backend();r=m.OfflineMutationJournal(self.p/(str(len(flags))+str(list(flags))+'.json'),'scope-a').execute(item(**flags),'merge',b);self.assertEqual(b.writes,0)
 def test_hard_crash_after_fake_remote_success_resumes_by_read_only(self):
  journal=self.p/'crash.json';done=self.p/'remote-done'
  x=item()
  code="""import sys,json,os
from pathlib import Path
sys.path.insert(0,sys.argv[1]);import maintenance_runtime as m
x=json.loads(sys.argv[4])
class B:
 offline_fixture=True
 def observe(self,i,op):return {'confirmed':False,'version':i['version'],'intent_signature':m.intent_signature(i,op)}
 def mutate(self,i,op):Path(sys.argv[3]).write_text('remote succeeded');os._exit(73)
m.OfflineMutationJournal(sys.argv[2],'scope-a').execute(x,'merge',B())
"""
  q=subprocess.run([sys.executable,'-I','-c',code,str(SCRIPTS),str(journal),str(done),json.dumps(x)],capture_output=True,text=True)
  self.assertEqual(q.returncode,73,q.stderr);self.assertTrue(done.exists())
  b=Backend();b.done=True
  r=m.OfflineMutationJournal(journal,'scope-a').execute(x,'merge',b)
  self.assertEqual(r['state'],'confirmed');self.assertEqual(b.writes,0)
 def test_real_process_lock_excludes_other_process_then_releases(self):
  lock=self.p/'run.lock';ready=self.p/'ready';release=self.p/'release'
  code="import sys,time;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from maintenance_runtime import run_lock\nwith run_lock(sys.argv[2]):\n Path(sys.argv[3]).write_text('ready')\n while not Path(sys.argv[4]).exists():time.sleep(.02)"
  env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');a=subprocess.Popen([sys.executable,'-I','-c',code,str(SCRIPTS),str(lock),str(ready),str(release)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  self.addCleanup(lambda:a.kill()if a.poll()is None else None)
  deadline=time.monotonic()+5
  while not ready.exists()and time.monotonic()<deadline:time.sleep(.02)
  self.assertTrue(ready.exists())
  check="import sys;sys.path.insert(0,sys.argv[1]);from maintenance_runtime import run_lock,RunBusy\ntry:\n with run_lock(sys.argv[2]):pass\nexcept RunBusy:sys.exit(23)"
  q=subprocess.run([sys.executable,'-I','-c',check,str(SCRIPTS),str(lock)],env=env,capture_output=True,text=True)
  self.assertEqual(q.returncode,23,q.stderr);release.write_text('release');a.communicate(timeout=5)
  q=subprocess.run([sys.executable,'-I','-c',check,str(SCRIPTS),str(lock)],env=env,capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr)

 def test_coverage_is_dynamic_and_rejects_duplicates(self):
  rows=[{'key':'r#1','state':'preserved','reason':'active','evidence':'fixture'}]
  self.assertFalse(m.coverage({'r#1','r#2'},rows)['complete'])
  self.assertTrue(m.coverage({'r#1'},rows)['complete'])
  with self.assertRaises(ValueError):m.coverage({'r#1'},rows+rows)
 def test_non_fixture_backend_cannot_enable_mutation(self):
  b=Backend();b.offline_fixture=False
  with self.assertRaises(ValueError):m.OfflineMutationJournal(self.p/'j.json','scope-a').execute(item(),'merge',b)
  self.assertEqual(b.writes,0)
 def test_structured_rate_limit_and_retry_after_budget(self):
  for response,kind in [({'error':'denied','http_status':403,'headers':{}},'authorization'),({'error':'wait','http_status':403,'headers':{'X-RateLimit-Remaining':'0'}},'rate_limited')]:
   result=m.read_request(lambda:response,max_attempts=1)
   self.assertEqual(result['error']['kind'],kind)
  delays=[]
  result=m.read_request(lambda:{'error':'wait','http_status':429,'headers':{'Retry-After':'10'}},sleep=delays.append)
  self.assertEqual(result['attempts'],1);self.assertTrue(result['error']['retry_deferred']);self.assertEqual(delays,[])
 def test_actual_subprocess_timeout_is_typed_and_bounded(self):
  calls=[]
  def timeout():calls.append(1);raise subprocess.TimeoutExpired(['fake-read'],1)
  result=m.read_request(timeout,sleep=lambda _:None)
  self.assertEqual(len(calls),3);self.assertEqual(result['error']['kind'],'transient_read')
 def test_replace_ack_loss_uses_exact_readback(self):
  path=self.p/'saved.json'
  def lost(source,target):os.replace(source,target);raise OSError('lost acknowledgement')
  result=m.safe_save(path,{'ok':True},replace=lost)
  self.assertEqual(result['status'],'saved_after_readback');self.assertEqual(json.loads(path.read_text()),{'ok':True})
 def test_cursor_scope_and_regression_reject_without_mutation(self):
  previous={'scope':'s','cursors':{'r':{'status':'2027-01-02T00:00:00Z'}}}
  with self.assertRaises(ValueError):m.advance_cursors(previous,'other','2027-01-02T00:00:00Z',{})
  with self.assertRaises(ValueError):m.advance_cursors(previous,'s','2027-01-01T00:00:00Z',{'r':{'status':{'complete':True,'observed_until':'2027-01-01T00:00:00Z'}}})
  self.assertEqual(previous['cursors']['r']['status'],'2027-01-02T00:00:00Z')
 def test_explicit_exclusion_overrides_eligibility(self):
  b=Backend();r=m.OfflineMutationJournal(self.p/'excluded.json','scope-a').execute(item(),'merge',b,excluded_repos=['Example/Repo'])
  self.assertEqual(r['state'],'preserved');self.assertEqual(b.writes,0)

if __name__=='__main__':unittest.main(verbosity=2)
