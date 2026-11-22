"""Read-only checks; never prints database credentials or marks data reviewed."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check-db',action='store_true');parser.add_argument('--check-model',action='store_true');args=parser.parse_args()
    result={'python':sys.version.split()[0],'modules':{name:importlib.util.find_spec(name) is not None for name in ['fastapi','sqlalchemy','pymysql','torch','transformers','sentencepiece','sklearn','rouge_score']}}
    data=ROOT/'data/phase4/pilot/annotations.jsonl'
    if data.exists():
        rows=[json.loads(x) for x in data.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
        result['pilot']={'samples':len(rows),'reviewed':sum(a.get('review_status')=='human_reviewed' and bool(str(a.get('reviewed_by') or '').strip()) for a in rows)}
    if args.check_db:
        try:
            from backend.core.database import engine
            from sqlalchemy import text
            from scripts.migrate_phase4_summary import migrate
            with engine.connect() as connection:connection.execute(text('SELECT 1'))
            result['database']={'connected':True,'migration':migrate(engine,False)}
        except Exception as exc:result['database']={'connected':False,'error_type':type(exc).__name__}
    if args.check_model:
        try:
            from backend.services.summary_service import get_vit5_summarizer
            model=get_vit5_summarizer();result['model']={'loaded':True,'name':model.config.model_name,'revision':model.config.revision}
        except Exception as exc:result['model']={'loaded':False,'error_type':type(exc).__name__}
    print(json.dumps(result,ensure_ascii=False,indent=2))
