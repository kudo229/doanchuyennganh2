"""Compare classical sentence classifiers on train/dev groups, never final test.

Draft pilot runs require explicit opt-in and cannot certify summary quality.
"""
import argparse, json, hashlib, sys, uuid, csv
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.nlp_summary.training_data import read_jsonl,load_training_rows,split_development_groups
from backend.nlp_summary.split_protocol import validate_supervised_manifest
from backend.nlp_summary.sentence_classifier import SentenceClassifier,LABELS,TOKEN_PATTERN,normalize,predict_rules

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir',type=Path,default=ROOT/'data/phase4/pilot')
    p.add_argument('--output-dir',type=Path,default=ROOT/'experiments/phase4/classical')
    p.add_argument('--allow-draft-pilot',action='store_true')
    p.add_argument('--seed',type=int,default=42)
    args=p.parse_args(argv)
    manifest=json.loads((args.data_dir/'manifest.json').read_text(encoding='utf-8-sig'))
    formal=manifest.get('purpose')=='supervised_group_split'
    if formal:
        if args.allow_draft_pilot:raise ValueError('Formal training cannot opt into draft labels')
        mapping=validate_supervised_manifest(manifest,read_jsonl(args.data_dir/'dialogues.jsonl'))
        allowed={sid for sid,e in mapping.items() if e['role'] in ('train','validation')}
    else:
        if manifest.get('purpose')!='pilot_development' or manifest.get('final_test_eligible') is not False:
            raise ValueError('Unknown data protocol')
        entries=manifest['samples'];mapping={e['sample_id']:e for e in entries}
        if len(entries)!=len(mapping) or any(e.get('role')!='pilot_development' for e in entries):raise ValueError('Invalid pilot manifest')
        allowed=set(mapping)
    records,draft=load_training_rows(args.data_dir/'dialogues.jsonl',args.data_dir/'annotations.jsonl',args.allow_draft_pilot,sample_ids=allowed)
    if {r['sample_id'] for r in records}!=allowed or any(mapping[r['sample_id']]['group_id']!=r['group_id'] for r in records):raise ValueError('Manifest/input mismatch')
    if formal:
        train=[r for r in records if mapping[r['sample_id']]['role']=='train']
        dev=[r for r in records if mapping[r['sample_id']]['role']=='validation']
    else:train,dev=split_development_groups(records,args.seed)
    if not train or not dev or set(r['label'] for r in train)!=set(LABELS):raise ValueError('Missing training labels or empty validation')
    if {r['group_id'] for r in train}&{r['group_id'] for r in dev}:raise ValueError('Group leakage')
    # Exact normalized text in different groups would also leak across this split.
    if {normalize(r['text']) for r in train}&{normalize(r['text']) for r in dev}:raise ValueError('Exact text leakage; group related dialogues together')
    import numpy as np, sklearn
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import classification_report,confusion_matrix,accuracy_score
    import warnings
    from sklearn.exceptions import ConvergenceWarning
    warnings.filterwarnings('error',category=ConvergenceWarning)
    out=args.output_dir/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    truth=[r['label'] for r in dev];reports={};predictions={};artifacts={}
    def evaluate(name,pred):
        report=classification_report(truth,pred,labels=LABELS,output_dict=True,zero_division=0)
        reports[name]={'macro_f1':report['macro avg']['f1-score'],'accuracy':accuracy_score(truth,pred),
                       'classification_report':report,'confusion_matrix':confusion_matrix(truth,pred,labels=LABELS).tolist()}
        predictions[name]=list(pred)
    dummy=DummyClassifier(strategy='most_frequent').fit(np.zeros((len(train),1)),[r['label'] for r in train])
    evaluate('dummy',dummy.predict(np.zeros((len(dev),1))))
    evaluate('rules',[predict_rules(r['text'])['label'] for r in dev])
    training={'purpose':'reviewed_group_split' if formal else 'pilot_development','draft_trained':bool(draft),
              'draft_sample_ids':draft,'final_test_evaluation':False,'seed':args.seed,'sklearn_version':sklearn.__version__,
              'train_group_ids':sorted({r['group_id'] for r in train}),'dev_group_ids':sorted({r['group_id'] for r in dev}),
              'train_sample_ids':sorted({r['sample_id'] for r in train}),'dev_sample_ids':sorted({r['sample_id'] for r in dev}),
              'class_counts_train':dict(Counter(r['label'] for r in train)),
              'class_counts_dev':dict(Counter(truth)),
              'data_sha256':{f:hashlib.sha256((args.data_dir/f).read_bytes()).hexdigest() for f in ('dialogues.jsonl','annotations.jsonl','manifest.json')}}
    for grams in (1,2):
        vectorizer=TfidfVectorizer(lowercase=False,token_pattern=TOKEN_PATTERN,ngram_range=(1,grams),sublinear_tf=True,norm='l2',max_features=10000)
        x=vectorizer.fit_transform([normalize(r['text']) for r in train]);xd=vectorizer.transform([normalize(r['text']) for r in dev])
        families={'nb':MultinomialNB(alpha=1.0),'lr':LogisticRegression(C=1,class_weight='balanced',max_iter=2000,random_state=args.seed),
                  'svm':LinearSVC(C=1,class_weight='balanced',max_iter=5000,random_state=args.seed)}
        for family,model in families.items():
            model.fit(x,[r['label'] for r in train]);name=f'{family}_ngram{grams}'
            coef=model.feature_log_prob_ if family=='nb' else model.coef_
            intercept=model.class_log_prior_ if family=='nb' else model.intercept_
            artifact={'schema_version':'1.0','kind':{'nb':'tfidf_multinomial_nb','lr':'tfidf_multinomial_lr','svm':'tfidf_linear_svm'}[family],
              'labels':model.classes_.tolist(),'vocabulary':{k:int(v) for k,v in vectorizer.vocabulary_.items()},'idf':vectorizer.idf_.tolist(),
              'coef':coef.tolist(),'intercept':intercept.tolist(),
              'feature_config':{'token_pattern':TOKEN_PATTERN,'ngram_range':[1,grams],'sublinear_tf':True,'norm':'l2','normalization':'NFC_lower'},
              'training':{**training,'candidate':name,'hyperparameters':model.get_params()}}
            portable=SentenceClassifier(artifact)
            probe=[r['text'] for r in records]+['zzzz_unknown_lexeme','CHƯA ĐỔI HẠN 22/11!']
            pp=[portable.predict(t) for t in probe];xp=vectorizer.transform([normalize(t) for t in probe])
            if [r['label'] for r in pp]!=model.predict(xp).tolist():raise RuntimeError('Export prediction parity failed: '+name)
            if family!='svm' and not np.allclose([[r['probabilities'][l] for l in model.classes_] for r in pp],model.predict_proba(xp),rtol=1e-9,atol=1e-11):raise RuntimeError('Export probability parity failed')
            if family=='svm' and not np.allclose([[r['decision_scores'][l] for l in model.classes_] for r in pp],model.decision_function(xp)):raise RuntimeError('Export margin parity failed')
            evaluate(name,[portable.predict(r['text'])['label'] for r in dev])
            reports[name]['portable_parity_passed']=True
            (out/(name+'.json')).write_text(json.dumps(artifact,ensure_ascii=False),encoding='utf-8');artifacts[name]=artifact
    winner=max(artifacts,key=lambda n:(reports[n]['macro_f1'],-len(artifacts[n]['vocabulary']),n))
    (out/'classifier.json').write_text(json.dumps(artifacts[winner],ensure_ascii=False),encoding='utf-8')
    metadata={'scope':'reviewed_validation' if formal else 'draft_pilot_diagnostic','draft_labels':bool(draft),'not_final_test':True,
        'train_units':len(train),'dev_units':len(dev),'labels':list(LABELS),'learned_winner':winner,
        'rules_outperform_learned':reports['rules']['macro_f1']>reports[winner]['macro_f1'],
        'training':training,'results':reports,'notice':'Pilot draft scores do not establish real-world summary quality.'}
    (out/'comparison.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'predictions.jsonl').write_text('\n'.join(json.dumps({**r,'predictions':{n:predictions[n][i] for n in predictions}},ensure_ascii=False) for i,r in enumerate(dev))+'\n',encoding='utf-8')
    with (out/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['method','macro_f1','accuracy','scope'])
        for name,r in reports.items():writer.writerow([name,r['macro_f1'],r['accuracy'],metadata['scope']])
    print(json.dumps({'output':str(out),'learned_winner':winner,'draft_labels':bool(draft),'train_units':len(train),'dev_units':len(dev),'rules_outperform_learned':metadata['rules_outperform_learned']},indent=2))
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,RuntimeError,OSError,KeyError) as exc:print('ERROR:',exc,file=sys.stderr);sys.exit(1)
