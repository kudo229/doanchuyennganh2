import re
import calendar
from datetime import date, datetime, timedelta
from typing import Optional, Union

# Bảng ánh xạ các thứ trong tiếng Việt sang số nguyên (0 = Thứ Hai, ..., 6 = Chủ Nhật)
WEEKDAY_MAP = {
    "hai": 0, "2": 0, "thứ hai": 0, "thứ 2": 0,
    "ba": 1, "3": 1, "thứ ba": 1, "thứ 3": 1,
    "tư": 2, "4": 2, "thứ tư": 2, "thứ 4": 2,
    "năm": 3, "5": 3, "thứ năm": 3, "thứ 5": 3,
    "sáu": 4, "6": 4, "thứ sáu": 4, "thứ 6": 4,
    "bảy": 5, "7": 5, "thứ bảy": 5, "thứ 7": 5,
    "chủ nhật": 6, "cn": 6
}


def parse_vietnamese_date(
    phrase: str,
    base_date: Optional[Union[date, datetime]] = None
) -> Optional[date]:
    """
    Chuyển đổi một cụm từ chỉ ngày tháng/thời hạn tiếng Việt thành đối tượng datetime.date.
    
    Hỗ trợ:
      1. Ngày cụ thể: '15/11', '15-11-2026', 'ngày 15 tháng 11', 'ngày 20/11'
      2. Ngày tương đối: 'hôm nay', 'ngày mai', 'chiều mai', 'ngày kia', 'ngày mốt'
      3. Thứ trong tuần: 'thứ Sáu tuần sau', 'thứ Hai tới', 'thứ 6 này', 'chủ nhật'
      4. Cuối tuần / Cuối tháng: 'cuối tuần này', 'cuối tuần sau', 'đầu tuần sau', 'cuối tháng'

    Parameters
    ----------
    phrase : str
        Cụm từ thời gian tiếng Việt (ví dụ: 'thứ Sáu tuần sau', 'ngày mai', '15/11').
    base_date : date | datetime, optional
        Ngày mốc tham chiếu (thường là ngày diễn ra cuộc họp). Mặc định là ngày hôm nay.

    Returns
    -------
    date | None
        Đối tượng date tương ứng hoặc None nếu không nhận diện được.
    """
    if not phrase or not phrase.strip():
        return None

    if base_date is None:
        ref_date = date.today()
    elif isinstance(base_date, datetime):
        ref_date = base_date.date()
    else:
        ref_date = base_date

    text = phrase.strip().lower()

    # =========================================================================
    # TRƯỜNG HỢP 1: NGÀY/THÁNG SỐ CỤ THỂ (ƯU TIÊN CAO NHẤT)
    # Ví dụ: "15/11/2026", "15-11-2026", "15/11", "ngày 15 tháng 11"
    # =========================================================================

    # 1.1: Ngày X tháng Y (năm Z)
    m_month_str = re.search(r'ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})(?:\s+năm\s+(\d{4}))?', text)
    if m_month_str:
        day = int(m_month_str.group(1))
        month = int(m_month_str.group(2))
        year = int(m_month_str.group(3)) if m_month_str.group(3) else ref_date.year
        try:
            return date(year, month, day)
        except ValueError:
            pass

    # 1.2: Định dạng d/m/y hoặc d-m-y: "15/11/2026", "15/11"
    m_slash = re.search(r'\b(\d{1,2})[\/\-](\d{1,2})(?:[\/\-](\d{2,4}))?\b', text)
    if m_slash:
        day = int(m_slash.group(1))
        month = int(m_slash.group(2))
        raw_year = m_slash.group(3)
        if raw_year:
            year = int(raw_year) if len(raw_year) == 4 else 2000 + int(raw_year)
        else:
            year = ref_date.year
        try:
            return date(year, month, day)
        except ValueError:
            pass

    # 1.3: "ngày X" (trong tháng hiện tại)
    m_day_only = re.search(r'ngày\s+(\d{1,2})\b', text)
    if m_day_only:
        day = int(m_day_only.group(1))
        try:
            return date(ref_date.year, ref_date.month, day)
        except ValueError:
            pass

    # =========================================================================
    # TRƯỜNG HỢP 2: CÁC NGÀY TƯƠNG ĐỐI
    # Ví dụ: "hôm nay", "ngày mai", "chiều mai", "ngày kia"
    # =========================================================================
    if re.search(r'\b(?:hôm\s+nay|chiều\s+nay|tối\s+nay|sáng\s+nay|trong\s+hôm\s+nay)\b', text):
        return ref_date

    if re.search(r'\b(?:ngày\s+mai|sáng\s+mai|chiều\s+mai|tối\s+mai|trưa\s+mai|hôm\s+sau)\b', text):
        return ref_date + timedelta(days=1)

    if re.search(r'\b(?:ngày\s+kia|ngày\s+mốt)\b', text):
        return ref_date + timedelta(days=2)

    if re.search(r'\b(?:hôm\s+qua)\b', text):
        return ref_date - timedelta(days=1)

    # =========================================================================
    # TRƯỜNG HỢP 3: THỨ TRONG TUẦN KÈM BỘ BỔ NGHĨA (TUẦN NÀY, TUẦN SAU, TỚI)
    # Ví dụ: "thứ Sáu tuần sau", "thứ Hai tới", "chủ nhật này"
    # =========================================================================
    weekday_match = re.search(r'(?:thứ\s+([2-7]|hai|ba|tư|năm|sáu|bảy)|chủ\s+nhật|cn)', text)
    if weekday_match:
        # Xác định thứ mục tiêu
        matched_part = weekday_match.group(1) or "chủ nhật"
        target_wd = WEEKDAY_MAP.get(matched_part.lower(), 4)

        # Kiểm tra xem có nói rõ "tuần sau", "tuần tới", "tuần này" không
        if "tuần sau" in text or "tuần tới" in text:
            # Thứ của tuần kế tiếp
            # Thứ Hai của tuần kế tiếp = ref_date + (7 - ref_date.weekday())
            next_monday = ref_date + timedelta(days=(7 - ref_date.weekday()))
            return next_monday + timedelta(days=target_wd)

        if "tuần này" in text or "này" in text:
            # Thứ của tuần này
            this_monday = ref_date - timedelta(days=ref_date.weekday())
            return this_monday + timedelta(days=target_wd)

        # Nếu chỉ nói "thứ Sáu tới" hoặc "thứ Sáu" mà không nói rõ tuần:
        # Lấy ngày thứ X gần nhất ở tương lai
        days_ahead = target_wd - ref_date.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return ref_date + timedelta(days=days_ahead)

    # =========================================================================
    # TRƯỜNG HỢP 4: ĐẦU TUẦN, CUỐI TUẦN, CUỐI THÁNG
    # =========================================================================
    if re.search(r'cuối\s+tuần\s+(?:sau|tới)', text):
        # Chủ Nhật tuần sau
        next_monday = ref_date + timedelta(days=(7 - ref_date.weekday()))
        return next_monday + timedelta(days=6)

    if re.search(r'cuối\s+tuần(?:\s+này)?', text):
        # Chủ Nhật tuần này
        this_monday = ref_date - timedelta(days=ref_date.weekday())
        return this_monday + timedelta(days=6)

    if re.search(r'đầu\s+tuần\s+(?:sau|tới)', text):
        # Thứ Hai tuần sau
        return ref_date + timedelta(days=(7 - ref_date.weekday()))

    if re.search(r'cuối\s+tháng(?:\s+này)?', text):
        # Ngày cuối cùng của tháng này
        _, last_day = calendar.monthrange(ref_date.year, ref_date.month)
        return date(ref_date.year, ref_date.month, last_day)

    if re.search(r'cuối\s+tháng\s+(?:sau|tới)', text):
        # Ngày cuối cùng của tháng sau
        year = ref_date.year + (1 if ref_date.month == 12 else 0)
        month = 1 if ref_date.month == 12 else ref_date.month + 1
        _, last_day = calendar.monthrange(year, month)
        return date(year, month, last_day)

    return None


def parse_vietnamese_date_to_iso(
    phrase: str,
    base_date: Optional[Union[date, datetime]] = None
) -> Optional[str]:
    """
    Chuyển đổi cụm từ thời gian tiếng Việt thành chuỗi định dạng chuẩn ISO 'YYYY-MM-DD'.
    Ví dụ:
      'thứ Sáu ngày 15/11' (năm 2026) -> '2026-11-15'
      'ngày mai' (nếu hôm nay 08/11/2026) -> '2026-11-09'
    """
    dt = parse_vietnamese_date(phrase, base_date=base_date)
    return dt.strftime("%Y-%m-%d") if dt else None

