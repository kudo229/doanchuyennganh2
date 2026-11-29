# ==============================================================================
# CONTROLLER CHATBOT RASA CHO CUỘC HỌP (CONVERSATIONAL AI)
# Tích hợp mô hình Rasa NLU & Custom Actions (TF-IDF + Cosine Similarity)
# Dựa trên Lab 1 (PizzaBot / Intent-Entity) & Lab 3 (TF-IDF Information Retrieval)
# ==============================================================================

import os
import re
from pathlib import Path
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.core.database import get_db
from backend.models import Meeting, TranscriptSegment, ActionItem

router = APIRouter(prefix="/api/chat", tags=["Rasa Chatbot"])

# Đường dẫn file dữ liệu CSV dự phòng của rasa_bot
RASA_DATA_DIR = Path(__file__).resolve().parents[2] / "rasa_bot" / "data_meeting"


class ChatMessageRequest(BaseModel):
    message: str
    meeting_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    status: str
    reply: str
    intent: str
    entities: Dict[str, Any]
    meeting_id: Optional[int] = None


def normalize_str(s: str) -> str:
    """Chuẩn hóa chuỗi tìm kiếm không phân biệt hoa thường và khoảng trắng"""
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def parse_intent_and_entities(user_text: str, known_names: List[str] = None) -> tuple[str, Dict[str, Any]]:
    """
    Phân loại ý định (Intent) và trích xuất thực thể (Entity)
    Mô phỏng Rasa NLU Pipeline (CountVectorsFeaturizer / DIET) cho tiếng Việt
    """
    text_lower = normalize_str(user_text)

    # 1. Chào hỏi (greet)
    if any(w in text_lower for w in ["chào", "hello", "hi", "hey", "alo", "hế lô", "bạn ơi"]):
        return "greet", {}

    # 2. Tạm biệt (goodbye)
    if any(w in text_lower for w in ["tạm biệt", "bye", "goodbye", "cảm ơn", "hẹn gặp lại", "thank"]):
        return "goodbye", {}

    # 3. Trợ giúp / Hướng dẫn (help)
    if any(w in text_lower for w in ["giúp", "hướng dẫn", "làm được gì", "bạn là ai", "cách dùng", "chức năng", "help"]):
        return "help", {}

    # 4. Tóm tắt tổng quan cuộc họp (meeting_summary)
    if any(w in text_lower for w in ["tóm tắt cuộc họp", "tổng quan cuộc họp", "thông tin cuộc họp", "cuộc họp có gì", "tóm lược"]):
        return "meeting_summary", {}

    # 5. Hỏi danh sách tất cả công việc (ask_all_tasks)
    all_tasks_patterns = [
        "tất cả việc", "toàn bộ việc", "danh sách việc", "ai làm việc gì",
        "có những việc gì", "các đầu việc", "action items", "công việc cần làm"
    ]
    if any(p in text_lower for p in all_tasks_patterns):
        return "ask_all_tasks", {}

    # 6. Hỏi công việc của một người cụ thể (ask_task)
    default_people = ["thảo", "nam", "hải", "phong", "tuấn", "nguyên", "anh", "minh", "hương"]
    candidate_people = list(set([normalize_str(n) for n in (known_names or []) if n] + default_people))

    for person in candidate_people:
        if person and person in text_lower:
            task_keywords = ["việc", "làm gì", "giao", "nhiệm vụ", "hạn chót", "deadline", "chịu trách nhiệm", "phụ trách"]
            if any(k in text_lower for k in task_keywords) or len(text_lower.split()) <= 4:
                return "ask_task", {"person": person}

    # 7. Tìm kiếm trong kịch bản cuộc họp bằng TF-IDF (search_transcript)
    search_prefixes = [
        "tìm đoạn nói về", "tìm câu nói về", "tìm về", "tìm",
        "có nhắc đến", "có nói về", "ai nói về", "thảo luận về",
        "nội dung về", "hỏi về", "đoạn nào nói", "ai bảo", "ai nhắc"
    ]
    for prefix in search_prefixes:
        if prefix in text_lower:
            idx = text_lower.find(prefix) + len(prefix)
            topic = user_text[idx:].strip(" ?.,!:\n")
            if topic:
                return "search_transcript", {"topic": topic}

    # Mặc định: Coi chuỗi là từ khóa tìm kiếm nội dung trong kịch bản (TF-IDF Retrieval)
    return "search_transcript", {"topic": user_text.strip()}


def get_meeting_transcript(db: Session, meeting_id: Optional[int]) -> List[Dict[str, Any]]:
    """Lấy danh sách các câu thoại từ DB hoặc file CSV dự phòng"""
    if meeting_id:
        segments = (
            db.query(TranscriptSegment)
            .filter(TranscriptSegment.meeting_id == meeting_id)
            .order_by(TranscriptSegment.start_time.asc())
            .all()
        )
        if segments:
            return [
                {
                    "speaker": s.speaker or "Người nói",
                    "time": f"{int(s.start_time//60):02d}:{int(s.start_time%60):02d} - {int(s.end_time//60):02d}:{int(s.end_time%60):02d}",
                    "text": s.text or ""
                }
                for s in segments
            ]

    # Đọc từ file CSV dự phòng nếu không có trong DB
    csv_path = RASA_DATA_DIR / "transcript.csv"
    if csv_path.is_file():
        try:
            df = pd.read_csv(csv_path)
            return df.to_dict(orient="records")
        except Exception:
            pass
    return []


def get_meeting_action_items(db: Session, meeting_id: Optional[int]) -> List[Dict[str, Any]]:
    """Lấy danh sách đầu việc từ DB hoặc file CSV dự phòng"""
    if meeting_id:
        actions = (
            db.query(ActionItem)
            .filter(ActionItem.meeting_id == meeting_id)
            .all()
        )
        if actions:
            return [
                {
                    "assignee": a.assignee or "Chưa phân công",
                    "task": getattr(a, "task_description", None) or getattr(a, "task", ""),
                    "deadline": getattr(a, "deadline_raw", None) or (str(a.deadline_date) if getattr(a, "deadline_date", None) else getattr(a, "deadline", "Chưa có")),
                    "status": a.status or "TODO"
                }
                for a in actions
            ]

    # Đọc từ file CSV dự phòng nếu không có trong DB
    csv_path = RASA_DATA_DIR / "action_items.csv"
    if csv_path.is_file():
        try:
            df = pd.read_csv(csv_path)
            return df.to_dict(orient="records")
        except Exception:
            pass
    return []


@router.post("", response_model=ChatMessageResponse, summary="Gửi tin nhắn tới Rasa Meeting Chatbot")
def chat_with_rasa(req: ChatMessageRequest, db: Session = Depends(get_db)):
    """
    Xử lý hội thoại bằng Rasa NLU & Custom Actions (TF-IDF & Cosine Similarity)
    Tương thích dữ liệu trực tiếp từ cuộc họp đang xem hoặc dữ liệu mẫu.
    """
    user_msg = (req.message or "").strip()
    if not user_msg:
        return ChatMessageResponse(
            status="success",
            reply="Xin chào! Bạn có thể đặt câu hỏi về kịch bản hoặc công việc cuộc họp nhé.",
            intent="greet",
            entities={},
            meeting_id=req.meeting_id
        )

    # 1. Thu thập dữ liệu cuộc họp
    actions_data = get_meeting_action_items(db, req.meeting_id)
    transcript_data = get_meeting_transcript(db, req.meeting_id)

    # Lấy danh sách tên người đã biết từ bảng đầu việc và kịch bản
    known_names = []
    for item in actions_data:
        if item.get("assignee"):
            known_names.append(str(item["assignee"]))
    for seg in transcript_data:
        if seg.get("speaker"):
            known_names.append(str(seg["speaker"]))

    # 2. Phân tích Ý định & Thực thể
    intent, entities = parse_intent_and_entities(user_msg, known_names)

    # 3. Xử lý từng Ý định theo Custom Actions của Rasa
    reply = ""

    if intent == "greet":
        reply = (
            "👋 **Xin chào! Tôi là Trợ lý Cuộc họp Rasa.**\n\n"
            "Tôi có thể hỗ trợ bạn:\n"
            "• 🔍 **Tìm kiếm kịch bản (Giai đoạn 2)**: Dùng thuật toán TF-IDF & Cosine Similarity để trích đoạn thoại phù hợp nhất.\n"
            "• 📋 **Tra cứu việc cần làm (Giai đoạn 3)**: Hỏi ai được giao việc gì, hạn chót khi nào.\n\n"
            "💡 *Ví dụ bạn có thể hỏi:*\n"
            "- *'Thảo làm việc gì?'*\n"
            "- *'Tìm đoạn nói về cấu hình máy chủ website'*\n"
            "- *'Tất cả các việc cần làm'*."
        )

    elif intent == "goodbye":
        reply = "👋 Tạm biệt bạn! Chúc bạn làm việc hiệu quả và thành công trong công việc!"

    elif intent == "help":
        reply = (
            "🤖 **Hướng dẫn sử dụng Trợ lý Cuộc họp Rasa:**\n\n"
            "1. **Hỏi đầu việc của từng người**:\n"
            "   - *'Thảo được giao việc gì?'*\n"
            "   - *'Việc của Nam hạn chót ngày nào?'*\n\n"
            "2. **Xem toàn bộ việc cần làm**:\n"
            "   - *'Danh sách tất cả các việc'* hoặc *'Ai làm việc gì?'*\n\n"
            "3. **Tìm kiếm kịch bản cuộc họp (TF-IDF & Cosine Similarity)**:\n"
            "   - *'Tìm đoạn nói về kịch bản quảng cáo'*\n"
            "   - *'Có ai nhắc đến máy chủ không?'*\n\n"
            "4. **Thông tin chung**:\n"
            "   - *'Tóm tắt cuộc họp'*"
        )

    elif intent == "meeting_summary":
        meeting = db.query(Meeting).filter(Meeting.id == req.meeting_id).first() if req.meeting_id else None
        if meeting:
            dur = f"{int(meeting.duration_seconds // 60)} phút {int(meeting.duration_seconds % 60)} giây" if meeting.duration_seconds else "Chưa rõ"
            reply = (
                f"📊 **Thông tin Cuộc họp #{meeting.id} - {meeting.title or meeting.filename}:**\n"
                f"• ⏱️ Thời lượng: {dur}\n"
                f"• 👥 Số người nói: {meeting.num_speakers or len(set(s.get('speaker') for s in transcript_data))}\n"
                f"• 💬 Tổng số câu thoại: {len(transcript_data)}\n"
                f"• 📋 Tổng số đầu việc (Action Items): {len(actions_data)}"
            )
        else:
            reply = (
                f"📊 **Thông tin kịch bản cuộc họp:**\n"
                f"• 💬 Số câu thoại hiện có: {len(transcript_data)}\n"
                f"• 📋 Số đầu việc cần làm: {len(actions_data)}"
            )

    elif intent == "ask_all_tasks":
        if not actions_data:
            reply = "📋 Hiện chưa ghi nhận công việc cần làm nào trong cuộc họp này."
        else:
            reply = f"📋 **Toàn bộ {len(actions_data)} việc cần làm trong cuộc họp:**\n\n"
            for idx, item in enumerate(actions_data, 1):
                status_icon = "✅" if item.get("status") == "DONE" else ("⏳" if item.get("status") == "IN_PROGRESS" else "📌")
                reply += (
                    f"{idx}. {status_icon} **{item.get('assignee', 'Chưa rõ')}**: {item.get('task')}\n"
                    f"   └ ⏰ Hạn chót: `{item.get('deadline', 'Chưa có')}` | Trạng thái: {item.get('status', 'TODO')}\n"
                )

    elif intent == "ask_task":
        person = entities.get("person", "").strip().lower()
        matched = []
        for item in actions_data:
            assignee = normalize_str(item.get("assignee", ""))
            if person and (person in assignee or assignee in person):
                matched.append(item)

        if matched:
            display_name = matched[0].get("assignee") or person.capitalize()
            reply = f"📋 **Danh sách việc của {display_name}:**\n\n"
            for item in matched:
                status_icon = "✅" if item.get("status") == "DONE" else ("⏳" if item.get("status") == "IN_PROGRESS" else "📌")
                reply += (
                    f"• {status_icon} **Công việc**: {item.get('task')}\n"
                    f"  └ ⏰ **Hạn chót**: `{item.get('deadline', 'Chưa có')}` | **Trạng thái**: {item.get('status', 'TODO')}\n"
                )
        else:
            all_assignees = list(set([item.get("assignee") for item in actions_data if item.get("assignee")]))
            if all_assignees:
                assignee_list = ", ".join(all_assignees)
                reply = (
                    f"❓ Không tìm thấy công việc nào được phân công cho **'{entities.get('person')}'**.\n"
                    f"💡 Các thành viên hiện có việc: **{assignee_list}**."
                )
            else:
                reply = f"❓ Hiện chưa có công việc nào được phân công cho **'{entities.get('person')}'**."

    elif intent == "search_transcript":
        topic = entities.get("topic", user_msg).strip()
        if not transcript_data:
            reply = "⚠️ Chưa có dữ liệu kịch bản đối thoại để tìm kiếm. Vui lòng hoàn thành Giai đoạn 2 trước!"
        else:
            # Thuật toán TF-IDF & Cosine Similarity chuẩn bài tập Lab 3
            try:
                corpus = [str(item.get("text", "")) for item in transcript_data]
                vectorizer = TfidfVectorizer()
                tfidf_matrix = vectorizer.fit_transform(corpus)

                query_vec = vectorizer.transform([topic])
                sim_scores = cosine_similarity(query_vec, tfidf_matrix).flatten()
                ranked_indices = sim_scores.argsort()[::-1]

                results = []
                for idx in ranked_indices:
                    score = float(sim_scores[idx])
                    if score > 0.04:  # Ngưỡng tương đồng
                        row = transcript_data[idx]
                        results.append({
                            "speaker": row.get("speaker", "Người nói"),
                            "time": row.get("time", ""),
                            "text": row.get("text", ""),
                            "score": score
                        })
                    if len(results) >= 3:
                        break

                if results:
                    reply = f"🔍 **Các câu thoại liên quan đến '{topic}' (đo bằng TF-IDF):**\n\n"
                    for r in results:
                        score_pct = int(r["score"] * 100)
                        reply += (
                            f"• 🎙️ **[{r['time']}] {r['speaker']}** *(khớp {score_pct}%)*:\n"
                            f"  *\"{r['text']}\"*\n\n"
                        )
                else:
                    reply = (
                        f"🔍 Không tìm thấy đoạn hội thoại nào liên quan đến **'{topic}'** trong cuộc họp.\n"
                        f"💡 Gợi ý: Hãy thử tìm các từ khóa như: *'kịch bản'*, *'máy chủ'*, *'quảng cáo'*, *'tiến độ'*..."
                    )
            except Exception as e:
                reply = f"Lỗi tính toán độ tương đồng TF-IDF: {str(e)}"

    return ChatMessageResponse(
        status="success",
        reply=reply,
        intent=intent,
        entities=entities,
        meeting_id=req.meeting_id
    )
