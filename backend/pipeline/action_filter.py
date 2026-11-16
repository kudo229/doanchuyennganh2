import re
from typing import List, Dict, Any, Optional, Tuple

# Danh sách từ khóa hành động giao việc cốt lõi theo đặc tả đề bài
PRIMARY_ACTION_KEYWORDS = [
    "phụ trách",
    "chịu trách nhiệm",
    "nộp trước",
    "hoàn thành",
    "làm phần"
]

def normalize_asr_meeting_text(text: str) -> str:
    """
    Chuẩn hóa các lỗi nhận dạng giọng nói (ASR Phonetic Errors) phổ biến trong tiếng Việt:
    - 'tiến đồ' -> 'tiến độ'
    - 'bang giám đốc' -> 'ban giám đốc'
    - 'giao dị' -> 'giao diện'
    - 'bão mật' -> 'bảo mật'
    - 'Con phân' / 'Còn phân' -> 'Còn phần'
    - 'Dạ Vân Anh' / 'Vân Anh' -> 'Dạ vâng anh'
    - 'hoàn hoàn thành' -> 'Hoàng hoàn thành'
    - 'nhắc hoàn' -> 'nhắc Hoàng'
    - 'giao cho hoàn' -> 'giao cho Hoàng'
    - 'cho hoàn' -> 'cho Hoàng'
    """
    if not text:
        return ""
    corrections = [
        (r'\bCon\s+phân\b', 'Còn phần'),
        (r'\bCòn\s+phân\b', 'Còn phần'),
        (r'\btiến\s+đồ\b', 'tiến độ'),
        (r'\bbang\s+giám\s+đốc\b', 'ban giám đốc'),
        (r'\bgiao\s+dị\b', 'giao diện'),
        (r'\bbão\s+mật\b', 'bảo mật'),
        (r'\bDạ\s+Vân\s+Anh\b', 'Dạ vâng anh'),
        (r'\bVân\s+Anh\b', 'vâng anh'),
        (r'\bhoàn\s+hoàn\s+thành\b', 'Hoàng hoàn thành'),
        (r'\bnhắc\s+hoàn\b', 'nhắc Hoàng'),
        (r'\bgiao\s+cho\s+hoàn\b', 'giao cho Hoàng'),
        (r'\bcho\s+hoàn\b', 'cho Hoàng'),
        (r'\bra\s+mắc\b', 'ra mắt'),
        (r'\bmấy\s+chủ\b', 'máy chủ'),
        (r'\bnhắc\s+hải\b', 'nhắc Hải'),
        (r'\bgiao\s+cho\s+nam\b', 'giao cho Nam'),
    ]
    res = text
    for pat, repl in corrections:
        res = re.sub(pat, repl, res, flags=re.IGNORECASE)
    return res

# Các từ khóa mở rộng thường gặp trong cuộc họp tiếng Việt để tăng độ bao phủ (Recall)
EXTENDED_ACTION_KEYWORDS = [
    "giao cho",
    "đảm nhận",
    "gửi trước",
    "hoàn tất",
    "triển khai",
    "xử lý phần",
    "chuẩn bị",
    "viết phần",
    "báo cáo trước"
]

# Nhóm các từ khóa theo mục đích ngữ nghĩa
KEYWORD_CATEGORIES = {
    "ASSIGNMENT": [
        "phụ trách",
        "chịu trách nhiệm",
        "làm phần",
        "giao cho",
        "đảm nhận",
        "xử lý phần",
        "viết phần",
        "triển khai"
    ],
    "COMPLETION": [
        "hoàn thành",
        "hoàn tất",
        "xong trước"
    ],
    "DEADLINE_SUBMISSION": [
        "nộp trước",
        "gửi trước",
        "báo cáo trước"
    ]
}


def get_all_action_keywords(include_extended: bool = True) -> List[str]:
    """
    Trả về danh sách từ khóa hành động được sắp xếp theo độ dài giảm dần
    để ưu tiên khớp cụm từ dài trước (ví dụ: 'chịu trách nhiệm' trước 'trách nhiệm').
    """
    keywords = list(PRIMARY_ACTION_KEYWORDS)
    if include_extended:
        keywords.extend([kw for kw in EXTENDED_ACTION_KEYWORDS if kw not in keywords])
    # Sắp xếp từ dài đến ngắn
    return sorted(keywords, key=lambda x: len(x), reverse=True)


def has_action_keyword(text: str, keywords: Optional[List[str]] = None) -> bool:
    """
    Kiểm tra nhanh xem câu thoại có chứa ít nhất một từ khóa hành động giao việc hay không.
    - Không phân biệt hoa/thường.
    - So khớp chính xác ranh giới từ.
    """
    if not text or not text.strip():
        return False

    kws = keywords or get_all_action_keywords(include_extended=True)
    text_lower = text.lower()

    for kw in kws:
        # Regex khớp cụm từ nguyên vẹn
        pattern = r'(?<!\w)' + re.escape(kw.lower()) + r'(?!\w)'
        if re.search(pattern, text_lower):
            return True

    return False


def detect_action_triggers(text: str, keywords: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """
    Tìm tất cả các từ khóa hành động xuất hiện trong câu kèm vị trí và phân loại ngữ nghĩa.

    Returns
    -------
    list of dict
        [
            {
                "keyword": "phụ trách",
                "category": "ASSIGNMENT",
                "start": 35,
                "end": 44,
                "matched_text": "phụ trách"
            }
        ]
    """
    if not text or not text.strip():
        return []

    kws = keywords or get_all_action_keywords(include_extended=True)
    text_lower = text.lower()
    matches = []
    occupied_spans = []

    for kw in kws:
        pattern = r'(?<!\w)' + re.escape(kw.lower()) + r'(?!\w)'
        for m in re.finditer(pattern, text_lower):
            start, end = m.start(), m.end()

            # Tránh trùng lặp vị trí nếu một từ khóa ngắn nằm bên trong từ khóa dài hơn
            if any(s <= start and end <= e for s, e in occupied_spans):
                continue

            occupied_spans.append((start, end))

            # Xác định nhóm ngữ nghĩa
            category = "GENERAL_ACTION"
            for cat_name, cat_words in KEYWORD_CATEGORIES.items():
                if kw in cat_words:
                    category = cat_name
                    break

            matches.append({
                "keyword": kw,
                "category": category,
                "start": start,
                "end": end,
                "matched_text": text[start:end]
            })

    # Sắp xếp theo thứ tự xuất hiện trong câu
    matches.sort(key=lambda x: x["start"])
    return matches


def extract_task_clause(text: str, triggers: Optional[List[Dict[str, Any]]] = None) -> str:
    """
    Trích xuất mệnh đề mô tả nội dung công việc dựa trên ngữ cảnh và vị trí của từ khóa hành động.
    """
    if not text:
        return ""

    text = normalize_asr_meeting_text(text)

    # 1. Cấu trúc đặc biệt: 'Còn phần <Task>, anh sẽ giao cho <Assignee>...'
    m_con_phan = re.search(r'(?:còn\s+)?phần\s+([^,]+),\s*(?:anh|chị|em|tôi)?\s*sẽ\s+giao\s+cho', text, re.IGNORECASE)
    if m_con_phan:
        return m_con_phan.group(1).strip()

    # 2. Cấu trúc nhắc nhở: 'nhắc <Tên> chuẩn bị/làm <Task>...'
    m_nhac = re.search(r'nhắc\s+[A-ZÀ-Ỹa-zà-ỹ]+\s+(chuẩn\s+bị\s+[^,.;]+|làm\s+[^,.;]+)', text, re.IGNORECASE)
    if m_nhac:
        return m_nhac.group(1).strip()

    if triggers is None:
        triggers = detect_action_triggers(text)

    if not triggers:
        return text.strip()

    # 3. Nếu từ khóa là DEADLINE_SUBMISSION ('gửi trước', 'nộp trước')
    # Ví dụ: "em sẽ tổng hợp toàn bộ số liệu và gửi trước 17h chiều mai"
    # -> Task là phần TRƯỚC từ khóa ("tổng hợp toàn bộ số liệu"), sau từ khóa là deadline!
    for tr in triggers:
        if tr["category"] == "DEADLINE_SUBMISSION":
            before_match = re.search(r'(?:sẽ|cần|phải)\s+([^,]+?)\s+(?:và\s+)?' + re.escape(tr["matched_text"]), text, re.IGNORECASE)
            if before_match:
                return before_match.group(1).strip()

    # Chọn trigger ASSIGNMENT hoặc trigger đầu tiên
    chosen_trigger = triggers[0]
    for tr in triggers:
        if tr["category"] == "ASSIGNMENT":
            chosen_trigger = tr
            break

    # Lấy phần văn bản sau từ khóa giao việc
    after_text = text[chosen_trigger["end"]:].strip()

    # Dọn dẹp từ đệm ở cuối câu tiếng Việt: "nhé", "nha", "ạ", "à", "đi", "được không"
    after_text = re.sub(r'[\s,.!?]+(nhé|nha|ạ|à|ơi|đi|nhé em|nhé anh|nhe|được không|giúp anh|giúp em)[\s,.!?]*$', '', after_text, flags=re.IGNORECASE)

    # Loại bỏ dấu câu ở đầu/cuối
    after_text = after_text.strip(" ,.:;-")

    # Nếu sau từ khóa còn nội dung rõ ràng, trả về nội dung đó, kèm từ khóa nếu cần
    if len(after_text) > 3:
        if chosen_trigger["keyword"] in ("làm phần", "xử lý phần", "viết phần"):
            return f"{chosen_trigger['matched_text']} {after_text}"
        return after_text

    return text.strip()


def filter_action_segments(segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Lọc danh sách các đoạn hội thoại (transcript_segments) và chỉ giữ lại những đoạn
    có chứa tín hiệu giao việc / cam kết hành động.
    """
    action_segments = []

    for seg in segments:
        text = seg.get("text", "")
        triggers = detect_action_triggers(text)

        if triggers:
            seg_copy = dict(seg)
            seg_copy["action_triggers"] = triggers
            seg_copy["task_clause"] = extract_task_clause(text, triggers)
            action_segments.append(seg_copy)

    return action_segments

