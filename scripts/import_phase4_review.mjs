import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {loadReviewBase} from './build_phase4_review.mjs';
import {validateBundle} from '../tools/phase4-review/review-validation.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
export function importReview(bundleFile,dataDir,{apply=false,validatorPath=path.join(root,'scripts/validate_phase4_data.mjs')}={}) {
  const bundle=JSON.parse(fs.readFileSync(bundleFile,'utf8').replace(/^\uFEFF/,''));
  const base=loadReviewBase(dataDir);
  const errors=validateBundle(bundle,base);
  if(errors.length)throw Error(errors.join('\n'));
  if(!fs.existsSync(validatorPath))throw Error('Thiếu validator gốc của dự án');
  const serialized=bundle.annotations.map(a=>JSON.stringify(a)).join('\n')+'\n';
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'phase4-review-'));
  try{
    for(const name of ['dialogues.jsonl','manifest.json'])fs.copyFileSync(path.join(dataDir,name),path.join(temp,name));
    fs.writeFileSync(path.join(temp,'annotations.jsonl'),serialized);
    const validation=spawnSync(process.execPath,[validatorPath,'--data-dir',temp],{encoding:'utf8'});
    if(validation.error || validation.status!==0)throw Error('Validator gốc từ chối:\n'+(validation.stderr||validation.error?.message||validation.stdout));
  }finally{
    if(path.dirname(path.resolve(temp))!==path.resolve(os.tmpdir())||!path.basename(temp).startsWith('phase4-review-'))throw Error('Sai đường dẫn thư mục kiểm tra tạm');
    fs.rmSync(temp,{recursive:true,force:true});
  }
  const counts={reviewed:bundle.annotations.filter(a=>a.review_status==='human_reviewed').length,
                pending:bundle.annotations.filter(a=>a.review_status!=='human_reviewed').length};
  const result={status:apply?'applied':'validated_dry_run',...counts,source_changed:false,
                notice:'Danh tính/chất lượng do người duyệt tự khai; script chỉ kiểm tra cấu trúc và dấu vân tay dữ liệu nguồn.'};
  if(!apply)return result;
  const source=path.join(dataDir,'annotations.jsonl'), lock=source+'.review.lock';
  const lockFd=fs.openSync(lock,'wx');
  const tmp=source+'.'+crypto.randomUUID()+'.tmp';
  try{
    const current=loadReviewBase(dataDir);
    if(JSON.stringify(current.base)!==JSON.stringify(base.base))throw Error('Nguồn đã đổi trong lúc kiểm tra; chưa ghi');
    const backupDir=path.join(dataDir,'review-backups');fs.mkdirSync(backupDir,{recursive:true});
    const stamp=new Date().toISOString().replaceAll(':','-')+'-'+crypto.randomUUID().slice(0,8);
    const backup=path.join(backupDir,stamp+'.annotations.jsonl');
    fs.writeFileSync(backup,fs.readFileSync(source),{flag:'wx'});
    fs.writeFileSync(tmp,serialized,{flag:'wx'});
    const again=loadReviewBase(dataDir);
    if(JSON.stringify(again.base)!==JSON.stringify(base.base))throw Error('Nguồn đã đổi trước khi ghi; chưa ghi');
    // Rename replaces just annotations; original bytes remain in the backup.
    fs.renameSync(tmp,source);
    result.source_changed=true;result.backup=backup;
  }finally{
    if(fs.existsSync(tmp))fs.unlinkSync(tmp);
    fs.closeSync(lockFd);fs.unlinkSync(lock);
  }
  return result;
}
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  try{
    const args=process.argv.slice(2);let bundleFile=null,dataDir=path.join(root,'data/phase4/pilot'),apply=false;
    for(let i=0;i<args.length;i++){
      if(args[i]==='--file'&&args[i+1])bundleFile=path.resolve(args[++i]);
      else if(args[i]==='--data-dir'&&args[i+1])dataDir=path.resolve(args[++i]);
      else if(args[i]==='--apply')apply=true;
      else throw Error('Usage: node scripts/import_phase4_review.mjs --file FILE [--data-dir PATH] [--apply]');
    }
    if(!bundleFile)throw Error('Thiếu --file. Mặc định chỉ kiểm tra; thêm --apply mới ghi.');
    console.log(JSON.stringify(importReview(bundleFile,dataDir,{apply}),null,2));
  }catch(error){console.error(error.message);process.exitCode=1;}
}
