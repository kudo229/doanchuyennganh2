from io import BytesIO
from fastapi import HTTPException
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from backend.models.meeting import Meeting
from backend.services.summary_service import get_meeting_summary_detail

def build_docx(meeting,detail,include_transcript=False):
    if hasattr(detail,'model_dump'):detail=detail.model_dump()
    doc=Document();section=doc.sections[0]
    section.page_width=Cm(21);section.page_height=Cm(29.7)
    section.top_margin=section.bottom_margin=Cm(2);section.left_margin=section.right_margin=Cm(2.5)
    for name in ('Normal','Title','Heading 1','Heading 2'):
        style=doc.styles[name];style.font.name='Arial';style.font.color.rgb=RGBColor(0,0,0)
    for border in list(doc.styles.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
    doc.styles['Normal'].font.size=Pt(10)
    doc.add_heading('BIÊN BẢN CUỘC HỌP',0);doc.add_paragraph(meeting.title)
    doc.add_paragraph(f"Mã cuộc họp: {meeting.id} | Lần tóm tắt: {detail['run_id']}\nNgày tạo bản tóm tắt: {detail.get('created_at') or 'Không có'}")
    doc.add_paragraph('BẢN NHÁP — CẦN NGƯỜI KIỂM TRA. Nhãn Người nói A/B không xác minh danh tính. Ngày tạo bản ghi không nhất thiết là ngày cuộc họp.')
    if detail.get('is_stale'):doc.add_paragraph('BẢN LỊCH SỬ: nguồn hiện tại đã thay đổi. Nội dung dưới đây thuộc lần chạy được chọn.')
    doc.add_heading('Nội dung chính',1)
    for line in detail['effective_summary'].splitlines():
        if line.strip():doc.add_paragraph(line.strip())
    doc.add_heading('Quyết định cần xác nhận',1)
    decisions=detail.get('decisions') or []
    if not decisions:doc.add_paragraph('Không có câu quyết định được ghi nhận trong bản tóm tắt này.')
    for d in decisions:doc.add_paragraph(d.get('text') or d.get('content') or str(d))
    doc.add_heading('Công việc tại thời điểm tóm tắt',1)
    actions=detail.get('action_items') or []
    table=doc.add_table(rows=1,cols=4);table.style='Table Grid';table.autofit=False
    widths=[3,7,4,2]
    for col,width in zip(table.columns,widths):col.width=Cm(width)
    for cell,label,width in zip(table.rows[0].cells,['Người phụ trách','Công việc','Hạn chót','Trạng thái'],widths):
        cell.text=label;cell.width=Cm(width)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    for a in actions:
        cells=table.add_row().cells
        for cell,value,width in zip(cells,[a.get('assignee') or 'Chưa xác định',a.get('task') or a.get('task_description') or '',a.get('deadline_raw') or a.get('deadline_date') or 'Chưa xác định',a.get('status') or 'TODO'],widths):
            cell.text=str(value);cell.width=Cm(width)
    if not actions:doc.add_paragraph('Chưa có công việc trong bản chụp này.')
    for row_no,row in enumerate(table.rows):
        for cell in row.cells:
            props=cell._tc.get_or_add_tcPr();margins=OxmlElement('w:tcMar')
            for name in ('top','bottom','left','right'):
                margin=OxmlElement('w:'+name);margin.set(qn('w:w'),'80');margin.set(qn('w:type'),'dxa');margins.append(margin)
            props.append(margins)
            if row_no==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E9EDF4');props.append(shade)
            for para in cell.paragraphs:
                para.paragraph_format.space_after=Pt(0)
                for run in para.runs:run.font.size=Pt(9);run.bold=row_no==0
    if include_transcript:
        doc.add_page_break()
        doc.add_heading('Câu nguồn của lần tóm tắt',1)
        for u in detail.get('source_units',[]):
            doc.add_paragraph(f"[{u.get('start',u.get('start_time','?'))}–{u.get('end',u.get('end_time','?'))} giây] {u.get('speaker','')}: {u.get('text','')}")
    doc.add_heading('Thông tin phương pháp',1)
    classifier=detail.get('metrics',{}).get('classifier',{})
    kind={'tfidf_multinomial_lr':'TF-IDF và Logistic Regression','tfidf_linear_svm':'TF-IDF và Linear SVM','tfidf_multinomial_nb':'TF-IDF và Naive Bayes'}.get(classifier.get('kind'),'Bộ luật hoặc thuật toán trích xuất')
    doc.add_paragraph(f"Phương pháp: {detail.get('effective_method')}\nBộ phân loại: {kind}\nTrạng thái classifier: {detail.get('classifier_state')}\nMô hình sinh bổ sung: {detail.get('model_name') or 'Không sử dụng'}")
    doc.add_paragraph('Tài liệu dùng bản hiển thị và bản sửa đã lưu. Phần ViT5 chưa xác minh không tự đưa vào biên bản.')
    section.footer.paragraphs[0].text=f"Meeting AI • Cuộc họp #{meeting.id} • Bản nháp đối chiếu nguồn"
    output=BytesIO();doc.save(output);output.seek(0);return output

def export_docx(db,meeting_id,run_id=None,include_transcript=False,allow_stale=False):
    meeting=db.get(Meeting,meeting_id)
    if not meeting:raise HTTPException(404,'Không tìm thấy cuộc họp.')
    detail=get_meeting_summary_detail(db,meeting_id,run_id)
    if hasattr(detail,'model_dump'):detail=detail.model_dump()
    if detail['is_stale'] and not allow_stale:raise HTTPException(409,'Bản tóm tắt đã cũ. Tạo lại hoặc xuất rõ bản lịch sử với allow_stale=true.')
    return build_docx(meeting,detail,include_transcript),detail['run_id']
