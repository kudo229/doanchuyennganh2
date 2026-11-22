"""Add only process_jobs/evaluation_runs; --apply required to mutate DB."""
from pathlib import Path
import sys,argparse,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from sqlalchemy import inspect
from backend.core.database import engine
import backend.models
from backend.models.processing import ProcessJob,EvaluationRun

def migrate(bind,apply=False):
    before=set(inspect(bind).get_table_names())
    tables=[ProcessJob.__table__,EvaluationRun.__table__]
    missing=[t.name for t in tables if t.name not in before]
    if apply:
        for table in tables:table.create(bind,checkfirst=True)
    return {'applied':apply,'tables_to_create':missing,'scope':'process_jobs and evaluation_runs only'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');a=p.parse_args()
    print(json.dumps(migrate(engine,a.apply),indent=2))
