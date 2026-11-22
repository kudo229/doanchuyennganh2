// Browser acceptance with explicit API fixtures. Never starts or writes the user's backend.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require('C:/Users/ADMIN/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const project=path.resolve(__dirname,'../../frontend');
const evidence=path.resolve(__dirname,'../../experiments/workspace-ui');fs.mkdirSync(evidence,{recursive:true});
(async()=>{const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
try{const page=await browser.newPage({viewport:{width:1480,height:1100}}),errors=[],requests=[];page.on('pageerror',e=>errors.push(e.message));
await page.addInitScript(()=>sessionStorage.setItem('meeting_ai_user',JSON.stringify({id:1,fullname:'Trần Công Minh',username:'qa',role:'user'})));
const texts=['Chiến dịch ra mắt sản phẩm mới tiến độ thế nào rồi em?','Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ.','Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé.','Em sẽ nộp kịch bản trước 16 giờ chiều thứ Tư tuần sau.','Nam chịu trách nhiệm cấu hình máy chủ dữ liệu website trước ngày 22 tháng 11.','Em sẽ nhắc Hải làm banner truyền thông và nộp trước ngày mai.'];
const segments=texts.map((text,i)=>({id:i+1,speaker:i%2?'Người nói B':'Người nói A',text,start:i*7,end:i*7+6}));
const actions=[{id:1,assignee:'Thảo',task:'Hoàn thiện kịch bản quảng cáo',deadline_raw:'16 giờ chiều thứ Tư tuần sau',deadline_date:'2026-11-25',status:'TODO'},{id:2,assignee:'Nam',task:'Cấu hình máy chủ dữ liệu website',deadline_raw:'ngày 22 tháng 11',deadline_date:'2026-11-22',status:'IN_PROGRESS'},{id:3,assignee:'Hải',task:'Thiết kế banner truyền thông',deadline_raw:'ngày mai',deadline_date:'2026-11-23',status:'TODO'}];
const meeting=id=>({id,title:id===1?'Chiến dịch ra mắt sản phẩm tháng 11':'Họp kế hoạch truyền thông',filename:'hop-marketing.mp3',status:'COMPLETED',duration_seconds:55,audio_url:'/api/storage/fixture.wav',segments:ready||id===1?segments:[],actions:ready||id===1?actions:[]});
let ready=false,currentJob=null,stale=false,networkFailure=false;
const summary=id=>({meeting_id:id,run_id:1,status:'COMPLETED',requested_method:'method_c_guided',effective_method:'method_c_extractive_guided',effective_summary:'Tiến độ và nội dung trao đổi\n• Người nói B: Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ.\n\nGiao việc và thời hạn\n• Người nói B: Em sẽ nộp kịch bản trước 16 giờ chiều thứ Tư tuần sau.\n\nCông việc cần đối chiếu\n• Thảo: Hoàn thiện kịch bản quảng cáo.\n• Nam: Cấu hình máy chủ dữ liệu website.\n• Hải: Thiết kế banner truyền thông.',action_items:actions,decisions:[],source_units:segments,metrics:{classifier:{kind:'tfidf_multinomial_lr',candidate:'lr_ngram1',train_units:750}},classifier_state:'experimental_draft',is_stale:stale,stale_reason:stale?'Công việc đã thay đổi':'',created_at:'2026-11-22T14:00:00'});
await page.route('**/*',async route=>{const req=route.request(),url=new URL(req.url()),p=url.pathname;let data={status:'success',data:[]},status=200;
if(p.startsWith('/api/')){
  if(p.includes('/storage/'))return route.fulfill({status:200,contentType:'audio/wav',body:Buffer.alloc(44)});
  if(p.includes('/my/'))data={data:[{...meeting(1),created_at:'22/11/2026 20:00'}]};
  const m=p.match(/^\/api\/meetings\/(\d+)$/);if(m)data={data:meeting(Number(m[1]))};
  if(p.endsWith('/summary-runs'))data={data:ready||p.includes('/1/')?[{run_id:1,status:'COMPLETED',requested_method:'method_c_guided',effective_method:'method_c_extractive_guided',created_at:'2026-11-22'}]:[]};
  if(p.endsWith('/summary')){if(!ready&&!p.includes('/1/')){status=404;data={detail:'Chưa có biên bản.'};}else data=summary(Number(p.split('/')[3]));}
  if(p.endsWith('/process-jobs'))data={data:p.includes('/2/')?currentJob:null};
  if(p==='/api/upload'){data={data:{meeting_id:2}};}
  if(p.endsWith('/process')){requests.push(req.postDataJSON());currentJob={job_id:'fixture-job',meeting_id:2,status:'RUNNING',stage:'asr',progress:15,message:'Đang chuyển giọng nói thành văn bản.',speaker_mode:requests.at(-1).speaker_mode,started_at:new Date().toISOString(),timings:[{stage:'normalize',seconds:1}]};status=202;data=currentJob;}
  if(p==='/api/process-jobs/fixture-job'){if(networkFailure){networkFailure=false;return route.abort('failed');}data=currentJob;}
  if(p.endsWith('/cancel')){currentJob={...currentJob,status:'CANCELLED',message:'Đã dừng tác vụ; dữ liệu đã lưu vẫn được giữ.'};data=currentJob;}
  if(p.endsWith('/export.docx'))return route.fulfill({status:200,contentType:'application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers:{'content-disposition':'attachment; filename="fixture.docx"'},body:fs.readFileSync(path.resolve(__dirname,'../../experiments/phase6/bien-ban-mau.docx'))});
  if(p.includes('/action-items/')&&req.method()==='PUT'){stale=true;data={status:'success'};}
  if(p==='/api/benchmark')data={classifier:{notice:'Dữ liệu tự tạo chưa kiểm duyệt.',train_units:750,dev_units:195,models:{lr_ngram1:{accuracy:.9744,macro_f1:.9650}}},performance:[],notice:'Chưa có đánh giá trên bản chuẩn.'};
  return route.fulfill({status,contentType:'application/json',body:JSON.stringify(data)});
}
const filename=path.join(project,p.replace(/^\//,''));if(fs.existsSync(filename)&&fs.statSync(filename).isFile())return route.fulfill({path:filename});return route.fulfill({status:404,body:''});});
await page.goto('http://workspace.test/workspace.html');await page.waitForFunction(()=>!!window.meetingWorkspace);
assert(await page.locator('#pipelineStart').isDisabled());assert(await page.locator('#exportWord').isDisabled());
assert.equal(await page.locator('#summaryMethodSelect,#summaryClassifierSelect,#summaryUseVit5').count(),0);
await page.screenshot({path:path.join(evidence,'01-empty-desktop.png'),fullPage:true});
await page.locator('#audioInput').setInputFiles({name:'hop-ke-hoach.wav',mimeType:'audio/wav',buffer:Buffer.alloc(100)});
assert(!(await page.locator('#pipelineStart').isDisabled()));await page.selectOption('#pipelineSpeaker','single');await page.click('#pipelineStart');
await page.waitForFunction(()=>document.getElementById('processingTitle').textContent.includes('giọng nói'));
assert.equal(requests[0].speaker_mode,'single');assert.equal(requests[0].summary.classifier_type,'trained');assert.equal(requests[0].summary.use_vit5,false);
assert(await page.locator('#pipelineStart').isDisabled());assert(await page.locator('#newMeetingBtn').isDisabled());
await page.screenshot({path:path.join(evidence,'02-processing.png'),fullPage:true});
networkFailure=true;await page.waitForFunction(()=>document.getElementById('pipelineStatus').textContent.includes('kết nối lại'),{},{timeout:10000});assert(await page.locator('#pipelineStart').isDisabled());
await page.click('#pipelineCancel');await page.waitForFunction(()=>document.getElementById('processingBadge').textContent==='Đã dừng');
assert(!(await page.locator('#pipelineStart').isDisabled()));await page.click('#pipelineStart');
currentJob={...currentJob,status:'FAILED',stage:'extract_actions',progress:86,error_message:'Không thể tải mô hình trích công việc.',message:'Tác vụ dừng ở bước công việc.'};
await page.waitForFunction(()=>document.getElementById('processingBadge').textContent==='Cần kiểm tra',{},{timeout:10000});assert(!(await page.locator('#pipelineStart').isDisabled()));
await page.screenshot({path:path.join(evidence,'05-failure.png'),fullPage:true});await page.click('#pipelineStart');
ready=true;currentJob={...currentJob,status:'COMPLETED',stage:'completed',progress:100,elapsed_seconds:39.8,message:'Đã hoàn thành toàn bộ quy trình.',summary_run_id:1};
await page.waitForFunction(()=>!document.getElementById('exportWord').disabled,{},{timeout:15000});
assert(!(await page.locator('#reviewGrid').isHidden()));assert(await page.locator('#summarySection').isVisible());
await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(evidence,'03-complete-desktop.png'),fullPage:true});
await page.click('[data-review-tab="actions"]');assert(await page.locator('#actionItemsSection').isVisible());assert(!(await page.locator('#summarySection').isVisible()));
await page.locator('#actionTask_1').fill('Hoàn thiện kịch bản quảng cáo đã sửa');await page.locator('#actionRow_1').getByRole('button',{name:'Lưu',exact:false}).click();
await page.waitForFunction(()=>document.getElementById('exportWord').disabled,{},{timeout:8000});
await page.click('[data-review-tab="summary"]');assert(await page.locator('#summaryStaleAlert').isVisible());
stale=false;await page.evaluate(()=>window.phase4Summary.open(2));await page.waitForFunction(()=>!document.getElementById('exportWord').disabled);
const downloaded=page.waitForEvent('download');await page.click('#exportWord');assert((await downloaded).suggestedFilename().endsWith('.docx'));
await page.locator('#advancedWorkflow').evaluate(n=>n.open=true);await page.click('#rerunAudioBtn');assert(await page.locator('#rerunDialog').isVisible());await page.click('#cancelRerun');assert(!(await page.locator('#rerunDialog').isVisible()));
await page.click('#benchmarkTab');assert(await page.locator('#benchmarkPanel').isVisible());assert(!(await page.locator('#workflowView').isVisible()));await page.click('#appTab');assert(await page.locator('#workflowView').isVisible());
await page.setViewportSize({width:390,height:844});await page.click('[data-review-tab="actions"]');await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(evidence,'04-mobile.png'),fullPage:true});
assert(!(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2)),'Mobile overflow');
await page.click('#mobileTranscriptTab');assert(await page.locator('#transcriptSection').isVisible());assert(!(await page.locator('.result-card').isVisible()));await page.click('#mobileResultsTab');assert(await page.locator('.result-card').isVisible());
await page.click('#meetingDrawerToggle');await page.locator('#meetingSearch').fill('không tồn tại');assert(await page.locator('#meetingSearchEmpty').isVisible());await page.locator('#meetingSearch').fill('');
assert.deepEqual(errors,[]);fs.writeFileSync(path.join(evidence,'ui-acceptance.json'),JSON.stringify({passed:true,scope:'Chrome browser, mocked API; no project DB writes',checks:['empty disabled actions','file selection','fixed classifier','single-speaker config','processing locks','cancel and retry','completed summary','result tabs','save action marks summary stale','Word download','rerun confirmation','report navigation','search','mobile no overflow','no JavaScript errors'],requests},null,2));console.log('PASS redesigned workspace acceptance');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
