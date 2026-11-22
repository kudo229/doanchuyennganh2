import unittest
from datetime import date

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend.core.database import Base
from backend.models.user import User
from backend.models.meeting import Meeting
from backend.models.transcript import TranscriptSegment, ActionItem
from backend.models.summary import SummaryRun
from backend.schemas.meeting_schemas import SummarizeRequest, SummaryUpdateRequest
from backend.services.summary_service import (
    execute_meeting_summarization,
    get_meeting_summary_detail,
    save_user_edited_summary,
    compute_transcript_hash,
)

class TestSummaryIntegration(unittest.TestCase):
    def setUp(self):
        # Tạo in-memory SQLite database riêng biệt cho kiểm thử, hỗ trợ thread-safe
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.db = self.SessionLocal()
        self.addCleanup(self.engine.dispose)

        # Tạo dữ liệu mẫu cuộc họp
        self.meeting = Meeting(
            title="Họp phân công đồ án",
            audio_filename="test.mp3",
            audio_path="/fake/path/test.mp3",
            duration_seconds=120.0,
            status="COMPLETED",
        )
        self.db.add(self.meeting)
        self.db.commit()
        self.db.refresh(self.meeting)

        # Tạo các đoạn hội thoại có cả thảo luận, quyết định và giao việc
        segments_data = [
            (0, "Người nói A", "Chào mọi người, hôm nay chúng ta thảo luận về kiến trúc hệ thống.", 0.0, 5.0),
            (1, "Người nói B", "Nhóm thống nhất dùng MySQL làm cơ sở dữ liệu chính.", 5.5, 10.0),
            (2, "Người nói A", "Đồng ý, quyết định chuyển sang MySQL thay vì PostgreSQL.", 10.5, 15.0),
            (3, "Người nói A", "Nam phụ trách hoàn thành cài đặt database trước ngày 20/11/2026.", 15.5, 20.0),
            (4, "Người nói B", "Lan chuẩn bị tài liệu kiểm thử trước ngày 22/11/2026.", 20.5, 25.0),
        ]
        for seq, spk, txt, st, ed in segments_data:
            seg = TranscriptSegment(
                meeting_id=self.meeting.id,
                sequence_order=seq,
                speaker=spk,
                text=txt,
                start_time=st,
                end_time=ed,
            )
            self.db.add(seg)

        # Tạo action items từ Giai đoạn 3
        action = ActionItem(
            meeting_id=self.meeting.id,
            assignee="Nam",
            task_description="Cài đặt database MySQL",
            deadline_raw="20/11/2026",
            deadline_date=date(2026, 11, 20),
            status="TODO",
        )
        self.db.add(action)
        self.db.commit()

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)

    def test_method_c_guided_summary_creation(self):
        """Kiểm tra tạo tóm tắt theo phương pháp C có định hướng."""
        req = SummarizeRequest(method="method_c_guided", use_vit5=False)
        res = execute_meeting_summarization(self.db, self.meeting.id, req)

        self.assertEqual(res.meeting_id, self.meeting.id)
        self.assertEqual(res.method, "method_c_guided")
        self.assertTrue(res.requires_human_review)
        self.assertFalse(res.is_stale)
        self.assertTrue(len(res.display_summary) > 0)

        # Kiểm tra trích xuất các câu quyết định
        self.assertTrue(len(res.decisions) > 0)
        dec_texts = [d.text for d in res.decisions]
        self.assertTrue(any("MySQL" in t for t in dec_texts))

        # Kiểm tra meeting.summary đã được cập nhật
        refreshed_meeting = self.db.query(Meeting).filter(Meeting.id == self.meeting.id).first()
        self.assertEqual(refreshed_meeting.summary, res.display_summary)

        # Kiểm tra bản ghi summary_runs
        run_record = self.db.query(SummaryRun).filter(SummaryRun.id == res.run_id).first()
        self.assertIsNotNone(run_record)
        self.assertEqual(run_record.status, "COMPLETED")

    def test_staleness_detection_when_transcript_changes(self):
        """Kiểm tra phát hiện summary bị cũ (stale) khi kịch bản đối thoại thay đổi."""
        req = SummarizeRequest(method="method_c_guided", use_vit5=False)
        execute_meeting_summarization(self.db, self.meeting.id, req)

        # Trước khi sửa: is_stale là False
        detail_before = get_meeting_summary_detail(self.db, self.meeting.id)
        self.assertFalse(detail_before.is_stale)

        # Sửa nội dung 1 câu thoại
        seg = self.db.query(TranscriptSegment).filter(TranscriptSegment.meeting_id == self.meeting.id).first()
        seg.text = "Nội dung câu thoại đã bị chỉnh sửa sau đó."
        self.db.commit()

        # Sau khi sửa: is_stale phải là True
        detail_after = get_meeting_summary_detail(self.db, self.meeting.id)
        self.assertTrue(detail_after.is_stale)
        self.assertIn("Kịch bản đối thoại đã bị thay đổi", detail_after.stale_reason)

    def test_user_edited_summary_preserves_generated_draft(self):
        """Kiểm tra lưu bản sửa tay của người dùng mà không làm mất bản máy sinh."""
        req = SummarizeRequest(method="method_c_guided", use_vit5=False)
        res = execute_meeting_summarization(self.db, self.meeting.id, req)

        original_display = res.display_summary
        user_text = "Bản tóm tắt đã được người dùng chỉnh sửa hoàn chỉnh."

        # Lưu bản sửa
        save_res = save_user_edited_summary(self.db, self.meeting.id, user_text)
        self.assertEqual(save_res["status"], "success")

        # Đọc lại chi tiết
        detail = get_meeting_summary_detail(self.db, self.meeting.id)
        self.assertEqual(detail.effective_summary, user_text)
        self.assertEqual(detail.edited_summary, user_text)
        self.assertEqual(detail.display_summary, original_display)

    def test_method_a_textrank_execution(self):
        """Kiểm tra chạy phương pháp A (TextRank) độc lập."""
        req = SummarizeRequest(method="method_a_textrank")
        res = execute_meeting_summarization(self.db, self.meeting.id, req)

        self.assertEqual(res.method, "method_a_textrank")
        self.assertTrue(len(res.display_summary) > 0)
        self.assertIsNone(res.generated_summary)  # TextRank không sinh văn bản mới

    def test_fastapi_summary_api_endpoints(self):
        """Kiểm tra gọi trực tiếp 3 API FastAPI: POST /summarize, GET /summary, PUT /summary."""
        from fastapi.testclient import TestClient
        from backend.main import app
        from backend.core.database import get_db

        def override_get_db():
            db_session = self.SessionLocal()
            try:
                yield db_session
            finally:
                db_session.close()

        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)

        # 1. Gọi POST /api/meetings/{id}/summarize
        post_resp = client.post(
            f"/api/meetings/{self.meeting.id}/summarize",
            json={"method": "method_c_guided", "use_vit5": False},
        )
        self.assertEqual(post_resp.status_code, 200, post_resp.text)
        post_data = post_resp.json()
        self.assertEqual(post_data["meeting_id"], self.meeting.id)
        self.assertEqual(post_data["method"], "method_c_guided")
        self.assertTrue(len(post_data["display_summary"]) > 0)
        self.assertTrue(len(post_data["decisions"]) > 0)

        # 2. Gọi GET /api/meetings/{id}/summary
        get_resp = client.get(f"/api/meetings/{self.meeting.id}/summary")
        self.assertEqual(get_resp.status_code, 200, get_resp.text)
        get_data = get_resp.json()
        self.assertEqual(get_data["meeting_id"], self.meeting.id)
        self.assertFalse(get_data["is_stale"])
        self.assertEqual(get_data["effective_summary"], post_data["display_summary"])

        # 3. Gọi PUT /api/meetings/{id}/summary để sửa tóm tắt
        new_text = "Tóm tắt đã được thành viên nhóm duyệt và chỉnh sửa trực tiếp."
        put_resp = client.put(
            f"/api/meetings/{self.meeting.id}/summary",
            json={"edited_summary": new_text, "run_id": post_data["run_id"]},
        )
        self.assertEqual(put_resp.status_code, 200, put_resp.text)
        self.assertEqual(put_resp.json()["data"]["effective_summary"], new_text)

        # 4. Gọi lại GET để xác minh bản sửa là effective_summary
        get_resp2 = client.get(f"/api/meetings/{self.meeting.id}/summary")
        self.assertEqual(get_resp2.status_code, 200)
        self.assertEqual(get_resp2.json()["effective_summary"], new_text)
        self.assertEqual(get_resp2.json()["edited_summary"], new_text)

        app.dependency_overrides.clear()


if __name__ == "__main__":
    unittest.main()
