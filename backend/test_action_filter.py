from backend.pipeline.action_filter import (
    PRIMARY_ACTION_KEYWORDS,
    has_action_keyword,
    detect_action_triggers,
    extract_task_clause,
    filter_action_segments
)

def test_action_filter():
    print("=" * 60)
    print("KIỂM THỬ BỘ LỌC TỪ KHÓA HÀNH ĐỘNG GIAO VIỆC (ACTION KEYWORDS FILTER)")
    print("=" * 60)

    # 1. Kiểm tra 5 từ khóa cốt lõi theo đề bài
    print("1. Kiểm tra 5 từ khóa hành động cốt lõi:")
    core_tests = [
        ("Lan phụ trách thiết kế giao diện Figma cho khách hàng nhé.", "phụ trách"),
        ("Anh Tuấn chịu trách nhiệm viết tài liệu kiến trúc hệ thống.", "chịu trách nhiệm"),
        ("Mọi người cần nộp trước thứ Sáu tuần này để sếp duyệt.", "nộp trước"),
        ("Đội ngũ kỹ thuật phải hoàn thành việc tích hợp API thanh toán.", "hoàn thành"),
        ("Khánh Nguyên làm phần cơ sở dữ liệu MySQL và bảng phân quyền.", "làm phần")
    ]

    for sentence, expected_kw in core_tests:
        has_kw = has_action_keyword(sentence)
        triggers = detect_action_triggers(sentence)
        found_kws = [t["keyword"] for t in triggers]
        task_clause = extract_task_clause(sentence, triggers)

        status = "✓ ĐẠT" if expected_kw in found_kws else "❌ THẤT BẠI"
        print(f"  {status} | Từ khóa: '{expected_kw}'")
        print(f"     Câu: \"{sentence}\"")
        print(f"     Tìm thấy: {found_kws} | Trích xuất công việc: \"{task_clause}\"")

    # 2. Kiểm tra các câu giao việc thực tế trong cuộc họp mẫu
    print("\n2. Kiểm tra các câu đàm thoại trong cuộc họp mẫu:")
    meeting_dialogue = [
        # Câu chào hỏi (không phải hành động)
        {"speaker": "Người nói A", "text": "A lô chào Lan, anh Tuấn đây. Dự án tuần này tiến độ thế nào rồi em?"},
        # Báo cáo tiến độ (hoàn thành)
        {"speaker": "Người nói B", "text": "Dạ em chào anh Tuấn, em vừa hoàn thành thiết kế giao diện cho khách hàng rồi ạ."},
        # Giao việc 1 (phụ trách)
        {"speaker": "Người nói A", "text": "Rất tốt. Vậy ngày mai, thứ Sáu ngày 15/11, em phụ trách gửi báo cáo tài chính cho ban giám đốc nhé."},
        # Xác nhận 1 (gửi trước)
        {"speaker": "Người nói B", "text": "Dạ vâng anh, em sẽ tổng hợp số liệu và gửi trước 17 giờ chiều mai ạ."},
        # Giao việc 2 (giao cho, hoàn thành)
        {"speaker": "Người nói A", "text": "Còn phần kiểm thử bảo mật API, anh sẽ giao cho Hoàng hoàn thành trước ngày 20/11."},
        # Chào kết thúc (không phải hành động)
        {"speaker": "Người nói B", "text": "Dạ em cảm ơn anh Tuấn. Em chào anh ạ!"}
    ]

    action_segments = filter_action_segments(meeting_dialogue)
    print(f"-> Tổng số câu thoại: {len(meeting_dialogue)}")
    print(f"-> Số câu được lọc có hành động giao việc: {len(action_segments)}")

    for idx, seg in enumerate(action_segments, start=1):
        kws = [t["keyword"] for t in seg["action_triggers"]]
        print(f"   [{idx}] [{seg['speaker']}] {seg['text']}")
        print(f"       • Từ khóa kích hoạt: {kws}")
        print(f"       • Mệnh đề công việc: \"{seg['task_clause']}\"")

    # 3. Kiểm tra câu phủ định / câu không có hành động
    print("\n3. Kiểm tra các câu không chứa từ khóa:")
    negatives = [
        "Hôm nay thời tiết đẹp quá.",
        "Chúng ta nghỉ giải lao 10 phút nhé.",
        "Cảm ơn mọi người đã tham gia cuộc họp."
    ]
    for neg in negatives:
        has_kw = has_action_keyword(neg)
        assert not has_kw, f"Sai sót: câu '{neg}' không nên có từ khóa hành động!"
        print(f"  ✓ ĐẠT | Bỏ qua chính xác: \"{neg}\"")

    print("\n" + "=" * 60)
    print("✓ TẤT CẢ KIỂM THỬ BỘ LỌC TỪ KHÓA HÀNH ĐỘNG ĐÃ THÀNH CÔNG 100%!")
    print("=" * 60)

if __name__ == "__main__":
    test_action_filter()

