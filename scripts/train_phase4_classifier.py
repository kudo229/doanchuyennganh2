"""Train on pilot or explicit reviewed group split; never score test while training."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from backend.nlp_summary.training_data import load_training_rows,split_development_groups,read_jsonl
from backend.nlp_summary.split_protocol import validate_supervised_manifest
from backend.nlp_summary.sentence_classifier import SentenceClassifier,LABELS,TOKEN_PATTERN,normalize,predict_rules


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir',type=Path,default=ROOT/'data/phase4/pilot')
    p.add_argument('--output-dir',type=Path,default=ROOT/'experiments/phase4/classifiers')
    p.add_argument('--allow-draft-pilot',action='store_true')
    p.add_argument('--seed',type=int,default=42)
    args=p.parse_args(argv)
    manifest=json.loads((args.data_dir/'manifest.json').read_text(encoding='utf-8-sig'))
    formal=manifest.get('purpose')=='supervised_group_split'
    if formal:
        if args.allow_draft_pilot: raise ValueError('Draft flag is not allowed for formal reviewed training')
        mapping=validate_supervised_manifest(manifest,read_jsonl(args.data_dir/'dialogues.jsonl'))
        allowed={sid for sid,e in mapping.items() if e['role'] in ('train','validation')}
    else:
        if manifest.get('purpose')!='pilot_development' or manifest.get('final_test_eligible') is not False:
            raise ValueError('Unknown data protocol')
        entries=manifest.get('samples',[])
        mapping={x['sample_id']:x for x in entries}
        if len(mapping)!=len(entries): raise ValueError('Duplicate manifest IDs')
        allowed=set(mapping)
    records,draft=load_training_rows(args.data_dir/'dialogues.jsonl',args.data_dir/'annotations.jsonl',args.allow_draft_pilot,sample_ids=allowed)
    if set(r['sample_id'] for r in records)!=allowed or any(mapping[r['sample_id']]['group_id']!=r['group_id'] for r in records):
        raise ValueError('Manifest/input mismatch')
    if formal:
        train=[r for r in records if mapping[r['sample_id']]['role']=='train']
        dev=[r for r in records if mapping[r['sample_id']]['role']=='validation']
        if not train or not dev or set(r['label'] for r in train)!=set(LABELS):raise ValueError('Train must contain all four labels and validation must not be empty')
    else:
        if any(e.get('role')!='pilot_development' for e in mapping.values()):raise ValueError('Invalid pilot role')
        train,dev=split_development_groups(records,args.seed)
    import sklearn
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import classification_report,confusion_matrix
    vectorizer=TfidfVectorizer(lowercase=False,token_pattern=TOKEN_PATTERN,ngram_range=(1,2),
                               sublinear_tf=True,norm='l2',max_features=10000)
    x=vectorizer.fit_transform([normalize(r['text']) for r in train])
    model=LogisticRegression(class_weight='balanced',C=1.0,solver='lbfgs',max_iter=1000,random_state=args.seed)
    model.fit(x,[r['label'] for r in train])
    if int(model.n_iter_.max())>=1000: raise RuntimeError('Classifier did not converge')
    artifact={'schema_version':'1.0','kind':'tfidf_multinomial_lr','labels':model.classes_.tolist(),
        'vocabulary':{k:int(v) for k,v in vectorizer.vocabulary_.items()},'idf':vectorizer.idf_.tolist(),
        'coef':model.coef_.tolist(),'intercept':model.intercept_.tolist(),
        'feature_config':{'token_pattern':TOKEN_PATTERN,'ngram_range':[1,2],'sublinear_tf':True,'norm':'l2','normalization':'NFC_lower'},
        'training':{'purpose':'reviewed_group_split' if formal else 'pilot_development','draft_trained':bool(draft),'draft_sample_ids':draft,
            'final_test_evaluation':False,'seed':args.seed,'sklearn_version':sklearn.__version__,
            'train_group_ids':sorted({r['group_id'] for r in train}),'dev_group_ids':sorted({r['group_id'] for r in dev}),
            'train_sample_ids':sorted({r['sample_id'] for r in train}),'dev_sample_ids':sorted({r['sample_id'] for r in dev}),
            'class_counts_train':dict(Counter(r['label'] for r in train)),
            'hyperparameters':{'C':1.0,'class_weight':'balanced','solver':'lbfgs','max_iter':1000,'max_features':10000},
            'data_sha256':{f:hashlib.sha256((args.data_dir/f).read_bytes()).hexdigest() for f in ('dialogues.jsonl','annotations.jsonl','manifest.json')}}}
    portable=SentenceClassifier(artifact)
    # Verify exported JSON inference is numerically equivalent to sklearn, including OOV text.
    import numpy as np
    probe=[r['text'] for r in records]+['zzzzzz_unknown_lexeme','CHƯA CÓ QUYẾT ĐỊNH!']
    expected=model.predict_proba(vectorizer.transform([normalize(t) for t in probe]))
    observed=np.array([[portable.predict(t)['probabilities'][label] for label in model.classes_] for t in probe])
    if not np.allclose(expected,observed,rtol=1e-10,atol=1e-12): raise RuntimeError('Portable inference parity check failed')
    truth=[r['label'] for r in dev]
    predictions=[portable.predict(r['text']) for r in dev]
    rules=[predict_rules(r['text']) for r in dev]
    evaluation={'scope':'reviewed_validation' if formal else 'exploratory_pilot_development_holdout','draft_labels':bool(draft),'not_final_test':True,
        'train_units':len(train),'dev_units':len(dev),'labels':list(LABELS),
        'tfidf_lr':classification_report(truth,[r['label'] for r in predictions],labels=LABELS,output_dict=True,zero_division=0),
        'rules':classification_report(truth,[r['label'] for r in rules],labels=LABELS,output_dict=True,zero_division=0),
        'confusion_matrix_tfidf_lr':confusion_matrix(truth,[r['label'] for r in predictions],labels=LABELS).tolist(),
        'portable_inference_matches_sklearn':True,
        'notice':'Validation only; final test is excluded from training and parameter selection.' if formal else 'Draft-label engineering diagnostics only; not scientific evidence of generalization.'}
    run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    target=args.output_dir/run_id;target.mkdir(parents=True,exist_ok=False)
    (target/'classifier.json').write_text(json.dumps(artifact,ensure_ascii=False),encoding='utf-8')
    (target/'development-metrics.json').write_text(json.dumps(evaluation,ensure_ascii=False,indent=2),encoding='utf-8')
    (target/'split.json').write_text(json.dumps(artifact['training'],ensure_ascii=False,indent=2),encoding='utf-8')
    (target/'development-predictions.jsonl').write_text('\n'.join(json.dumps({**r,'lr_prediction':lr,'rule_prediction':rule},ensure_ascii=False) for r,lr,rule in zip(dev,predictions,rules))+'\n',encoding='utf-8')
    print(json.dumps({'output':str(target),'draft_trained':bool(draft),'train_units':len(train),'dev_units':len(dev),
                      'parity_check':True,'final_test_evaluation':False},indent=2))
    return 0


if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,RuntimeError,OSError,KeyError,ImportError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr);sys.exit(1)
