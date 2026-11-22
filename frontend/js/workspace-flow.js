document.addEventListener('DOMContentLoaded',()=>{
  if(!window.meetingWorkspace)return;
  const $=id=>document.getElementById(id);
  const state={meeting:null,file:null,job:null,summary:null,busy:false,started:null};
  const stages=['normalize','asr','diarization','extract_actions','summarize'];
  const jobNames={QUEUED:'Trong hàng đợi',RUNNING:'Đang xử lý',COMPLETED:'Đã tạo biên bản',FAILED:'Cần thử lại',CANCELLED:'Đã dừng',INTERRUPTED:'Bị gián đoạn'};
  const stageNames={queued:'Đang chờ xử lý',waiting_for_cpu:'Đang chờ tài nguyên',normalize:'Đang chuẩn hóa âm thanh',asr:'Đang chuyển giọng nói thành văn bản',diarization:'Đang phân biệt người nói',alignment:'Đang ghép câu với người nói',save:'Đang lưu bản chép lời',transcript_reused:'Đang dùng lại bản chép lời',extract_actions:'Đang trích công việc và thời hạn',actions_reused:'Đang giữ công việc đã lưu',summarize:'Đang tạo biên bản',finalize:'Đang lưu kết quả',completed:'Đã hoàn tất xử lý'};
  let activeTab='summary',processExpanded=false,mobileView='result';
  const mobile=window.matchMedia('(max-width:760px)');
  function mobileLayout(){const hasText=!!state.meeting?.segments?.length;const audio=$('audioPreviewSection');if(hasText){if(mobile.matches){if(audio.parentElement!==$('mobileAudioSlot'))$('mobileAudioSlot').append(audio);}else if(audio.nextElementSibling!==$('dialogueList'))$('dialogueList').before(audio);}$('mobileAudioSlot').hidden=!hasText;$('reviewGrid').dataset.mobileView=mobileView;document.querySelector('.mobile-review-switch').hidden=!hasText;}

  function tab(name){activeTab=name;document.querySelectorAll('[data-review-tab]').forEach(b=>{const on=b.dataset.reviewTab===name;b.setAttribute('aria-selected',String(on));b.tabIndex=on?0:-1;});document.querySelectorAll('[data-review-panel]').forEach(p=>{p.hidden=p.dataset.reviewPanel!==name;});}
  document.querySelectorAll('[data-review-tab]').forEach(b=>{b.onclick=()=>tab(b.dataset.reviewTab);b.onkeydown=e=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();const buttons=[...document.querySelectorAll('[data-review-tab]')];let i=buttons.indexOf(b);i=e.key==='Home'?0:e.key==='End'?buttons.length-1:(i+(e.key==='ArrowRight'?1:-1)+buttons.length)%buttons.length;buttons[i].click();buttons[i].focus();};});tab(activeTab);
  function sync(){
    const m=state.meeting,hasAudio=!!(state.file||m||window.meetingWorkspace.getMeetingId()),hasText=!!m?.segments?.length;
    const complete=state.job?.status==='COMPLETED',stale=!!state.summary?.is_stale,hasSummary=!!state.summary;
    const canExport=hasSummary&&!stale&&!state.busy;
    $('exportWord').classList.toggle('btn-primary',canExport);$('exportWord').classList.toggle('btn-secondary',!canExport);
    $('exportWord').disabled=!canExport;$('exportWord').title=state.busy?'Chờ tác vụ hoàn thành':stale?'Tạo lại biên bản để đồng bộ nguồn':!hasSummary?'Cần có biên bản trước khi tải':'';
    $('pipelineStart').disabled=state.busy||!hasAudio||!!(hasSummary&&!stale&&complete);
    $('pipelineStart').textContent=state.busy?'Đang xử lý…':!hasAudio?'Bắt đầu xử lý':hasSummary&&!stale&&complete?'Biên bản đã sẵn sàng':state.job&&['FAILED','CANCELLED','INTERRUPTED'].includes(state.job.status)?'Tiếp tục xử lý':hasText?'Cập nhật biên bản':'Bắt đầu xử lý';
    $('pipelineCancel').hidden=!state.busy;$('pipelineCancel').disabled=!state.busy||!!state.job?.cancel_requested;
    for(const id of ['audioInput','pipelineSpeaker','newMeetingBtn','changeAudioBtn','pipelineReuse'])$(id).disabled=state.busy;
    $('dropZone').style.pointerEvents=state.busy?'none':'';
    $('uploadSection').classList.toggle('is-finished',hasSummary&&!state.busy);
    $('pipelineSection').classList.toggle('is-collapsed',(complete||(hasSummary&&!state.job))&&!processExpanded);
    $('toggleProcessDetails').hidden=!(complete||hasSummary);$('toggleProcessDetails').textContent=processExpanded?'Thu gọn tiến độ':'Xem các bước';$('toggleProcessDetails').setAttribute('aria-expanded',String(processExpanded));
    $('uploadSection').classList.toggle('has-context',!!(state.file||m));$('uploadSection').classList.toggle('processing',state.busy);
    // Keep the drop target until a file has actually been selected or a meeting loaded.
    $('changeAudioBtn').hidden=!hasAudio;
    for(const id of ['rerunAudioBtn','retryActionsBtn'])$(id).disabled=state.busy||!(id==='rerunAudioBtn'?m:hasText);
    $('reviewGrid').hidden=!hasText;$('reviewEmpty').hidden=hasText;
    const failedJob=state.job&&['FAILED','CANCELLED','INTERRUPTED'].includes(state.job.status);
    $('uploadSection').querySelector('h2').textContent=hasAudio?'Âm thanh cuộc họp':'Chọn âm thanh cuộc họp';
    const phase=hasSummary&&!state.busy&&!failedJob?3:state.busy||hasText?2:1;
    document.querySelectorAll('[data-flow-step]').forEach(b=>{const n=Number(b.dataset.flowStep);b.classList.toggle('current',n===phase);b.classList.toggle('done',n<phase);if(n===phase)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');});
    $('workspaceTitle').textContent=m?.title||state.file?.name||'Từ cuộc trò chuyện đến biên bản';
    $('workspaceSubtitle').textContent=m?`Cuộc họp #${m.id} · ${state.busy?'Tác vụ vẫn tiếp tục khi bạn đóng trang.':hasSummary?'Biên bản tự động đã có. Hãy nghe lại và kiểm tra nội dung.':hasText?'Đã có bản chép lời. Tiếp tục để hoàn thiện biên bản.':'Âm thanh đã được lưu. Bắt đầu xử lý để xem kết quả.'}`:state.file?'Đã chọn âm thanh. Kiểm tra nội dung và bắt đầu xử lý.':'Tập trung vào cuộc họp. Để phần ghi chép cho Meeting AI.';
    document.querySelectorAll('.user-meeting-item').forEach(item=>item.classList.toggle('selected',Number(item.dataset.meetingId)===m?.id));
    if(!state.job){$('processingTitle').textContent=hasSummary?'Biên bản đã được lưu':hasText?'Đã có bản chép lời':hasAudio?'Âm thanh đã sẵn sàng':'Sẵn sàng khi bạn chọn âm thanh';$('processingBadge').textContent=hasSummary?'Cần kiểm tra':hasText?'Chưa có tác vụ mới':'Chưa bắt đầu';}
    tab(activeTab);mobileLayout();
  }
  function job(value){
    if(value.status!=='COMPLETED')processExpanded=false;
    state.job=value;state.started=value.started_at?new Date(value.started_at):null;
    const running=['QUEUED','RUNNING'].includes(value.status),allDone=value.status==='COMPLETED';
    $('processingTitle').textContent=stageNames[value.stage]||'Đang cập nhật tiến độ';$('processingBadge').textContent=jobNames[value.status]||value.status;
    $('pipelineSection').classList.toggle('is-running',running);$('pipelineSection').classList.toggle('is-completed',allDone);$('pipelineSection').classList.toggle('is-failed',value.status==='FAILED'||value.status==='INTERRUPTED');
    let i=stages.indexOf(value.stage);if(['alignment','save'].includes(value.stage))i=2;if(value.stage==='transcript_reused')i=2;if(value.stage==='actions_reused')i=3;if(['finalize','completed'].includes(value.stage))i=4;
    const records=new Set((value.timings||[]).map(t=>t.stage));const reused=records.has('transcript_reused')||value.stage==='transcript_reused';
    document.querySelectorAll('[data-stage]').forEach((li,n)=>{
      const skip=(value.speaker_mode==='single'&&n===2)||(reused&&n<3),done=allDone||(i>n&&i>=0),current=!allDone&&i===n;
      const failed=current&&['FAILED','INTERRUPTED'].includes(value.status);
      li.classList.toggle('done',done||skip);li.classList.toggle('running',current&&running&&!skip);li.classList.toggle('failed',failed);
      li.querySelector('.stage-dot').textContent=failed?'!':skip?'−':done?'✓':current&&running?'◌':'○';
      li.querySelector('.stage-label').textContent=skip?(reused&&n<3?'Dùng bản đã lưu':'Bỏ qua: một người'):done?'Hoàn thành':failed?'Chưa hoàn thành':current&&value.status==='CANCELLED'?'Đã dừng':current&&running?'Đang xử lý':'Chờ xử lý';
    });
    $('processingHint').textContent=value.cancel_requested?'Đã nhận yêu cầu dừng. Chờ bước AI hiện tại kết thúc; dữ liệu đã lưu vẫn được giữ.':allDone?'Đã lưu kết quả. Vui lòng đối chiếu nội dung trước khi xuất Word.':running?'Có thể rời trang rồi mở lại cuộc họp để xem tiến độ. Phần trăm là mốc bước, không phải thời gian còn lại.':'Có thể tiếp tục với dữ liệu đã lưu. Tác vụ không tự chạy lại khi bạn mở trang.';
    sync();elapsed();
  }
  function elapsed(){if(!state.job)return;$('processingElapsed').textContent=state.busy&&state.started?`Đã chạy ${Math.max(0,Math.floor((Date.now()-state.started)/1000))} giây`:state.job.elapsed_seconds!=null?`Thời gian lượt xử lý: ${Number(state.job.elapsed_seconds).toFixed(1)} giây`:'';}
  setInterval(elapsed,1000);
  window.addEventListener('meeting:opened',()=>{state.meeting=null;state.summary=null;state.job=null;processExpanded=false;state.file=window.meetingWorkspace.getSelectedFile();$('processingElapsed').textContent='';$('pipelineSection').classList.remove('is-running','is-completed','is-failed');document.querySelectorAll('[data-stage]').forEach(li=>{li.className='';li.querySelector('.stage-dot').textContent='○';li.querySelector('.stage-label').textContent='Chờ xử lý';});sync();});
  window.addEventListener('meeting:loaded',e=>{state.meeting=e.detail;state.file=null;sync();});
  window.addEventListener('summary:state',e=>{if(Number(e.detail.meetingId)!==Number(window.meetingWorkspace.getMeetingId()))return;state.summary=e.detail.data||null;sync();});
  window.addEventListener('pipeline:state',e=>job(e.detail));
  window.addEventListener('pipeline:busy',e=>{state.busy=e.detail.busy;sync();});
  window.addEventListener('pipeline:message',e=>{if(e.detail.error){$('processingBadge').textContent='Cần kiểm tra';$('processingTitle').textContent='Chưa thể tiếp tục xử lý';$('pipelineSection').classList.add('is-failed');}});
  const search=()=>{const q=$('meetingSearch').value.trim().toLocaleLowerCase('vi');let count=0;document.querySelectorAll('.user-meeting-item').forEach(item=>{const show=item.textContent.toLocaleLowerCase('vi').includes(q);item.hidden=!show;if(show)count++;});$('meetingSearchEmpty').hidden=!q||count>0;};
  $('meetingSearch').oninput=search;new MutationObserver(()=>{search();document.querySelectorAll('.user-meeting-item').forEach(item=>item.classList.toggle('selected',Number(item.dataset.meetingId)===state.meeting?.id));}).observe($('userMeetingsList'),{childList:true});
  $('meetingDrawerToggle').onclick=()=>{const side=document.querySelector('.workspace-sidebar');const open=side.classList.toggle('list-open');$('meetingDrawerToggle').setAttribute('aria-expanded',String(open));};
  function mobileTab(value){mobileView=value;$('mobileTranscriptTab').setAttribute('aria-selected',String(value==='transcript'));$('mobileResultsTab').setAttribute('aria-selected',String(value==='result'));mobileLayout();}
  $('mobileTranscriptTab').onclick=()=>mobileTab('transcript');$('mobileResultsTab').onclick=()=>mobileTab('result');mobile.addEventListener('change',mobileLayout);
  $('newMeetingBtn').onclick=()=>{if(state.busy)return;window.meetingWorkspace.reset();state.meeting=null;state.file=null;state.summary=null;state.job=null;sync();$('audioInput').click();};
  $('toggleProcessDetails').onclick=()=>{processExpanded=!processExpanded;sync();};
  $('changeAudioBtn').onclick=()=>$('audioInput').click();
  document.querySelectorAll('[data-flow-step]').forEach(b=>b.onclick=()=>$(b.dataset.flowStep==='1'?'uploadSection':b.dataset.flowStep==='2'?'pipelineSection':'reviewSection').scrollIntoView({behavior:'smooth',block:'start'}));
  $('rerunAudioBtn').onclick=()=>$('rerunDialog').showModal();$('cancelRerun').onclick=()=>$('rerunDialog').close();
  $('confirmRerun').onclick=()=>{$('rerunDialog').close();$('pipelineReuse').checked=false;$('pipelineStart').disabled=false;$('pipelineStart').click();$('pipelineReuse').checked=true;};
  $('retryActionsBtn').onclick=()=>$('extractActionsBtn').click();
  state.file=window.meetingWorkspace.getSelectedFile();sync();
  if(window.meetingWorkspace.getMeetingId())window.meetingWorkspace.refresh(window.meetingWorkspace.getMeetingId());
});
