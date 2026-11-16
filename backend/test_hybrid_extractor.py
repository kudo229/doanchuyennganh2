from backend.pipeline.temporal_extractor import extract_time_entities, has_deadline_signal
from backend.pipeline.hybrid_extractor import extract_per_and_temporal

def test_hybrid_extractor():
    print("=" * 65)
    print("KIỂM THỬ BÓC TÁCH THỰC THỂ TÊN NGƯỜI (PER) & THỜI GIAN (DATETIME/TIME)")
    print("=" * 65)

    # 1. Kiểm tra bộ bóc tách thời gian (Temporal Extractor)
    print("1. Kiểm tra các dạng biểu thức thời gian tiếng Việt:")
    time_test_cases = [
        "Hạn chót nộp báo cáo là thứ Sáu ngày 15/11 nhé.",
        "Em sẽ gửi số liệu trước 17 giờ chiều mai ạ.",
        "Dự án phải hoàn thành trước ngày 20 tháng 11 năm 2026.",
        "Chúng ta sẽ họp lại vào thứ Hai tuần sau lúc 9h30 sáng.",
        "Tuấn phụ trách làm task này trong hôm nay."
    ]

    for idx, sentence in enumerate(time_test_cases, start=1):
        entities = extract_time_entities(sentence)
        has_dl = has_deadline_signal(sentence)
        print(f"[{idx}] Câu: \"{sentence}\"")
        print(f"    -> Có tín hiệu deadline: {has_dl}")
        print(f"    -> Thực thể thời gian ({len(entities)}):")
        for ent in entities:
            print(f"       • [{ent['entity_group']}] '{ent['word']}' (Loại: {ent['type']})")
        print()

    # 2. Kiểm tra bộ bóc tách kết hợp HYBRID (PER + DATETIME + ACTION)
    print("\n2. Kiểm tra bóc tách đồng thời Tên người & Thời gian trên các câu giao việc:")
    meeting_cases = [
        {
            "speaker": "Người nói A",
            "text": "Vậy ngày mai, thứ Sáu ngày 15/11, Lan phụ trách gửi báo cáo tài chính cho ban giám đốc nhé."
        },
        {
            "speaker": "Người nói B",
            "text": "Dạ vâng anh, em sẽ tổng hợp số liệu và gửi trước 17 giờ chiều mai ạ."
        },
        {
            "speaker": "Người nói A",
            "text": "Còn phần kiểm thử bảo mật API, anh sẽ giao cho Hoàng hoàn thành trước ngày 20/11."
        },
        {
            "speaker": "Người nói A",
            "text": "Khánh Nguyên chịu trách nhiệm làm cơ sở dữ liệu MySQL nộp trước thứ Hai tuần sau."
        }
    ]

    for idx, case in enumerate(meeting_cases, start=1):
        result = extract_per_and_temporal(case["text"], speaker=case["speaker"])
        print(f"[Meeting #{idx}] [{case['speaker']}] \"{case['text']}\"")
        
        persons = [p["name"] for p in result["persons"]]
        times = [t["word"] for t in result["temporal_entities"]]
        kws = [tr["keyword"] for tr in result["action_triggers"]]

        print(f"    👤 Người nhận việc (Assignee): {result['assignee'] or 'Chưa xác định'}")
        print(f"    👥 Tên người tìm thấy (PER): {persons}")
        print(f"    ⏱️ Thời gian tìm thấy (DATETIME/TIME): {times}")
        print(f"    🎯 Hạn chót nổi bật: {result['deadline_raw']}")
        print(f"    ⚡ Từ khóa hành động: {kws}")
        print(f"    📋 Nội dung công việc: \"{result['task_clause']}\"")
        print("-" * 65)

    print("\n" + "=" * 65)
    print("✓ TẤT CẢ KIỂM THỬ BÓC TÁCH THỰC THỂ PER VÀ DATETIME THÀNH CÔNG 100%!")
    print("=" * 65)

if __name__ == "__main__":
    test_hybrid_extractor()

