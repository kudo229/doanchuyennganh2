"""ROUGE with Vietnamese Unicode tokens; reviewed references required by default."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.nlp_summary.split_protocol import validate_supervised_manifest

class VietnameseTokenizer:
    def tokenize(self,text):
        return re.findall(r'\w+',unicodedata.normalize('NFC',text).casefold(),re.UNICODE)

def evaluate(run_dir,data_dir,field,allow_draft=False,scope='pilot'):
    from rouge_score import rouge_scorer
    read=lambda file:[json.loads(line) for line in file.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    meta=json.loads((run_dir/'run.json').read_text(encoding='utf-8-sig'))
    input_file=data_dir/'dialogues.jsonl'
    if meta.get('input_sha256')!=hashlib.sha256(input_file.read_bytes()).hexdigest():raise ValueError('Prediction input hash differs from current dialogue data')
    manifest=json.loads((data_dir/'manifest.json').read_text(encoding='utf-8-sig'))
    annotations=read(data_dir/'annotations.jsonl');ann={a['sample_id']:a for a in annotations}
    if len(ann)!=len(annotations):raise ValueError('Duplicate annotation IDs')
    predictions=read(run_dir/'results.jsonl')
    if not predictions or len({r['sample_id'] for r in predictions})!=len(predictions):raise ValueError('Empty/duplicate prediction IDs')
    formal=manifest.get('purpose')=='supervised_group_split'
    if formal:
        if scope not in ('validation','test') or allow_draft:raise ValueError('Formal data requires --scope validation/test and reviewed labels')
        mapping=validate_supervised_manifest(manifest,read(input_file))
        target={sid for sid,e in mapping.items() if e['role']==scope}
        selected=[r for r in predictions if r['sample_id'] in target]
        if {r['sample_id'] for r in selected}!=target:raise ValueError('Predictions do not cover the whole declared split')
        predictions=selected
        training=meta.get('classifier_training')
        if scope=='test' and training:
            heldout_groups={mapping[sid]['group_id'] for sid in target}
            if training.get('draft_trained',True) or heldout_groups & set(training.get('train_group_ids',[])+training.get('dev_group_ids',[])):
                raise ValueError('Classifier is draft-trained or test groups participated in model development')
    elif scope!='pilot' or manifest.get('purpose')!='pilot_development':
        raise ValueError('Pilot data cannot be relabelled as final test')
    scorer=rouge_scorer.RougeScorer(['rouge1','rouge2','rougeL'],use_stemmer=False,tokenizer=VietnameseTokenizer())
    rows=[];draft=[]
    for result in predictions:
        if result.get('status')!='success':raise ValueError('Run has failed predictions')
        reference=ann.get(result['sample_id'])
        if not reference:raise ValueError('Missing reference '+result['sample_id'])
        if reference.get('review_status')!='human_reviewed' or not str(reference.get('reviewed_by') or '').strip():
            draft.append(result['sample_id'])
            if not allow_draft:raise ValueError('References are not human reviewed; no academic score is produced. Pending: '+result['sample_id'])
        value=result.get(field)
        if not isinstance(value,str) or not value.strip():raise ValueError('Requested output field is absent/empty: '+field)
        scores=scorer.score(reference['reference_summary'],value)
        rows.append({'sample_id':result['sample_id'],'syllables':len(VietnameseTokenizer().tokenize(value)),
            'scores':{name:dict(precision=s.precision,recall=s.recall,f1=s.fmeasure) for name,s in scores.items()}})
    return {'scope':'pilot_diagnostic' if manifest.get('purpose')=='pilot_development' else 'declared_dataset_evaluation',
        'final_test_claim':formal and scope=='test','declared_split':scope,'field':field,'draft_references':draft,'samples':len(rows),
        'tokenization':'NFC/casefold Unicode syllables and numbers; no English stemming',
        'mean_f1':{name:sum(r['scores'][name]['f1'] for r in rows)/len(rows) for name in ('rouge1','rouge2','rougeL')},
        'human_factuality_metrics':'NOT_MEASURED: require separate human judgements of decisions, assignee, task, deadline and unsupported facts',
        'length_matched_comparison':False,'reference_sha256':hashlib.sha256((data_dir/'annotations.jsonl').read_bytes()).hexdigest(),
        'notice':'Never substitute display_summary for generated_summary and label it as generative model quality. ROUGE does not verify factual correctness.',
        'per_sample':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',required=True,type=Path)
    p.add_argument('--data-dir',required=True,type=Path);p.add_argument('--field',required=True,choices=('summary','generated_summary','display_summary'))
    p.add_argument('--output',required=True,type=Path);p.add_argument('--allow-draft-diagnostic',action='store_true')
    p.add_argument('--scope',choices=('pilot','validation','test'),default='pilot');args=p.parse_args()
    try:
        result=evaluate(args.run_dir,args.data_dir,args.field,args.allow_draft_diagnostic,args.scope)
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print('Evaluation written:',args.output)
    except (ValueError,OSError,KeyError) as exc:print('Evaluation refused:',exc,file=sys.stderr);sys.exit(1)
