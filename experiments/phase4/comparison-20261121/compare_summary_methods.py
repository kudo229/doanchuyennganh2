"""Controlled diagnostic comparison; no generated output is auto-approved."""
import sys, json, os, time, importlib.util, hashlib
from pathlib import Path
from dataclasses import asdict
ROOT=Path('D:/doanchuyennghanh2-main/doanchuyennghanh2-main')
WORK=Path(__file__).parent/'summary-improvement'
sys.path.insert(0,str(ROOT))
os.environ['HF_HUB_OFFLINE']='1'
import torch
torch.set_num_threads(4)
from backend.nlp_summary.preprocessing import split_segments, tokens
from backend.nlp_summary.vit5 import ViT5Summarizer,ViT5Config
from backend.nlp_summary.textrank import summarize_textrank,TextRankConfig
from backend.nlp_summary.grounding import display_policy
from backend.nlp_summary.sentence_classifier import predict_rules

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path); mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
relevance=module('backend.nlp_summary.relevance',WORK/'relevance.py')
old=module('backend.nlp_summary.selector_before',WORK/'content_selector.before.py')
new=module('backend.nlp_summary.selector_after',WORK/'content_selector.py')
clean=[
('Phong','Alo, chào Thảo. Anh Phong đây. Chiến dịch ra mắt sản phẩm mới tiến độ thế nào rồi em?'),
('Thảo','Dạ em chào anh Phong. Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ.'),
('Phong','Tốt lắm. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé.'),
('Thảo','Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ Tư tuần sau ạ.'),
('Phong','Còn phần cấu hình máy chủ dữ liệu website, anh sẽ giao cho Nam chịu trách nhiệm và hoàn thành trước ngày 22 tháng 11.'),
('Thảo','Dạ em hiểu rồi, lát nữa em sẽ nhắc Hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai.'),
('Phong','Tuyệt vời, cảm ơn em nhiều nhé. Chúc em một ngày làm việc vui vẻ.'),
('Thảo','Dạ em cảm ơn anh Phong. Em chào anh ạ.')]
def segments(rows):return [dict(id=i,sequence_order=i,speaker=s,text=t,start=None,end=None) for i,(s,t) in enumerate(rows)]
samples=[dict(id='marketing_clean_user',segments=segments(clean),actions=None)]
asr='Alo, chào Thảo. Anh Phong đây. Dạ em chào anh Phong. Tốt lắm. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ tư tuần sau nhé. Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ tư tuần sau à. Con phân cấu hình mấy chủ giữ liệu website, anh sẽ giao cho Nam chiều trách nhiệm và hoàn thành trước ngày 22 tháng 11. Dạ em hiểu rồi, lát nữa em sẽ nhắc hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai. Tuyệt vời, cảm ơn em nhiều nhé. Dạ em cảm ơn anh Phong. Em chào anh nha.'
samples.append(dict(id='marketing_user_pasted_asr',segments=segments([('Người nói',asr)]),actions=None))
pilot=[json.loads(line) for line in (ROOT/'data/phase4/pilot/dialogues.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
for row in pilot[:2]:samples.append(dict(id=row['sample_id'],segments=row['input']['segments'],actions=row['input'].get('actions')))
(WORK/'inputs.json').write_text(json.dumps(samples,ensure_ascii=False,indent=2),encoding='utf-8')
model=ViT5Summarizer(ViT5Config(cache_dir=str(Path(__file__).parent/'phase4-model-cache')));model.load()
def rank(units):
    r=summarize_textrank(units,TextRankConfig(max_syllables=100000,max_sentences=len(units),redundancy_threshold=.85))
    selected=[]
    byid={u.unit_id:u for u in units}
    for row in sorted(r['selected_units'],key=lambda x:-x['score']):
        candidate=sorted(selected+[byid[row['unit_id']]],key=lambda u:(u.sequence_order,u.char_start))
        if model.count_tokens('\n'.join(f'{u.speaker}: {u.text}' for u in candidate))<=192:selected=candidate
    return selected
results=[]
for sample in samples:
    units=split_segments(sample['segments']);filtered=[u for u in units if not relevance.is_social_only(u.text)] or units
    methods=[('vit5_direct',units),('textrank192_vit5',rank(units)),('filtered_vit5',filtered),('filtered_textrank192_vit5',rank(filtered))]
    for name,mod in [('guided_before',old),('guided_after',new)]:
        selection=mod.select_content(units,predict_rules,model.count_tokens,sample['actions'],mod.SelectorConfig(token_budget=192))
        methods.append((name,selection['units']))
    for name,selected in methods:
        start=time.perf_counter()
        generation=model.summarize(selected)
        result=dict(sample_id=sample['id'],method=name,input_tokens=model.count_tokens('\n'.join(f'{u.speaker}: {u.text}' for u in selected)),selected_units=[u.to_dict() for u in selected],generation=generation,elapsed_seconds=time.perf_counter()-start)
        result.update(display_policy(generation['summary'],selected))
        result['selected_social_units']=sum(relevance.is_social_only(u.text) for u in selected)
        result['selected_progress_units']=sum(relevance.is_progress(u.text) for u in selected)
        result['display_syllables']=len(tokens(result['display_summary']))
        results.append(result)
        (WORK/'results.json').write_text(json.dumps(dict(config=asdict(model.config),input_sha256=hashlib.sha256((WORK/'inputs.json').read_bytes()).hexdigest(),results=results),ensure_ascii=False,indent=2),encoding='utf-8')
        print(sample['id'],name,'tokens',result['input_tokens'],'seconds',round(result['elapsed_seconds'],2),flush=True)
print('COMPLETED',len(results),'real generations',flush=True)
