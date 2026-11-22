"""Additive migration of phase 4 tables only. Default: inspect/dry-run."""
import argparse
from pathlib import Path
import sys
from sqlalchemy import inspect,text
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.core.database import engine
from backend.models.summary import SummaryRun,SummaryRevision
import backend.models


def migrate(bind,apply=False):
    inspector=inspect(bind);tables=set(inspector.get_table_names());plan=[]
    if 'meetings' not in tables:raise RuntimeError('Initialize phase 1–3 database first; this migration does not create/alter their tables')
    if 'summary_runs' not in tables:
        plan.append('CREATE summary_runs')
        if apply:SummaryRun.__table__.create(bind,checkfirst=True)
    else:
        present={c['name'] for c in inspector.get_columns('summary_runs')}
        longtext='LONGTEXT' if bind.dialect.name in ('mysql','mariadb') else 'TEXT'
        additions={
            'requested_method':"VARCHAR(50) NOT NULL DEFAULT 'method_c_guided'",
            'effective_method':"VARCHAR(50) NOT NULL DEFAULT 'legacy_unknown'",
            'is_fallback':'BOOLEAN NOT NULL DEFAULT 0','fallback_reason':'TEXT NULL',
            'classifier_state':"VARCHAR(50) NOT NULL DEFAULT 'legacy_unvalidated'",
            'error_message':'TEXT NULL','source_units_json':longtext+' NULL','action_items_json':longtext+' NULL',
        }
        for name,definition in additions.items():
            if name not in present:
                plan.append('ADD summary_runs.'+name)
                if apply:
                    with bind.begin() as conn:conn.execute(text(f'ALTER TABLE summary_runs ADD COLUMN {name} {definition}'))
                    if name=='requested_method':
                        with bind.begin() as conn:conn.execute(text('UPDATE summary_runs SET requested_method = method'))
        if bind.dialect.name in ('mysql','mariadb'):
            from sqlalchemy.dialects.mysql import LONGTEXT
            for column in inspector.get_columns('summary_runs'):
                if column['name'] in ('config_json','generated_summary','display_summary','edited_summary','decision_items_json','source_unit_ids_json','source_units_json','action_items_json','metrics_json') and not isinstance(column['type'],LONGTEXT):
                    plan.append('EXPAND summary_runs.'+column['name']+' to LONGTEXT')
                    if apply:
                        with bind.begin() as conn:conn.execute(text('ALTER TABLE summary_runs MODIFY COLUMN '+column['name']+' LONGTEXT NULL'))
            status=next(c for c in inspector.get_columns('summary_runs') if c['name']=='status')
            if 'RUNNING' not in getattr(status['type'],'enums',[]):
                plan.append('EXTEND summary_runs.status with RUNNING')
                if apply:
                    with bind.begin() as conn:conn.execute(text("ALTER TABLE summary_runs MODIFY COLUMN status ENUM('RUNNING','COMPLETED','FAILED','STALE') NOT NULL DEFAULT 'COMPLETED'"))
    if 'summary_revisions' not in tables:
        plan.append('CREATE summary_revisions')
        if apply:SummaryRevision.__table__.create(bind,checkfirst=True)
    elif bind.dialect.name in ('mysql','mariadb'):
        from sqlalchemy.dialects.mysql import LONGTEXT
        for column in inspector.get_columns('summary_revisions'):
            if column['name'] in ('previous_text','new_text') and not isinstance(column['type'],LONGTEXT):
                name=column['name'];plan.append('EXPAND summary_revisions.'+name+' to LONGTEXT')
                if apply:
                    nullability='NOT NULL' if name=='new_text' else 'NULL'
                    with bind.begin() as conn:conn.execute(text(f'ALTER TABLE summary_revisions MODIFY COLUMN {name} LONGTEXT {nullability}'))
    return {'applied':apply,'plan':plan,'scope':'summary_runs and summary_revisions only'}


if __name__=='__main__':
    import json
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');args=p.parse_args()
    try:print(json.dumps(migrate(engine,args.apply),indent=2))
    except Exception as exc:print('Migration failed:',type(exc).__name__,file=sys.stderr);sys.exit(1)
