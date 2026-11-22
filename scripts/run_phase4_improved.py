"""Run guided selection + real ViT5; generated and extractive outputs stay separate."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter
import uuid

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from run_phase4_baselines import read_dialogues,package_versions,positive
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.sentence_classifier import SentenceClassifier,predict_rules
from backend.nlp_summary.content_selector import SelectorConfig,select_content
from backend.nlp_summary.grounding import display_policy
from backend.nlp_summary.vit5 import ViT5Config,ViT5Summarizer


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'data/phase4/pilot/dialogues.jsonl')
    p.add_argument('--output-dir',type=Path,default=ROOT/'experiments/phase4/guided-runs')
    choice=p.add_mutually_exclusive_group(required=True)
    choice.add_argument('--classifier-json',type=Path)
    choice.add_argument('--rules',action='store_true')
    p.add_argument('--allow-draft-model',action='store_true')
    p.add_argument('--cache-dir',type=Path)
    p.add_argument('--device',choices=('cpu','cuda'),default='cpu')
    p.add_argument('--selection-budget',type=positive,default=192)
    p.add_argument('--max-new-tokens',type=positive,default=128)
    p.add_argument('--limit',type=positive)
    p.add_argument('--allow-download',action='store_true')
    args=p.parse_args(argv)
    predictor=predict_rules; artifact=None
    if args.classifier_json:
        classifier=SentenceClassifier.load(args.classifier_json);artifact=classifier.artifact
        if artifact.get('training',{}).get('draft_trained') and not args.allow_draft_model:
            raise ValueError('Draft-trained model requires --allow-draft-model; not approved for production')
        predictor=classifier.predict
    rows=read_dialogues(args.input)
    if args.limit: rows=rows[:args.limit]
    config=SelectorConfig(token_budget=args.selection_budget);config.validate()
    model=ViT5Summarizer(ViT5Config(device=args.device,cache_dir=str(args.cache_dir) if args.cache_dir else None,
        local_files_only=not args.allow_download,max_new_tokens=args.max_new_tokens))
    if config.token_budget>model.config.max_input_tokens: raise ValueError('Selection budget must fit model input')
    model.load()
    now=datetime.now(timezone.utc);run_id=now.strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    directory=args.output_dir/run_id;directory.mkdir(parents=True,exist_ok=False)
    results=[]
    for row in rows:
        started=perf_counter()
        result={'sample_id':row['sample_id'],'group_id':row.get('group_id'),'method':'guided_vit5',
            'classifier':'tfidf_lr' if artifact else 'rules_v1',
            'data_review_status':row.get('metadata',{}).get('review_status','unknown'),
            'group_seen_in_classifier_training':bool(artifact and row.get('group_id') in artifact['training']['train_group_ids'])}
        try:
            units=split_segments(row['input']['segments'])
            selected=select_content(units,predictor,model.count_tokens,row['input'].get('actions'),config)
            generation=model.summarize(selected['units'])
            result.update(display_policy(generation['summary'],selected['units']))
            result.update({'status':'success','selected_units':selected['selected_units'],
                'predictions':selected['predictions'],'selected_token_count':selected['selected_token_count'],
                'original_token_count':model.count_tokens('\n'.join(f'{u.speaker}: {u.text}' for u in units)),
                'part3_actions_available':selected['part3_actions_available'],
                'part3_actions':row['input'].get('actions'),
                'decision_candidates':[{'unit_id':u['unit_id'],'text':u['text'],'state':'unresolved_candidate'} for u in selected['selected_units'] if u['prediction']['label']=='QUYET_DINH'],
                'generation_details':generation,'selector_limitations':selected['limitations']})
        except Exception as exc:
            result.update(status='failed',error=f'{type(exc).__name__}: {exc}')
        result['elapsed_seconds']=perf_counter()-started;results.append(result)
        print(f"{row['sample_id']}: {result['status']}",flush=True)
    run={'schema_version':'1.0','run_id':run_id,'method':'guided_vit5','created_at_utc':now.isoformat(),
        'code_sha256':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest()
                       for f in sorted((ROOT/'backend/nlp_summary').glob('*.py'))+[Path(__file__).resolve()]},
        'input_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
        'classifier_sha256':hashlib.sha256(args.classifier_json.read_bytes()).hexdigest() if artifact else None,
        'classifier_training':artifact['training'] if artifact else None,
        'selector_config':asdict(config),'vit5_config':asdict(model.config),'versions':package_versions(),
        'samples':len(results),'failures':sum(r['status']!='success' for r in results),
        'quality_evaluation_performed':False,'final_test_evaluation':False,
        'display_policy':'Always source extraction pending human review; generated draft never auto-approved',
        'notice':'Prototype only. Do not score the extractive fallback as if it were the generated ViT5 output.'}
    (directory/'run.json').write_text(json.dumps(run,ensure_ascii=False,indent=2),encoding='utf-8')
    (directory/'results.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in results)+'\n',encoding='utf-8')
    report=['# Thử phương pháp C: chọn nội dung + ViT5','','Thử kỹ thuật trên dữ liệu pilot, chưa kết luận chất lượng. Bản sinh và bản trích xuất được tách riêng; mọi kết quả vẫn cần người kiểm tra.','']
    for r in results:
        report += [f"## {r['sample_id']}",'']
        if r['status']!='success': report += [r['error'],''];continue
        report += [f"Nhóm đã tham gia train classifier: {r['group_seen_in_classifier_training']}. Token đầu vào {r['original_token_count']} → {r['selected_token_count']}.",'',
            '**Bản trích có nguồn, chờ kiểm tra:**',r['display_summary'],'',
            '**ViT5 sinh, chưa duyệt:**',r['generated_summary'],'',
            'Cờ kiểm tra bề mặt: '+json.dumps(r['grounding_check'],ensure_ascii=False),'',
            'Nguồn được chọn: '+', '.join(str(u['segment_id']) for u in r['selected_units']),'']
    (directory/'report.md').write_text('\n'.join(report),encoding='utf-8')
    print('Output:',directory)
    return int(run['failures']>0)


if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,RuntimeError,OSError,KeyError,ImportError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr);sys.exit(1)
