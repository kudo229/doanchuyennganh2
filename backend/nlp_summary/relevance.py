"""Conservative social-only filter; never edits the transcript or its offsets."""
import re
import unicodedata

SOCIAL = re.compile(r'(?:a\s*l[oô](?:,?\s+chào(?:\s+\w+){1,3})?|(?:dạ\s+)?(?:em\s+)?chào(?:\s+\w+){1,4}|(?:anh|chị|em)\s+\w+(?:\s+\w+)?\s+đây|tốt lắm|tuyệt vời(?:,?\s+cảm ơn(?:\s+\w+){1,4})?|(?:dạ\s+)?(?:em\s+)?cảm ơn(?:\s+\w+){1,4}|mọi người (?:có )?nghe rõ(?: không)?)\s*[.!?…]*')
CONTENT = re.compile(r'(?:hoàn thành|khảo sát|báo cáo|kịch bản|máy chủ|banner|phụ trách|chịu trách nhiệm|thống nhất|quyết định|chưa|không|nhưng|trước|ngày|hạn|giao|gửi|nộp|kiểm thử|kiểm tra|đổi|hủy|dời|tiến độ|dự án|chiến dịch)')
PROGRESS = re.compile(r'(?:đã|vừa)\s+(?:hoàn thành|xong|gửi|nộp|kiểm tra|chốt)|chưa\s+(?:hoàn thành|xong|nhận|được duyệt)|đang\s+(?:thực hiện|triển khai|kiểm thử)')

def is_social_only(text):
    text=' '.join(unicodedata.normalize('NFC',text).casefold().split())
    if re.fullmatch(r'chúc (?:anh|chị|em|bạn|mọi người) (?:một )?ngày (?:làm việc )?(?:vui vẻ|hiệu quả)[.!…]*',text):
        return True
    if re.fullmatch(r'em chào (?:anh|chị)(?: nha| ạ)?[.!…]*',text):
        return True
    return bool(len(text.split()) <= 24 and SOCIAL.fullmatch(text) and not CONTENT.search(text))

def is_progress(text):
    return bool(PROGRESS.search(unicodedata.normalize('NFC',text).casefold()))
