"""Offline real-classifier demo on saved comparison inputs; no DB writes."""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.sentence_classifier import SentenceClassifier,predict_rules
from backend.nlp_summary.content_selector import select_content,SelectorConfig
from backend.nlp_summary.extractive_minutes import render_extractive_minutes
from backend.nlp_summary.textrank import summarize_textrank

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'experiments/phase4/comparison-20261121/inputs.json')
    p.add_argument('--classifier',type=Path,default=ROOT/'models/phase4-classical/classifier.json')
    p.add_argument('--output',type=Path,default=ROOT/'experiments/phase4/classical/demo-results.json')
    args=p.parse_args();model=SentenceClassifier.load(args.classifier)
    results=[]
    for sample in json.loads(args.input.read_text(encoding='utf-8')):
        units=split_segments(sample['segments'])
        for method,predict in (('trained_no_textrank',model.predict),('rules_no_textrank',predict_rules)):
            result=select_content(units,predict,lambda t:len(t.split()),sample.get('actions'),SelectorConfig(centrality_weight=0))
            results.append(dict(sample_id=sample['id'],method=method,display_summary=render_extractive_minutes(result['selected_units'],sample.get('actions')),selected_units=result['selected_units'],predictions=result['predictions'],draft_trained=model.artifact['training']['draft_trained']))
        rank=summarize_textrank(units)
        results.append(dict(sample_id=sample['id'],method='textrank_baseline',display_summary=rank['summary'],selected_units=rank['selected_units']))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS: saved',len(results),'real extractive outputs to',args.output)

if __name__=='__main__':main()
