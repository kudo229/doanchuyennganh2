from datetime import date
from backend.core.database import SessionLocal
from backend.models.meeting import Meeting
from backend.models.transcript import TranscriptSegment, ActionItem
from backend.services.ai_service import extract_and_save_action_items

def test_save_action_items():
    print("=" * 65)
    print("KIỂM THỬ LƯU VIỆC CẦN LÀM (ACTION ITEMS) VÀO CSDL MYSQL")
    print("=" * 65)

    db = SessionLocal()

    try:
        # 1. Tạo hoặc lấy một cuộc họp để kiểm thử
        test_meeting = db.query(Meeting).filter(Meeting.title == "Test Action Items Meeting").first()
        if not test_meeting:
            test_meeting = Meeting(
                title="Test Action Items Meeting",
                audio_filename="cuoc_goi_cong_viec_mau.mp3",
                audio_path="samples/cuoc_goi_cong_viec_mau.mp3",
                duration_seconds=54.5,
                status="COMPLETED"
            )
            db.add(test_meeting)
            db.commit()
            db.refresh(test_meeting)
            print(f"✓ Đã tạo cuộc họp kiểm thử #{test_meeting.id}")
        else:
            print(f"✓ Sử dụng cuộc họp kiểm thử hiện có #{test_meeting.id}")

        # 2. Tạo kịch bản mẫu nếu chưa có
        db.query(TranscriptSegment).filter(TranscriptSegment.meeting_id == test_meeting.id).delete()
        sample_dialogue = [
            ("Người nói A", 0.0, 6.5, "A lô chào Lan, anh Tuấn đây. Dự án tuần này tiến độ thế nào rồi em?"),
            ("Người nói B", 8.2, 13.8, "Dạ em chào anh Tuấn, em vừa hoàn thành thiết kế giao diện cho khách hàng rồi ạ."),
            ("Người nói A", 15.5, 23.0, "Rất tốt. Vậy ngày mai, thứ Sáu ngày 15/11, em phụ trách gửi báo cáo tài chính cho ban giám đốc nhé."),
            ("Người nói B", 24.6, 29.2, "Dạ vâng anh, em sẽ tổng hợp số liệu và gửi trước 17 giờ chiều mai ạ."),
            ("Người nói A", 30.7, 36.2, "Còn phần kiểm thử bảo mật API, anh sẽ giao cho Hoàng hoàn thành trước ngày 20/11."),
            ("Người nói B", 37.8, 42.2, "Dạ em hiểu rồi, em sẽ nhắc Hoàng chuẩn bị kịch bản kiểm thử ngay trong ngày hôm nay."),
            ("Người nói A", 43.9, 48.5, "Được rồi, cảm ơn em nhiều. Chúc em một ngày làm việc hiệu quả."),
            ("Người nói B", 50.0, 53.5, "Dạ em cảm ơn anh Tuấn. Em chào anh ạ!")
        ]

        for idx, (spk, st, et, txt) in enumerate(sample_dialogue, 1):
            db.add(TranscriptSegment(
                meeting_id=test_meeting.id,
                speaker=spk,
                start_time=st,
                end_time=et,
                text=txt,
                sequence_order=idx
            ))
        db.commit()
        print(f"✓ Đã nạp {len(sample_dialogue)} câu thoại vào bảng transcript_segments.")

        # 3. Kích hoạt quy trình AI bóc tách & lưu Action Items vào MySQL
        print("-> Đang thực thi extract_and_save_action_items()...")
        res = extract_and_save_action_items(db=db, meeting_id=test_meeting.id)

        print("\n" + "=" * 65)
        print("KẾT QUẢ ĐÃ LƯU TRONG BẢNG action_items TRONG MYSQL:")
        print("=" * 65)

        # 4. Truy vấn trực tiếp từ MySQL để xác minh
        db_actions = db.query(ActionItem).filter(ActionItem.meeting_id == test_meeting.id).all()
        print(f"Tổng số bản ghi trong bảng action_items: {len(db_actions)}")

        for act in db_actions:
            print(f"  [ID #{act.id}]")
            print(f"    👤 Người phụ trách: {act.assignee}")
            print(f"    📋 Nội dung việc:   {act.task_description}")
            print(f"    🏷️ Hạn chót (raw):  {act.deadline_raw}")
            print(f"    📅 Deadline (Date): {act.deadline_date} (Kiểu: {type(act.deadline_date)})")
            print(f"    📌 Trạng thái:      {act.status}")
            print("-" * 50)

        assert len(db_actions) >= 2, "Cần trích xuất được ít nhất 2 Action Items từ cuộc họp mẫu!"
        print("✓ TẤT CẢ ACTION ITEMS ĐÃ ĐƯỢC LƯU AN TOÀN VÀO MYSQL VỚI ĐỦ CÁC CỘT!")

    finally:
        db.close()

if __name__ == "__main__":
    test_save_action_items()

