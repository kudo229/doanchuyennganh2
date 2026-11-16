from datetime import date
from backend.pipeline.temporal_parser import parse_vietnamese_date, parse_vietnamese_date_to_iso

def test_temporal_parser():
    print("=" * 65)
    print("KIỂM THỬ HÀM CHUYỂN ĐỔI NGÀY TƯƠNG ĐỐI SANG YYYY-MM-DD")
    print("=" * 65)

    # Giả lập ngày tham chiếu cuộc họp: Thứ Hai, ngày 09/11/2026
    base_date = date(2026, 11, 9)
    print(f"📅 Ngày mốc tham chiếu cuộc họp: {base_date.strftime('%Y-%m-%d')} (Thứ Hai)\n")

    # Danh sách các trường hợp kiểm thử cốt lõi theo đề bài
    test_cases = [
        # 1. Các trường hợp trực tiếp trong đề bài
        ("thứ Sáu tuần sau", "2026-11-20"),
        ("ngày mai", "2026-11-10"),
        ("15/11", "2026-11-15"),

        # 2. Các biến thể ngày tương đối
        ("chiều mai", "2026-11-10"),
        ("sáng mai", "2026-11-10"),
        ("ngày kia", "2026-11-11"),
        ("hôm nay", "2026-11-09"),

        # 3. Các biến thể thứ trong tuần
        ("thứ Hai tuần sau", "2026-11-16"),
        ("thứ Sáu tuần này", "2026-11-13"),
        ("thứ Sáu", "2026-11-13"),

        # 4. Các định dạng ngày tháng số cụ thể
        ("ngày 20/11", "2026-11-20"),
        ("ngày 20 tháng 11 năm 2026", "2026-11-20"),
        ("thứ Sáu ngày 15/11", "2026-11-15"),
        ("25-12-2026", "2026-12-25"),

        # 5. Các mốc tuần và tháng
        ("cuối tuần này", "2026-11-15"),
        ("đầu tuần sau", "2026-11-16"),
        ("cuối tuần sau", "2026-11-22"),
        ("cuối tháng này", "2026-11-30")
    ]

    all_passed = True
    for phrase, expected_iso in test_cases:
        res_iso = parse_vietnamese_date_to_iso(phrase, base_date=base_date)

        if res_iso == expected_iso:
            status = "✓ ĐẠT"
        else:
            status = "❌ SAI"
            all_passed = False

        print(f"  {status} | \"{phrase:<28}\" -> {res_iso or 'None'} (Mong đợi: {expected_iso})")

    print("\n" + "=" * 65)
    if all_passed:
        print("✓ TẤT CẢ CÁC CA ĐỔI NGÀY TƯƠNG ĐỐI SANG YYYY-MM-DD ĐÃ THÀNH CÔNG 100%!")
    else:
        print("❌ CÓ TRƯỜNG HỢP KIỂM THỬ KHÔNG KHỚP!")
    print("=" * 65)

    assert all_passed, "Phát hiện lỗi trong hàm parse_vietnamese_date_to_iso"

if __name__ == "__main__":
    test_temporal_parser()
