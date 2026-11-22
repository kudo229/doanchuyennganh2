document.addEventListener('DOMContentLoaded',()=>{
  const user=requireAuth();if(!user)return;
  const $=id=>document.getElementById(id),active=s=>['QUEUED','RUNNING'].includes(s);
  let job=null,timer=null,finished=new Set(),benchmarkData=null,contextVersion=0,starting=false;
  const status=(text,error=false)=>{$('pipelineStatus').textContent=text;window.dispatchEvent(new CustomEvent('pipeline:message',{detail:{text,error}}));};
  async function api(path,options){
    const r=await fetch(API_BASE+path,options);const type=r.headers.get('content-type')||'';
    if(!r.ok){let d=type.includes('json')?await r.json():null;throw new Error(typeof d?.detail==='string'?d.detail:`Yêu cầu thất bại (${r.status}).`);}return r;
  }
  function busy(value){
    window.dispatchEvent(new CustomEvent('pipeline:busy',{detail:{busy:value}}));
    $('pipelineStart').disabled=value;$('pipelineCancel').disabled=!value;
    for(const id of ['startAiBtn','extractActionsBtn','quickExtractActionsBtn','generateSummaryBtn'])if($(id))$(id).disabled=value;
    window.dispatchEvent(new CustomEvent('pipeline:busy',{detail:{busy:value}}));
  }
  async function renderJob(next){
    job=next;$('pipelineProgress').value=next.progress;
    window.dispatchEvent(new CustomEvent('pipeline:state',{detail:next}));
    status(`${next.message||'Đang cập nhật tiến độ.'}${next.error_message?' '+next.error_message:''}`,next.status==='FAILED');
    busy(active(next.status));clearTimeout(timer);
    if(active(next.status))timer=setTimeout(poll,2000);
    else if(['COMPLETED','FAILED','CANCELLED','INTERRUPTED'].includes(next.status)&&!finished.has(next.job_id+next.status)){
      finished.add(next.job_id+next.status);
      window.meetingWorkspace.refreshList();
      if(window.meetingWorkspace.getMeetingId()===next.meeting_id)await window.meetingWorkspace.refresh(next.meeting_id);
    }
  }
  async function poll(){if(!job)return;const version=contextVersion,jid=job.job_id;
    try{const result=await(await api('/api/process-jobs/'+jid)).json();if(version!==contextVersion||job?.job_id!==jid)return;await renderJob(result);}
    catch(e){if(version!==contextVersion)return;status(e.message+' Đang thử kết nối lại; tác vụ trên máy vẫn có thể đang chạy.');timer=setTimeout(poll,5000);}}
  window.addEventListener('meeting:opened',async event=>{
    const version=++contextVersion,id=event.detail.meetingId;clearTimeout(timer);job=null;busy(starting);$('pipelineProgress').value=0;
    if(!id){status('Chọn hoặc nghe thử âm thanh, sau đó bấm Bắt đầu xử lý.');return;}
    try{const result=await(await api(`/api/meetings/${id}/process-jobs`)).json();
      if(version!==contextVersion)return;
      if(result.data)await renderJob(result.data);else status('Chưa có lượt xử lý mới. Bạn có thể tiếp tục với dữ liệu đã lưu.');
    }catch(e){if(version===contextVersion)status(e.message);}
  });
  $('pipelineStart').onclick=async()=>{
    if(starting)return;starting=true;window.meetingPipelineStarting=true;
    busy(true);
    try{
      let id=window.meetingWorkspace.getMeetingId();
      if(!id){const file=window.meetingWorkspace.getSelectedFile();if(!file)throw new Error('Chọn file âm thanh hoặc mở cuộc họp trước.');
        status('Đang tải âm thanh lên máy...');const data=new FormData();data.append('file',file);data.append('user_id',user.id);
        const uploaded=await(await api('/api/upload',{method:'POST',body:data})).json();id=uploaded.data.meeting_id;
        await window.meetingWorkspace.refresh(id);window.meetingWorkspace.refreshList();
      }
      busy(true);
      const request={speaker_mode:$('pipelineSpeaker').value,reuse_transcript:$('pipelineReuse').checked,reuse_actions:$('pipelineReuse').checked,
        summary:{...window.MEETING_SUMMARY_CONFIG}};
      const next=await(await api(`/api/meetings/${id}/process`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)})).json();
      await renderJob(next);
    }catch(e){busy(false);status(e.message,true);}
    finally{starting=false;window.meetingPipelineStarting=false;}
  };
  $('pipelineCancel').onclick=async()=>{if(!job)return;try{await renderJob(await(await api('/api/process-jobs/'+job.job_id+'/cancel',{method:'POST'})).json());}catch(e){status(e.message);}};
  function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  $('exportWord').onclick=async()=>{try{const id=window.meetingWorkspace.getMeetingId();if(!id)throw new Error('Mở cuộc họp có bản tóm tắt trước.');
    const selected=Number($('summaryHistorySelect').value),p=new URLSearchParams({include_transcript:$('exportSources').checked});if(selected)p.set('run_id',selected);
    const r=await api(`/api/meetings/${id}/export.docx?${p}`);download(await r.blob(),`bien-ban-${id}${selected?'-run-'+selected:''}.docx`);status('Đã tải biên bản Word. Hãy kiểm tra trước khi sử dụng.');
  }catch(e){status(e.message);}};
  function paragraph(parent,text){const p=document.createElement('p');p.textContent=text;parent.append(p);}
  function table(parent,headers,rows){const t=document.createElement('table'),head=t.createTHead().insertRow();for(const h of headers){const c=document.createElement('th');c.textContent=h;head.append(c);}const body=t.createTBody();for(const row of rows){const tr=body.insertRow();for(const v of row)tr.insertCell().textContent=v??'Chưa đo';}parent.append(t);}
  const pct=n=>Number.isFinite(n)?(100*n).toFixed(2)+'%':'Chưa đo';
  $('benchmarkRefresh').onclick=async()=>{const box=$('benchmarkContent');box.replaceChildren();try{
    benchmarkData=await(await api('/api/benchmark?user_id='+user.id)).json();const c=benchmarkData.classifier;
    paragraph(box,c.notice);paragraph(box,`Tập phát triển synthetic: ${c.train_units??'?'} câu train / ${c.dev_units??'?'} câu dev; chia theo nhóm tình huống. Không phải điểm kiểm thử cuộc họp thật.`);
    table(box,['Bộ phân loại','Accuracy dev','Macro-F1 dev'],Object.entries(c.models||{}).map(([name,m])=>[name,pct(m.accuracy),pct(m.macro_f1)]));
    paragraph(box,'Tác vụ thực tế trên máy (chỉ ghi RTF khi đã xử lý âm thanh, hoàn tất; dùng lại transcript không tính RTF):');
    table(box,['Cuộc họp','Trạng thái','Người nói','Tổng giây','RTF âm thanh'],benchmarkData.performance.map(p=>['#'+p.meeting_id,p.status,p.speaker_mode,p.elapsed_seconds??'Chưa xong',p.rtf===null?'Chưa đo':p.rtf.toFixed(3)]));
    paragraph(box,benchmarkData.notice);
  }catch(e){paragraph(box,e.message);}};
  $('benchmarkDownload').onclick=()=>{if(!benchmarkData){$('benchmarkRefresh').click();return;}download(new Blob([JSON.stringify(benchmarkData,null,2)],{type:'application/json'}),'benchmark-meeting-ai.json');};
  $('benchmarkTab').onclick=()=>{
    if($('benchmarkTab').getAttribute('aria-selected')==='true')return;
    document.querySelector('.phase56-dashboard').classList.add('report-mode');$('benchmarkPanel').style.display='block';
    $('benchmarkTab').setAttribute('aria-selected','true');$('appTab').setAttribute('aria-selected','false');
    $('evaluationRun').replaceChildren(...[...$('summaryHistorySelect').options].map(o=>new Option(o.text,o.value)));
    if(!$('evaluationRun').options.length)$('evaluationRun').append(new Option('Mới nhất',''));
    $('evaluationRun').value=$('summaryHistorySelect').value;
    $('benchmarkRefresh').click();window.scrollTo({top:0});
  };
  $('appTab').onclick=()=>{
    if($('appTab').getAttribute('aria-selected')==='true')return;
    document.querySelector('.phase56-dashboard').classList.remove('report-mode');$('benchmarkPanel').style.display='none';
    $('appTab').setAttribute('aria-selected','true');$('benchmarkTab').setAttribute('aria-selected','false');
  };
  $('referenceNoActions').onchange=()=>{$('referenceActions').disabled=$('referenceNoActions').checked;};
  $('referenceReviewer').value=user.fullname||user.username||'';
  function showEvaluation(result){const box=$('evaluationResult');box.replaceChildren();paragraph(box,`Mã đối chiếu: ${result.id||''} · Người kiểm tra: ${result.reviewer||''}${result.is_stale?' · Nguồn đã thay đổi':''}`);
    const m=result.metrics||{};
    if(m.wer)paragraph(box,`WER: ${pct(m.wer.value)} (S=${m.wer.substitutions}, D=${m.wer.deletions}, I=${m.wer.insertions}, N=${m.wer.reference_tokens}). ${m.wer.tokenization}`);
    if(m.rouge)table(box,['ROUGE','Precision','Recall','F1'],Object.entries(m.rouge).map(([k,v])=>[k,pct(v.precision),pct(v.recall),pct(v.f1)]));
    if(m.actions){paragraph(box,`Công việc: Precision ${pct(m.actions.precision)} / Recall ${pct(m.actions.recall)} / F1 ${pct(m.actions.f1)}; TP=${m.actions.tp}, FP=${m.actions.fp}, FN=${m.actions.fn}.`);paragraph(box,m.actions.matching);}
    paragraph(box,result.notice||'');
  }
  $('evaluateMeeting').onclick=async()=>{try{const id=window.meetingWorkspace.getMeetingId();if(!id)throw new Error('Mở cuộc họp cần đánh giá.');
    const req={references_confirmed:$('referenceConfirmed').checked,reviewer:$('referenceReviewer').value};
    for(const [key,field]of[['reference_transcript','referenceTranscript'],['reference_summary','referenceSummary']])if($(field).value.trim())req[key]=$(field).value;
    if($('referenceNoActions').checked)req.reference_actions=[];
    else if($('referenceActions').value.trim())req.reference_actions=$('referenceActions').value.trim().split('\n').map((line,i)=>{const values=line.split('|').map(x=>x.trim());if(values.length!==3||!values[1])throw new Error('Công việc chuẩn dòng '+(i+1)+': cần đủ 3 cột, ngăn bằng dấu |.');return {assignee:values[0]||null,task:values[1],deadline:values[2]||null};});
    req.summary_field=$('evaluationSummaryField').value;
    const selected=Number($('evaluationRun').value);if(selected)req.summary_run_id=selected;
    showEvaluation(await(await api(`/api/meetings/${id}/evaluate`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(req)})).json());
  }catch(e){$('evaluationResult').textContent=e.message;}};
  $('evaluationHistory').onclick=async()=>{try{const id=window.meetingWorkspace.getMeetingId();if(!id)throw new Error('Mở cuộc họp trước.');const r=await(await api(`/api/meetings/${id}/evaluations`)).json();if(!r.data.length){$('evaluationResult').textContent='Chưa có lần đối chiếu.';return;}showEvaluation(r.data[0]);paragraph($('evaluationResult'),`Đang xem lần mới nhất trong ${r.data.length} lần. Dữ liệu các lần được lưu qua API.`);}catch(e){$('evaluationResult').textContent=e.message;}};
  const id=window.meetingWorkspace?.getMeetingId();if(id)window.dispatchEvent(new CustomEvent('meeting:opened',{detail:{meetingId:id}}));
});
