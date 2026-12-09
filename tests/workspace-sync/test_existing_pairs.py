from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'skills/workspace-sync/scripts'))
import feishu_pull_queue as queue
from reconcile_existing_docx import reconcile, whole_document

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False)+'\n',encoding='utf-8')

def cloud(path,token,revision,body):
    write(path,{'ok':True,'identity':'user','data':{'document':{'document_id':token,'revision_id':revision,'content':body}}})

def digest(path):
    return sha256(path.read_bytes()).hexdigest()


class ExistingPairsTests(unittest.TestCase):
    def test_existing_pairs_repeat_and_success_baseline(self):
        with TemporaryDirectory() as folder:

            w=Path(folder)
            sources=w/'sources'
            receipts=w/'receipts'
            candidates={}
            pairs={}
            observations={}
            for key in ('same','remote','local','both','native','block','broken','absent'):
                src=w/f'{key}.md'
                src.write_text('baseline\n',encoding='utf-8')
                stamp=digest(src)
                old=f'<p>{key}</p>'
                if key=='native':
                    old='<img token="x"/>'
                proof=receipts/key/'receipt.json'
                previous=proof.with_name('remote-xml.json')
                cloud(previous,key,4,old)
                proof_record={'key':f'docx:{key}','status':'reused','local_path':src.name,'local_sha256':stamp,
                              'source_revision':4,'origin_layout':{previous.name:digest(previous)}}
                write(proof,proof_record)
                last={'status':'reused','verified_path':src.name,'local_sha256':stamp,'source_revision':4,'evidence':str(proof)}
                if key=='broken':
                    cloud(previous,key,4,'<p>tampered</p>')
                if key in ('local','both'):
                    src.write_text('changed locally\n',encoding='utf-8')
                remote=sources/f'{key}.json'
                if key!='absent':
                    cloud(remote,key,5,'<p>cloud changed</p>' if key in ('remote','both') else old)
                    observations[f'docx:{key}']=str(remote)
                candidates[f'docx:{key}']={'token':key,'type':'docx','last_result':last}
                url=f'https://workspace.feishu.cn/docx/{key}'+('#fragment' if key=='block' else '')
                pairs[f'docx:{key}']={'url':url,'local_path':src.name}
            manifest={'workspace':str(w),'receipt_root':str(receipts),'state':{'objects':candidates},'pairs':pairs,
                      'observations':observations,'closed_exceptions':{'docx:same#task-card':'owner accepted missing resource'}}
            before = {p: p.read_bytes() for p in w.rglob('*') if p.is_file()}
            first=reconcile(manifest)
            actual={r['key']:r['status'] for r in first['rows']}
            assert actual=={'docx:same':'unchanged','docx:remote':'remote_changed','docx:local':'local_changed','docx:both':'both_changed',
                            'docx:native':'needs_native_resource_verification','docx:block':'block_reference_or_unverified_pair',
                            'docx:broken':'needs_verified_baseline','docx:absent':'no_fresh_observation','docx:same#task-card':'closed_exception'},actual
            second=reconcile(dict(manifest,previous=first['next_previous']))
            assert second['new_count']==0 and first['new_count']==6
            assert all(p.read_bytes() == raw for p, raw in before.items())
            assert not whole_document('https://workspace.feishu.cn/docx/same?block_id=block', 'same')
            cloud(sources/'remote.json','remote',6,'<p>cloud changed again</p>')
            third=reconcile(dict(manifest,previous=second['next_previous']))
            assert [x['key'] for x in third['rows'] if x['new']]==['docx:remote']
            row=deepcopy(candidates['docx:same'])
            row.update(cloud_path='same',parent='root',seen_scan=2)
            state={'scan':2,'folders':{'root':{'status':'listed'}},'issues':{},'objects':{'docx:same':row}}
            queue.record(state,w,{'docx:same':'same.md'},{'key':'docx:same','scan':2,'status':'pending-verification','local_path':'same.md','evidence':'controlled failure'})
            assert state['objects']['docx:same']['last_success']['source_revision']==4
            assert state['objects']['docx:same']['last_result']['status']=='pending-verification'
            assert reconcile(manifest)['rows'][0]['status']=='unchanged'

            # Rediscovery must preserve the success even after a failed transfer.
            state['scope'] = {'root': 'root', 'prefix': '', 'exclusions': []}
            state['folders']['root']['path'] = ''
            state['folders']['root'].update(cursor=None, seen_cursors=[])
            queue.add_page(state, 'root', {'files': [{'type': 'docx', 'token': 'same', 'name': 'same'}], 'has_more': False})
            assert state['objects']['docx:same']['last_success']['source_revision'] == 4

if __name__ == '__main__':
    unittest.main()
