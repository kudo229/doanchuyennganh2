"""Real HTTP/MySQL/model acceptance. Mutates ONLY an explicitly marked QA fixture."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import httpx
from sqlalchemy import create_engine,text
from sqlalchemy.engine import make_url

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base-url',default='http://127.0.0.1:8014')
    p.add_argument('--meeting-id',required=True,type=int);p.add_argument('--allow-test-mutations',action='store_true')
    p.add_argument('--output',required=True,type=Path);args=p.parse_args()
    url=make_url(os.environ['DATABASE_URL'])
    if not args.allow_test_mutations or not (url.database or '').startswith('phase4_') or url.host not in ('localhost','127.0.0.1') or urlparse(args.base_url).hostname not in ('localhost','127.0.0.1'):
        raise ValueError('Explicit loopback phase4_* test database and --allow-test-mutations required')
    engine=create_engine(url);checks=[];base=args.base_url;mid=args.meeting_id
    with engine.connect() as conn:
        title=conn.execute(text('SELECT title FROM meetings WHERE id=:id'),{'id':mid}).scalar()
        if not title or not title.startswith('QA PHẦN 4'):raise ValueError('Only QA PHẦN 4 fixture can be mutated')
        version=conn.execute(text('SELECT VERSION()')).scalar()
    def checked(ok,name):
        if not ok:raise AssertionError(name)
        checks.append(name)
    with httpx.Client(timeout=180) as client:
        call=lambda method,path,**kw:client.request(method,base+path,**kw)
        path=f'/api/meetings/{mid}'
        checked(call('GET','/api/health').status_code==200,'real_http_health')
        checked(call('POST',path+'/summarize',json={'method':'bad'}).status_code==422,'invalid_method_422')
        outputs={}
        for method in ('method_a_textrank','method_b_vit5','method_c_guided'):
            response=call('POST',path+'/summarize',json={'method':method});checked(response.status_code==200,'real_'+method)
            result=response.json();outputs[method]=result
            checked(not result['is_fallback'],'no_fallback_'+method)
            checked(bool(result['generated_summary']) if method!='method_a_textrank' else result['generated_summary'] is None,'generation_mode_'+method)
        generated=outputs['method_c_guided']['generated_summary'];run_id=outputs['method_c_guided']['run_id']
        changed='Bản sửa QA cho kiểm thử lưu trữ, không phải nhãn người duyệt.'
        checked(call('PUT',path+'/summary',json={'run_id':run_id,'edited_summary':changed}).status_code==200,'real_http_save_edit')
        reloaded=call('GET',path+'/summary').json()
        checked(reloaded['edited_summary']==changed and reloaded['generated_summary']==generated,'mysql_reload_preserves_generated')
        checked(bool(reloaded['source_units']) and bool(reloaded['decisions']),'source_snapshots_and_decisions')
        long_text='đ'*40000
        checked(call('PUT',path+'/summary',json={'run_id':run_id,'edited_summary':long_text}).status_code==200,'mysql_long_unicode_edit')
        checked(call('GET',path+'/summary').json()['edited_summary']==long_text,'mysql_long_edit_not_truncated')
        with engine.connect() as conn:
            preview=conn.execute(text('SELECT summary FROM meetings WHERE id=:id'),{'id':mid}).scalar()
            checked(len(preview.encode('utf-8'))<=60000 and 'Bản xem trước' in preview,'legacy_text_bounded_preview')
        checked(call('PUT',path+'/summary',json={'run_id':run_id,'edited_summary':changed}).status_code==200,'restore_small_qa_edit')
        with engine.begin() as conn:
            original=conn.execute(text('SELECT id, deadline_raw FROM action_items WHERE meeting_id=:id ORDER BY id LIMIT 1'),{'id':mid}).mappings().first()
            conn.execute(text('UPDATE action_items SET deadline_raw=:raw WHERE id=:id'),{'raw':'QA changed raw deadline','id':original['id']})
        try:checked(call('GET',path+'/summary').json()['is_stale'],'real_mysql_action_stale')
        finally:
            with engine.begin() as conn:conn.execute(text('UPDATE action_items SET deadline_raw=:raw WHERE id=:id'),{'raw':original['deadline_raw'],'id':original['id']})
        with engine.begin() as conn:
            segment=conn.execute(text('SELECT id,text FROM transcript_segments WHERE meeting_id=:id ORDER BY id LIMIT 1'),{'id':mid}).mappings().first()
            conn.execute(text('UPDATE transcript_segments SET text=:txt WHERE id=:id'),{'txt':'QA temporary transcript change','id':segment['id']})
        try:checked(call('GET',path+'/summary').json()['is_stale'],'real_mysql_transcript_stale')
        finally:
            with engine.begin() as conn:conn.execute(text('UPDATE transcript_segments SET text=:txt WHERE id=:id'),{'txt':segment['text'],'id':segment['id']})
        # Hold the same server-side named lock from another connection.
        key='p4:'+hashlib.sha256((url.database+':'+str(mid)).encode()).hexdigest()[:50]
        with engine.connect() as conn:
            checked(conn.execute(text('SELECT GET_LOCK(:key,0)'),{'key':key}).scalar()==1,'mysql_named_lock_acquired')
            try:checked(call('POST',path+'/summarize',json={'method':'method_a_textrank'}).status_code==409,'cross_connection_duplicate_409')
            finally:conn.execute(text('SELECT RELEASE_LOCK(:key)'),{'key':key})
        newest=call('POST',path+'/summarize',json={'method':'method_a_textrank'}).json()
        checked(call('PUT',path+'/summary',json={'run_id':run_id,'edited_summary':'old view'}).status_code==409,'outdated_edit_409')
        old=call('GET',path+f'/summary?run_id={run_id}').json()
        checked(old['edited_summary']==changed and old['generated_summary']==generated,'historical_run_preserved')
        history=call('GET',path+'/summary-runs').json()['data'];checked(len(history)>=4,'history_endpoint')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    report={'passed':True,'mysql_version':version,'model_is_real':True,'base_url':base,'qa_meeting_id':mid,
        'checks':checks,'generated_outputs':outputs,'notice':'Lifecycle verification only. Source transcript is synthetic; silent WAV does not test ASR or academic summarization quality.'}
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':True,'checks':len(checks),'mysql':version,'output':str(args.output)},ensure_ascii=False))

if __name__=='__main__':main()
