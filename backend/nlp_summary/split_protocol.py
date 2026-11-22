"""Validate explicit reviewed train/validation/test manifests without mixing groups."""
def validate_supervised_manifest(manifest,dialogues):
    if manifest.get('purpose')!='supervised_group_split' or manifest.get('final_test_eligible') is not True:
        raise ValueError('Expected explicit supervised_group_split manifest')
    entries=manifest.get('samples',[])
    mapping={e['sample_id']:e for e in entries}
    if len(mapping)!=len(entries) or len({d['sample_id'] for d in dialogues})!=len(dialogues):raise ValueError('Duplicate sample IDs')
    if set(mapping)!={d['sample_id'] for d in dialogues}:raise ValueError('Manifest/dialogue IDs differ')
    groups={};roles=set()
    for d in dialogues:
        entry=mapping[d['sample_id']];role=entry.get('role');group=d['group_id']
        if role not in ('train','validation','test') or entry.get('group_id')!=group:raise ValueError('Invalid split role/group')
        if group in groups and groups[group]!=role:raise ValueError('Same source group appears across splits')
        groups[group]=role;roles.add(role)
    if roles!={'train','validation','test'}:raise ValueError('Need all train/validation/test roles')
    return mapping
