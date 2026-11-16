import re
from typing import List, Dict, Any, Optional

# 1. Các biểu thức chính quy (Regex) bắt các mẫu ngày tháng, thứ trong tuần tiếng Việt
DATE_PATTERNS = [
    # Thứ trong tuần kết hợp ngày tháng: "thứ Sáu ngày 15/11", "thứ 6 ngày 15 tháng 11"
    r'(?:thứ\s+(?:[2-7]|hai|ba|tư|năm|sáu|bảy)|chủ\s+nhật)\s*,?\s*ngày\s+\d{1,2}(?:\s*[\/\-]\s*\d{1,2}|\s+tháng\s+\d{1,2})(?:\s*[\/\-]\s*\d{4}|\s+năm\s+\d{4})?',

    # Ngày X tháng Y (năm Z): "ngày 15 tháng 11", "ngày 20 tháng 11 năm 2026"
    r'ngày\s+\d{1,2}\s+tháng\s+\d{1,2}(?:\s+năm\s+\d{4})?',

    # Định dạng số: "15/11/2026", "15-11-2026", "ngày 15/11", "ngày 20/11"
    r'(?:ngày\s+)?\b\d{1,2}[\/\-]\d{1,2}(?:[\/\-]\d{2,4})?\b',

    # Chỉ có ngày: "ngày 15", "ngày 20"
    r'ngày\s+\d{1,2}\b',

    # Thứ trong tuần kèm phạm vi tương đối: "thứ Sáu tuần sau", "thứ Hai tuần này", "thứ 6 tới", "chủ nhật này"
    r'(?:thứ\s+(?:[2-7]|hai|ba|tư|năm|sáu|bảy)|chủ\s+nhật)(?:\s+(?:tuần\s+(?:này|sau|tới)|này|sau|tới))?'
]

# 2. Các cụm từ chỉ ngày tương đối trong tiếng Việt
RELATIVE_DATE_PATTERNS = [
    r'\b(?:hôm\s+nay|chiều\s+nay|tối\s+nay|sáng\s+nay|trưa\s+nay)\b',
    r'\b(?:ngày\s+mai|sáng\s+mai|chiều\s+mai|tối\s+mai|trưa\s+mai)\b',
    r'\b(?:ngày\s+kia|ngày\s+mốt)\b',
    r'\b(?:hôm\s+qua|hôm\s+kia)\b',
    r'\b(?:cuối\s+tuần\s+(?:này|sau|tới)|đầu\s+tuần\s+(?:này|sau|tới))\b',
    r'\b(?:tuần\s+(?:này|sau|tới))\b',
    r'\b(?:cuối\s+tháng\s+(?:này|sau|tới)|đầu\s+tháng\s+(?:này|sau|tới))\b',
    r'\b(?:tháng\s+(?:này|sau|tới))\b'
]

# 3. Các cụm từ chỉ mốc giờ giấc (TIME)
TIME_PATTERNS = [
    # Giờ kèm phút: "17 giờ 30", "17h30", "17:30", "5 giờ 30 phút"
    r'\b\d{1,2}\s*(?:giờ|h|g|:)\s*\d{1,2}(?:\s*(?:phút|p))?(?:\s*(?:sáng|trưa|chiều|tối))?\b',

    # Giờ chẵn: "17 giờ", "17h", "5 giờ chiều", "8 giờ sáng"
    r'\b\d{1,2}\s*(?:giờ|h|g)\b(?:\s*(?:sáng|trưa|chiều|tối))?',

    # Cụm thời gian tương đối theo giờ: "trong hôm nay", "ngay bây giờ"
    r'\b(?:trong\s+ngày\s+hôm\s+nay|ngay\s+trong\s+ngày|trong\s+hôm\s+nay)\b'
]

# 4. Các từ khóa chỉ hạn chót (DEADLINE TRIGGERS)
DEADLINE_PREFIX_PATTERNS = [
    r'\b(?:trước|hạn\s+chót|deadline\s+là|hạn\s+nộp|hạn\s+cuối)\b'
]


def extract_time_entities(text: str) -> List[Dict[str, Any]]:
    """
    Trích xuất toàn bộ các thực thể Thời gian (DATETIME và TIME) trong câu tiếng Việt.

    Parameters
    ----------
    text : str
        Văn bản câu thoại cuộc họp.

    Returns
    -------
    list of dict
        [
            {
                "entity_group": "DATETIME" | "TIME",
                "word": str,
                "start": int,
                "end": int,
                "type": "SPECIFIC_DATE" | "RELATIVE_DATE" | "TIME"
            }
        ]
    """
    if not text or not text.strip():
        return []

    found_spans = []
    text_lower = text.lower()

    # 1. Quét ngày tháng cụ thể (SPECIFIC_DATE / DATETIME)
    for pat in DATE_PATTERNS:
        for m in re.finditer(pat, text_lower):
            start, end = m.start(), m.end()
            # Tránh chồng lấn vị trí đã được tìm thấy
            if not any(s <= start and end <= e for s, e, _ in found_spans):
                found_spans.append((start, end, {
                    "entity_group": "DATETIME",
                    "word": text[start:end].strip(),
                    "start": start,
                    "end": end,
                    "type": "SPECIFIC_DATE"
                }))

    # 2. Quét ngày tương đối (RELATIVE_DATE / DATETIME)
    for pat in RELATIVE_DATE_PATTERNS:
        for m in re.finditer(pat, text_lower):
            start, end = m.start(), m.end()
            if not any(s <= start and end <= e for s, e, _ in found_spans):
                found_spans.append((start, end, {
                    "entity_group": "DATETIME",
                    "word": text[start:end].strip(),
                    "start": start,
                    "end": end,
                    "type": "RELATIVE_DATE"
                }))

    # 3. Quét mốc giờ giấc (TIME)
    for pat in TIME_PATTERNS:
        for m in re.finditer(pat, text_lower):
            start, end = m.start(), m.end()
            if not any(s <= start and end <= e for s, e, _ in found_spans):
                found_spans.append((start, end, {
                    "entity_group": "TIME",
                    "word": text[start:end].strip(),
                    "start": start,
                    "end": end,
                    "type": "TIME"
                }))

    # Ghép các thực thể liền kề (ví dụ: "17 giờ chiều" + "mai" -> "17 giờ chiều mai")
    found_spans.sort(key=lambda x: x[0])
    results = [span_info[2] for span_info in found_spans]
    return results


def has_deadline_signal(text: str) -> bool:
    """
    Kiểm tra xem câu có chứa từ ngữ biểu thị hạn chót (trước, deadline, hạn chót...)
    kết hợp với mốc thời gian hay không.
    """
    if not text:
        return False
    text_lower = text.lower()
    has_prefix = any(re.search(pat, text_lower) for pat in DEADLINE_PREFIX_PATTERNS)
    has_time = len(extract_time_entities(text)) > 0
    return has_prefix and has_time

