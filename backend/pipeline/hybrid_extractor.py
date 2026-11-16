import re
from datetime import date, datetime
from typing import List, Dict, Any, Optional, Union

from backend.pipeline.ner import extract_persons
from backend.pipeline.temporal_extractor import extract_time_entities, has_deadline_signal
from backend.pipeline.temporal_parser import parse_vietnamese_date, parse_vietnamese_date_to_iso
from backend.pipeline.action_filter import (
    has_action_keyword,
    detect_action_triggers,
    extract_task_clause,
    normalize_asr_meeting_text
)

# Các đại từ nhân xưng tự xưng (người nói tự nhận việc)
SELF_PRONOUNS = ["em", "tôi", "mình", "tớ", "chúng tôi", "chúng mình"]

# Các đại từ nhân xưng giao việc cho người khác
OTHER_PRONOUNS = ["anh", "chị", "em", "bạn", "cậu"]


def clean_person_name(name: str) -> str:
    """
    Chuẩn hóa tên người, loại bỏ các tiền tố danh xưng thường gặp:
    'anh Tuấn' -> 'Tuấn'
    'chị Lan' -> 'Lan'
    'bạn Hoàng' -> 'Hoàng'
    'hoàn' -> 'Hoàng'
    Loại bỏ các danh từ tổ chức/chức danh nhầm lẫn: 'ban', 'ban giám đốc', 'giám đốc', 'khách hàng'...
    """
    if not name:
        return ""
    cleaned = re.sub(r'^(anh|chị|em|bạn|bác|chú|cô|thầy|sếp)\s+', '', name.strip(), flags=re.IGNORECASE).strip()
    # Loại bỏ các từ chức vụ/tổ chức không phải tên riêng
    if cleaned.lower() in ('ban', 'ban giám đốc', 'giám đốc', 'khách hàng', 'hội đồng', 'công ty', 'các bạn', 'mọi người'):
        return ""
    if cleaned.lower() in ('hoàn', 'hoàng'):
        return 'Hoàng'
    return cleaned.capitalize() if cleaned else ""


def resolve_meeting_speaker_names(segments: List[Dict[str, Any]]) -> Dict[str, str]:
    """
    Tự động suy luận tên thật của từng người nói ('Người nói A', 'Người nói B'...)
    dựa trên các câu chào hỏi và xưng hô trong kịch bản cuộc họp.
    """
    speaker_map: Dict[str, str] = {}
    greeted_names = []

    for seg in segments:
        text = normalize_asr_meeting_text(seg.get("text", ""))
        spk = seg.get("speaker", "")

        # 1. Tự giới thiệu tên: "anh Tuấn đây", "tôi là Tuấn", "mình là Khánh Nguyên", "Anh Phong đây"
        m_self = re.search(r'(?:anh|chị|em|tôi|mình)\s+([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]+)?)\s+đây', text)
        if m_self and spk:
            speaker_map[spk] = clean_person_name(m_self.group(1).strip())

        # 2. Chào hỏi người khác: "chào Lan", "chào anh Tuấn", "chào Thảo"
        m_greet = re.search(r'chào\s+(?:anh|chị|em|bạn)?\s*([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]+)?)', text, re.IGNORECASE)
        if m_greet:
            greeted_name = clean_person_name(m_greet.group(1).strip())
            # Nếu câu chào không phải tự chào chính mình, gán cho người nói đối diện
            if greeted_name and greeted_name.lower() not in ("các bạn", "mọi người", "cả nhà", "anh", "em", "chị"):
                if greeted_name not in greeted_names:
                    greeted_names.append(greeted_name)
                for other_seg in segments:
                    other_spk = other_seg.get("speaker", "")
                    if other_spk and other_spk != spk and other_spk not in speaker_map:
                        speaker_map[other_spk] = greeted_name
                        break

    if greeted_names:
        speaker_map["_interlocutor"] = greeted_names[0]

    return speaker_map


def clean_task_description(task: str) -> str:
    """
    Làm sạch nội dung mô tả công việc, viết hoa chữ cái đầu và loại bỏ rác từ,
    loại bỏ các cụm thời gian / deadline ở cuối câu để trả về hành động thuần túy.
    """
    if not task:
        return ""

    cleaned = task.strip()

    # 1. Loại bỏ các từ đệm, trợ từ cuối câu: à, ạ, nhé, nha, nhé em, nhé anh...
    cleaned = re.sub(r'[\s,.!?]+(nhé|nha|ạ|à|ơi|đi|nhé em|nhé anh|nhe|được không|giúp anh|giúp em)[\s,.!?]*$', '', cleaned, flags=re.IGNORECASE)

    # 2. Loại bỏ các mệnh đề nộp/gửi/deadline ở cuối task:
    # Ví dụ: "và gửi trước thứ tư tuần sau", "và nộp trước ngày mai", "trước ngày 22 tháng 11"
    cleaned = re.sub(r'[\s,]+(?:và\s+)?(?:gửi|nộp|hoàn\s+thành|xong)?\s*(?:trước|vào|đến|hạn|deadline)\s+.*$', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s+(?:ngay\s+)?(?:trong\s+)?(?:ngày\s+)?(?:hôm\s+nay|ngày\s+mai|hôm\s+qua|tuần\s+này|tuần\s+sau|tháng\s+này|tháng\s+sau)[\s,.!?]*$', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s+(?:trước|vào|đến)\s+(?:\d{1,2}h|\d{1,2}\s*giờ|thứ\s+[2-7]|thứ\s+(?:hai|ba|tư|năm|sáu|bảy)|chủ\s+nhật|ngày\s+\d{1,2}(?:\s*[\/\-]\s*\d{1,2}|(?:\s+tháng\s+\d{1,2})?))[\s\w]*$', '', cleaned, flags=re.IGNORECASE)

    # 3. Xóa các tiền tố thừa ở đầu câu
    cleaned = re.sub(r'^(?:sẽ|cần|phải|hãy|vui lòng|nhờ)\s+', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'^(?:nhắc\s+)?([A-ZÀ-Ỹa-zà-ỹ]+)\s+(?:hoàn\s+thành|làm|nộp|chuẩn\s+bị)\s+', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'^(?:cho\s+)?([A-ZÀ-Ỹa-zà-ỹ]+)\s+(?:hoàn\s+thành|làm|nộp|chuẩn\s+bị)\s+', '', cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip(" ,.:;-")

    # 4. Kiểm tra nếu task chỉ chứa toàn từ thời gian thuần túy hoặc quá ngắn: loại bỏ
    if re.search(r'^(?:\d{1,2}\s*(?:giờ|h)|\d{1,2}[\/\-]\d{1,2}|hôm nay|ngày mai|chiều mai|sáng mai)[\s\wàáạảã]*$', cleaned, re.IGNORECASE):
        return ""
    if len(cleaned.split()) < 2:
        return ""

    # Viết hoa chữ cái đầu
    return cleaned[0].upper() + cleaned[1:] if cleaned else ""


def extract_per_and_temporal(
    text: str,
    speaker: Optional[str] = None,
    speaker_map: Optional[Dict[str, str]] = None,
    base_date: Optional[Any] = None,
    device: Optional[str] = None
) -> Dict[str, Any]:
    """
    Bóc tách đồng thời Tên người (PER), Thời gian (DATETIME/TIME) và Hành động giao việc.
    """
    if not text or not text.strip():
        return {
            "text": "",
            "speaker": speaker,
            "persons": [],
            "assignee": None,
            "temporal_entities": [],
            "deadline_raw": None,
            "deadline_date": None,
            "deadline_iso": None,
            "has_action": False,
            "action_triggers": [],
            "task_clause": ""
        }

    spk_map = speaker_map or {}
    friendly_speaker = spk_map.get(speaker, speaker)

    # Chuẩn hóa văn bản trước khi bóc tách
    text = normalize_asr_meeting_text(text)

    # 1. Bóc tách thực thể Tên người (PER)
    raw_persons = extract_persons(text, device=device)
    detected_persons = []
    for p in raw_persons:
        cleaned = clean_person_name(p["word"])
        if cleaned:
            detected_persons.append({
                "raw_word": p["word"],
                "name": cleaned,
                "score": p["score"],
                "start": p["start"],
                "end": p["end"]
            })

    # 2. Bóc tách thực thể Thời gian (DATETIME và TIME)
    temporal_entities = extract_time_entities(text)

    # 3. Quét từ khóa hành động giao việc
    action_triggers = detect_action_triggers(text)
    has_action = len(action_triggers) > 0
    raw_task_clause = extract_task_clause(text, action_triggers) if has_action else text

    # Khởi tạo người phụ trách và nội dung việc
    assignee = None
    task_clause = ""

    # Cấu trúc 3.1: "Còn phần <X>, anh sẽ giao cho <Y> hoàn thành..."
    m_con_phan = re.search(r'(?:còn\s+)?phần\s+([^,]+),\s*(?:anh|chị|em|tôi)?\s*sẽ\s+giao\s+cho\s+([A-ZÀ-Ỹa-zà-ỹ]+)', text, re.IGNORECASE)
    if m_con_phan:
        task_clause = clean_task_description(m_con_phan.group(1).strip())
        assignee = clean_person_name(m_con_phan.group(2).strip())

    # Cấu trúc 3.2: "nhắc <Tên> chuẩn bị/làm <Task>..."
    if not task_clause:
        m_nhac = re.search(r'nhắc\s+([A-ZÀ-Ỹa-zà-ỹ]+)\s+(chuẩn\s+bị\s+[^,.;]+|làm\s+[^,.;]+)', text, re.IGNORECASE)
        if m_nhac:
            assignee = clean_person_name(m_nhac.group(1).strip())
            task_clause = clean_task_description(m_nhac.group(2).strip())

    if not task_clause:
        task_clause = clean_task_description(raw_task_clause)

    # 4. Xác định Người phụ trách (Assignee) nếu chưa có từ cấu trúc đặc biệt:
    if not assignee and speaker:
        other_speaker_name = spk_map.get("Người nói B") or spk_map.get("_interlocutor")

        # Trường hợp 4.1: Người nói giao việc cho người đối diện: "em phụ trách...", "em làm..."
        if re.search(r'\bem\s+(?:phụ\s+trách|chịu\s+trách\s+nhiệm|làm|nộp|gửi)\b', text, re.IGNORECASE):
            if speaker in ("Người nói A", spk_map.get("Người nói A")):
                assignee = other_speaker_name or "Người nhận việc"
            else:
                assignee = other_speaker_name or friendly_speaker

        elif re.search(r'\b(?:em|tôi|mình|tớ)\s+sẽ\s+(?:tổng\s+hợp|làm|nộp|gửi|hoàn\s+thành)\b', text, re.IGNORECASE):
            if speaker in ("Người nói B", spk_map.get("Người nói B")):
                assignee = spk_map.get("Người nói B") or other_speaker_name or friendly_speaker
            elif speaker in ("Người nói A", spk_map.get("Người nói A")):
                assignee = spk_map.get("Người nói A") or friendly_speaker
            else:
                assignee = other_speaker_name or friendly_speaker

    # Trường hợp 4.2: Có từ khóa "giao cho <Tên>" hoặc "cho <Tên>"
    if not assignee:
        m_assign_to = re.search(r'(?:giao\s+cho|cho)\s+([A-ZÀ-Ỹa-zà-ỹ]+)', text, re.IGNORECASE)
        if m_assign_to:
            candidate_name = clean_person_name(m_assign_to.group(1).strip())
            for p in detected_persons:
                if p["name"] and p["name"].lower() == candidate_name.lower():
                    candidate_name = p["name"]
                    break
            assignee = candidate_name

    # Trường hợp 4.3: Tên người đứng trước từ khóa "phụ trách", "chịu trách nhiệm"
    if not assignee and detected_persons:
        for p in detected_persons:
            if p["name"] and re.search(re.escape(p["raw_word"]) + r'\s+(?:phụ\s+trách|chịu\s+trách\s+nhiệm|làm|nộp)', text, re.IGNORECASE):
                assignee = p["name"]
                break

    # Nếu vẫn chưa có và phát hiện được tên người hợp lệ trong câu
    if not assignee and detected_persons:
        valid_persons = [p["name"] for p in detected_persons if p["name"]]
        if valid_persons:
            assignee = valid_persons[0]

    # Fallback cuối cùng
    if not assignee and speaker:
        assignee = friendly_speaker or "Chưa phân công"

    # Chuẩn hóa tên assignee
    assignee = clean_person_name(assignee) if assignee else "Chưa phân công"

    # 5. Xác định Mốc thời hạn (Deadline Raw):
    deadline_raw = None

    # Tìm cụm sau từ "trước"
    m_before = re.search(r'trước\s+([^,.;]+)', text, re.IGNORECASE)
    if m_before:
        candidate_phrase = m_before.group(1).strip()
        candidate_phrase = re.sub(r'[\s,.!?]+(nhé|nha|ạ|à|ơi|đi)[\s,.!?]*$', '', candidate_phrase, flags=re.IGNORECASE).strip()
        parsed = parse_vietnamese_date(candidate_phrase, base_date=base_date)
        if parsed:
            deadline_raw = candidate_phrase

    # Nếu chưa tìm thấy cụm sau "trước", tìm trong các thực thể thời gian
    if not deadline_raw and temporal_entities:
        for temp in temporal_entities:
            parsed = parse_vietnamese_date(temp["word"], base_date=base_date)
            if parsed:
                deadline_raw = temp["word"]
                break
        if not deadline_raw:
            deadline_raw = temporal_entities[0]["word"]

    # 6. Chuẩn hóa ngày deadline về định dạng ISO YYYY-MM-DD
    deadline_date = None
    deadline_iso = None
    if deadline_raw:
        deadline_date = parse_vietnamese_date(deadline_raw, base_date=base_date)
        if deadline_date:
            deadline_iso = deadline_date.strftime("%Y-%m-%d")

    return {
        "text": text,
        "speaker": speaker,
        "persons": detected_persons,
        "assignee": assignee,
        "temporal_entities": temporal_entities,
        "deadline_raw": deadline_raw,
        "deadline_date": deadline_date,
        "deadline_iso": deadline_iso,
        "has_action": has_action,
        "action_triggers": action_triggers,
        "task_clause": task_clause
    }


def extract_action_items_from_segments(
    segments: List[Dict[str, Any]],
    base_date: Optional[Any] = None,
    device: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Trích xuất toàn bộ danh sách Action Items (việc cần làm) từ các đoạn hội thoại của cuộc họp:
    1. Tự động ánh xạ Người nói A, Người nói B thành tên thật (Tuấn, Lan...).
    2. Lọc các câu thoại có chứa từ khóa giao việc hoặc cam kết thời hạn.
    3. Bóc tách Người nhận việc (Assignee), Mô tả công việc, Hạn chót dạng Raw và dạng Chuẩn hóa (YYYY-MM-DD).
    4. Khử trùng lặp giữa các câu thoại liên tiếp.
    """
    if not segments:
        return []

    # 1. Suy luận tên người nói
    speaker_map = resolve_meeting_speaker_names(segments)

    action_items = []
    seen_tasks = set()

    for seg in segments:
        text = normalize_asr_meeting_text(seg.get("text", "")).strip()
        speaker = seg.get("speaker", "Người nói A")

        # Bỏ qua các câu quá ngắn (dưới 4 từ)
        if len(text.split()) < 4:
            continue

        # Bỏ qua các câu báo cáo công việc ĐÃ hoàn thành trong quá khứ
        if re.search(r'\b(?:vừa\s+hoàn\s+thành|đã\s+hoàn\s+thành|đã\s+xong|đã\s+hoàn\s+tất)\b', text, re.IGNORECASE):
            continue

        # Kiểm tra xem có từ khóa hành động hoặc tín hiệu deadline không
        has_action = has_action_keyword(text)
        has_dl = has_deadline_signal(text)

        if not (has_action or has_dl):
            continue

        # Phân tích thực thể chi tiết
        info = extract_per_and_temporal(
            text=text,
            speaker=speaker,
            speaker_map=speaker_map,
            base_date=base_date,
            device=device
        )

        task_desc = info["task_clause"]
        if not task_desc or len(task_desc.split()) < 2:
            continue

        # Nếu nội dung task chỉ toàn là từ chỉ thời gian (ví dụ: '17 giờ chiều mai', 'ngày mai à'), bỏ qua
        if re.search(r'^(?:\d{1,2}\s*(?:giờ|h)|\d{1,2}[\/\-]\d{1,2}|hôm nay|ngày mai|chiều mai|sáng mai)[\s\wàáạảã]*$', task_desc, re.IGNORECASE):
            continue

        # Xử lý câu phản hồi xác nhận từ người nhận việc ngay sau câu giao việc:
        # Ví dụ: Câu trước Tuấn giao cho Lan gửi báo cáo tài chính / Phong giao cho Thảo làm kịch bản.
        # Câu sau người nhận nói: "Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16h chiều thứ tư tuần sau à"
        # -> Bổ sung deadline cụ thể cho công việc đã giao, không tạo thêm item thừa trùng lặp.
        is_acknowledgment = bool(re.search(r'^(?:dạ\s+)?(?:vâng|em\s+hiểu|được\s+ạ|ok)', text, re.IGNORECASE))
        if is_acknowledgment and action_items:
            same_assignee = (info["assignee"] == action_items[-1]["assignee"]) or (
                action_items[-1]["assignee"] in (speaker_map.get("Người nói B"), speaker_map.get("_interlocutor"))
            )
            task_overlap = any(
                kw in task_desc.lower() and kw in action_items[-1]["task_description"].lower()
                for kw in ["kịch bản", "báo cáo", "tài chính", "dữ liệu", "hệ thống", "banner", "giao diện", "tiến độ"]
            )
            is_new_third_party = bool(re.search(r'(?:nhắc|cho|giao cho)\s+[A-ZÀ-Ỹa-zà-ỹ]+', text, re.IGNORECASE))
            if not is_new_third_party and (same_assignee or task_overlap or len(task_desc.split()) < 3):
                if info.get("deadline_raw"):
                    action_items[-1]["deadline_raw"] = info["deadline_raw"]
                    action_items[-1]["deadline_date"] = info["deadline_date"]
                    action_items[-1]["deadline_iso"] = info["deadline_iso"]
                continue

        # Khử trùng lặp theo task description (chuẩn hóa chữ thường)
        task_key = task_desc.lower()
        if task_key in seen_tasks:
            continue
        seen_tasks.add(task_key)

        action_items.append({
            "assignee": info["assignee"] or "Chưa phân công",
            "task_description": task_desc,
            "deadline_raw": info["deadline_raw"],
            "deadline_date": info["deadline_date"],
            "deadline_iso": info["deadline_iso"],
            "status": "TODO",
            "segment_id": seg.get("id"),
            "speaker": speaker
        })

    return action_items
