"""Readable source-only minutes. No invented paraphrases, people or deadlines."""
from .relevance import is_progress,is_social_only
from .preprocessing import tokens
import re

def render_extractive_minutes(selected,actions=None):
    groups={'Tiến độ và nội dung trao đổi':[], 'Quyết định dự đoán — cần xác nhận':[], 'Giao việc và thời hạn':[], 'Ngữ cảnh cần đối chiếu':[]}
    for unit in selected:
        if is_social_only(unit['text']):continue
        # An answered progress-opening question adds no result to these minutes.
        if re.search(r'tiến độ.*thế nào.*\?\s*$',unit['text'],re.I) and any(is_progress(u['text']) for u in selected):continue
        label=unit.get('prediction',{}).get('label','THAO_LUAN')
        if is_progress(unit['text']):key='Tiến độ và nội dung trao đổi'
        elif label=='QUYET_DINH':key='Quyết định dự đoán — cần xác nhận'
        elif label=='GIAO_VIEC':
            covered=False
            for action in actions or []:
                terms=set(tokens(action.get('task') or action.get('task_description') or ''))
                detail=' '.join(str(action.get(k) or '') for k in ('deadline_raw','deadline_date'))
                covered=(len(terms)>=2 and len(terms & set(tokens(unit['text'])))/len(terms)>=.6
                         and set(re.findall(r'\d+',unit['text']))<=set(re.findall(r'\d+',detail)))
                if covered:break
            if covered:continue
            key='Giao việc và thời hạn'
        elif label=='KHAC':key='Ngữ cảnh cần đối chiếu'
        else:key='Tiến độ và nội dung trao đổi'
        groups[key].append(f"• {unit.get('speaker') or 'Người nói'}: {unit['text']}")
    blocks=[title+'\n'+'\n'.join(items) for title,items in groups.items() if items]
    if actions:
        rows=[];seen=set()
        for action in actions:
            assignee=action.get('assignee') or 'Chưa phân công'
            task=action.get('task') or action.get('task_description') or 'Chưa rõ công việc'
            deadline=action.get('deadline_raw') or action.get('deadline_date') or 'Chưa xác định'
            row=f'• {assignee}: {task} — Hạn: {deadline}'
            if row not in seen:rows.append(row);seen.add(row)
        blocks.append('Công việc từ phần 3 — cần đối chiếu\n'+'\n'.join(rows))
    return '\n\n'.join(blocks) or 'Không có nội dung đủ để tạo biên bản trích xuất.'
