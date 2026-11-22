import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import {fileURLToPath} from 'node:url';
import {loadReviewBase,buildReview} from '../../scripts/build_phase4_review.mjs';
import {importReview} from '../../scripts/import_phase4_review.mjs';
import {validateBundle,validateAnnotations} from '../../tools/phase4-review/review-validation.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const data=process.env.PHASE4_TEST_DATA_DIR || path.join(root,'data/phase4/pilot');
const clone=value=>JSON.parse(JSON.stringify(value));
function fixture(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'phase4-review-test-'));
  for(const file of ['dialogues.jsonl','annotations.jsonl','manifest.json'])fs.copyFileSync(path.join(data,file),path.join(dir,file));
  t.after(()=>{assert.equal(path.dirname(dir),path.resolve(os.tmpdir()));assert.ok(path.basename(dir).startsWith('phase4-review-test-'));fs.rmSync(dir,{recursive:true,force:true});});
  return dir;
}
function bundleFor(base){return {format:'phase4-review-bundle/v1',base:clone(base.base),annotations:clone(base.annotations)};}

test('unchanged draft exports without promoting any human review',()=>{
  const base=loadReviewBase(data),bundle=bundleFor(base);
  assert.deepEqual(validateBundle(bundle,base),[]);
  assert.equal(bundle.annotations.filter(a=>a.review_status==='human_reviewed').length,0);
});
test('rejects changed source text, bad refs and invalid dates',()=>{
  const base=loadReviewBase(data);
  for(const mutate of [b=>b.annotations[0].units[0].text='Changed source',b=>b.annotations[0].gold_actions[0].source_unit_ids=['missing'],b=>b.annotations[0].gold_actions[0].deadline_date='2026-02-30']){
    const bundle=bundleFor(base);mutate(bundle);assert.ok(validateBundle(bundle,base).length>0);
  }
});
test('rejects signatures without a reviewer, timestamp and all checks',()=>{
  const base=loadReviewBase(data),bundle=bundleFor(base),row=bundle.annotations[0];
  row.review_status='human_reviewed';row.reviewed_by=' ';assert.ok(validateBundle(bundle,base).length>0);
  row.reviewed_by='QA_FIXTURE_NOT_REAL_REVIEW';row.reviewed_at=new Date().toISOString();row.review_checks={labels:true,summary:true,events:true};
  assert.deepEqual(validateBundle(bundle,base),[]);
  row.review_checks.events=false;assert.ok(validateBundle(bundle,base).length>0);
});
test('rejects cycles, invalid replacements and duplicate sources',()=>{
  const base=loadReviewBase(data);
  for(const mutate of [b=>b.annotations[0].decision_events[0].supersedes=b.annotations[0].decision_events[0].id,
    b=>b.annotations[0].summary_source_unit_ids.push(b.annotations[0].summary_source_unit_ids[0]),
    b=>b.annotations[0].gold_actions.push(clone(b.annotations[0].gold_actions[0]))]){
    const bundle=bundleFor(base);mutate(bundle);assert.ok(validateBundle(bundle,base).length>0);
  }
});
test('dry run preserves original bytes and apply makes exact backup in a disposable fixture',t=>{
  const dir=fixture(t),base=loadReviewBase(dir),bundle=bundleFor(base);
  bundle.annotations[0].units[0].note='QA fixture note only';
  const file=path.join(dir,'review.json');fs.writeFileSync(file,JSON.stringify(bundle));
  const before=fs.readFileSync(path.join(dir,'annotations.jsonl'));
  const dry=importReview(file,dir);assert.equal(dry.status,'validated_dry_run');assert.deepEqual(before,fs.readFileSync(path.join(dir,'annotations.jsonl')));
  assert.equal(fs.existsSync(path.join(dir,'review-backups')),false);
  const apply=importReview(file,dir,{apply:true});assert.equal(apply.source_changed,true);
  assert.deepEqual(fs.readFileSync(apply.backup),before);
  assert.equal(loadReviewBase(dir).annotations[0].units[0].note,'QA fixture note only');
  assert.throws(()=>importReview(file,dir),/nguồn đã thay đổi/);
  assert.equal(fs.existsSync(path.join(dir,'annotations.jsonl.review.lock')),false);
});
test('stale dialogue hash blocks import before any source write',t=>{
  const dir=fixture(t),base=loadReviewBase(dir),bundle=bundleFor(base),file=path.join(dir,'review.json');
  fs.writeFileSync(file,JSON.stringify(bundle));fs.appendFileSync(path.join(dir,'dialogues.jsonl'),'\n');
  const before=fs.readFileSync(path.join(dir,'annotations.jsonl'));
  assert.throws(()=>importReview(file,dir,{apply:true}),/nguồn đã thay đổi/);
  assert.deepEqual(before,fs.readFileSync(path.join(dir,'annotations.jsonl')));
});
test('HTML safely embeds hostile source strings and its JavaScript compiles',t=>{
  const dir=fixture(t),dPath=path.join(dir,'dialogues.jsonl'),aPath=path.join(dir,'annotations.jsonl');
  const read=p=>fs.readFileSync(p,'utf8').trim().split('\n').map(JSON.parse);
  const dialogues=read(dPath),annotations=read(aPath),hostile='</script><img src=x onerror=alert(1)> $&';
  dialogues[0].input.segments[0].text=hostile;annotations[0].units[0].text=hostile;
  const write=(p,rows)=>fs.writeFileSync(p,rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
  write(dPath,dialogues);write(aPath,annotations);
  const output=path.join(dir,'review.html');buildReview(dir,output);
  const html=fs.readFileSync(output,'utf8');assert.equal((html.match(/<\/script>/g)||[]).length,1);
  assert.equal(html.includes('<img src=x'),false);
  new vm.Script(html.match(/<script>([\s\S]*)<\/script>/)[1]);
});
test('draft signature is rejected rather than misrepresenting approval',()=>{
  const base=loadReviewBase(data),rows=clone(base.annotations);rows[0].reviewed_by='QA';
  assert.ok(validateAnnotations(base.dialogues,base.annotations,rows).length>0);
});
