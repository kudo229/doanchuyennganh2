"""Strict pilot-v1 alignment and group-level development split."""
import json
from pathlib import Path
import random
from .preprocessing import split_segments
from .sentence_classifier import LABELS


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def load_training_rows(dialogues_path,annotations_path,allow_draft=False,sample_ids=None):
    dialogues=read_jsonl(dialogues_path); annotations=read_jsonl(annotations_path)
    ids=[d.get('sample_id') for d in dialogues]; aids=[a.get('sample_id') for a in annotations]
    if len(ids)!=len(set(ids)) or len(aids)!=len(set(aids)) or set(ids)!=set(aids):
        raise ValueError('Missing/duplicate input or annotation IDs')
    ann={a['sample_id']:a for a in annotations}; rows=[]; draft_samples=[]
    for d in dialogues:
        if sample_ids is not None and d['sample_id'] not in sample_ids:
            continue
        a=ann[d['sample_id']]
        if d.get('schema_version')!='1.0' or a.get('schema_version')!='1.0' or not d.get('group_id'):
            raise ValueError('Expected v1 records with group_id')
        reviewed=a.get('review_status')=='human_reviewed' and bool(a.get('reviewed_by'))
        if not reviewed:
            if not allow_draft: raise ValueError('Unreviewed annotations; explicit --allow-draft-pilot required for engineering smoke only')
            draft_samples.append(d['sample_id'])
        units=split_segments(d['input']['segments'])
        source={u.segment_id:u for u in units}
        if len(source)!=len(units):
            raise ValueError('Multi-sentence segment needs sentence-level reannotation; cannot copy segment labels')
        labels=a.get('units',[])
        if len(labels)!=len(units) or len({x['segment_id'] for x in labels})!=len(labels):
            raise ValueError('Annotation coverage/duplicate segment mismatch')
        for gold in labels:
            u=source.get(gold['segment_id'])
            if u is None or u.text!=gold.get('text') or gold.get('label') not in LABELS:
                raise ValueError('Source text or label mismatch')
            rows.append({'sample_id':d['sample_id'],'group_id':d['group_id'],
                         'unit_id':u.unit_id,'segment_id':u.segment_id,'text':u.text,'label':gold['label']})
    if not rows: raise ValueError('No training rows')
    return rows,draft_samples


def split_development_groups(rows,seed=42):
    groups=sorted({r['group_id'] for r in rows})
    if len(groups)<5: raise ValueError('Need at least five groups for pilot train/development split')
    random.Random(seed).shuffle(groups)
    heldout=set(groups[:max(1,len(groups)//5)])
    train=[r for r in rows if r['group_id'] not in heldout]
    dev=[r for r in rows if r['group_id'] in heldout]
    if set(r['label'] for r in train)!=set(LABELS): raise ValueError('Training split lacks one of four labels')
    return train,dev
