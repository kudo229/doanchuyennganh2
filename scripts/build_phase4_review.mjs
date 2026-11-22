import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {validateAnnotations} from '../tools/phase4-review/review-validation.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export function loadReviewBase(dataDir) {
  const read = name => fs.readFileSync(path.join(dataDir, name));
  const parse = bytes => bytes.toString('utf8').replace(/^\uFEFF/, '').split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);
  const d = read('dialogues.jsonl'), a = read('annotations.jsonl'), m = read('manifest.json');
  const manifest = JSON.parse(m.toString('utf8').replace(/^\uFEFF/, ''));
  if (manifest.purpose !== 'pilot_development' || manifest.final_test_eligible !== false) throw Error('Chỉ dùng bộ pilot_development');
  const dialogues=parse(d), annotations=parse(a);
  const errors=validateAnnotations(dialogues,annotations,annotations);
  if (errors.length) throw Error(errors.join('\n'));
  const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
  return {base:{dialogues_sha256:hash(d),annotations_sha256:hash(a),manifest_sha256:hash(m)},dialogues,annotations};
}
export function buildReview(dataDir, output) {
  const base=loadReviewBase(dataDir);
  const template=fs.readFileSync(path.join(root,'tools/phase4-review/review-template.html'),'utf8');
  const validation=fs.readFileSync(path.join(root,'tools/phase4-review/review-validation.mjs'),'utf8').replace(/^export /gm,'');
  // Escape '<' before embedding untrusted JSON, including </script> sequences.
  const payload=JSON.stringify(base).replaceAll('<','\\u003c').replaceAll('\u2028','\\u2028').replaceAll('\u2029','\\u2029');
  const html=template.replace('/*__VALIDATION__*/',()=>validation).replace('/*__PAYLOAD__*/',()=>`const BASE = ${payload};`);
  fs.mkdirSync(path.dirname(output),{recursive:true}); fs.writeFileSync(output,html);
  return {output,samples:base.dialogues.length};
}
if (process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  try {
    const args=process.argv.slice(2);let dataDir=path.join(root,'data/phase4/pilot'), output=path.join(root,'experiments/phase4/review-tool/review.html');
    for(let i=0;i<args.length;i++) {
      if(args[i]==='--data-dir' && args[i+1]) dataDir=path.resolve(args[++i]);
      else if(args[i]==='--output' && args[i+1]) output=path.resolve(args[++i]);
      else throw Error('Usage: node scripts/build_phase4_review.mjs [--data-dir PATH] [--output FILE]');
    }
    console.log(JSON.stringify(buildReview(dataDir,output),null,2));
  }catch(error){console.error(error.message);process.exitCode=1;}
}
