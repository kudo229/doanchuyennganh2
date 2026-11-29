# ==============================================================================
# LAB 3 ÁP DỤNG VÀO CUỘC HỌP: MEETING CHATBOT (CUSTOM ACTION VỚI TF-IDF & COSINE)
# Giống hệt bài Movie Recommendation Chatbot, thay vì tìm phim thì tìm câu thoại & công việc!
# ==============================================================================

from typing import Any, Text, Dict, List
import os
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher


def get_data_path(filename: str) -> str:
    """Xác định đường dẫn file dữ liệu an toàn dù chạy từ thư mục nào"""
    p1 = os.path.join("data_meeting", filename)
    if os.path.exists(p1):
        return p1
    p2 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data_meeting", filename)
    return p2


# ------------------------------------------------------------------------------
# 1. ACTION TÌM KIẾM CÂU THOẠI TRONG KỊCH BẢN (GIAI ĐOẠN 2 - TF-IDF & COSINE)
# ------------------------------------------------------------------------------
class ActionSearchTranscript(Action):
    def name(self) -> Text:
        return "action_search_transcript"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        # 1. Lấy thực thể chủ đề người dùng nhập (tương tự movie_title trong Lab 3)
        topic = tracker.get_slot("topic")
        if not topic:
            dispatcher.utter_message(text="Bạn muốn tìm nội dung gì trong cuộc họp?")
            return []

        # 2. Đọc file dữ liệu kịch bản cuộc họp (tương tự movies.csv trong Lab 3)
        file_path = get_data_path("transcript.csv")
        try:
            segments = pd.read_csv(file_path)
        except Exception:
            dispatcher.utter_message(text="Không tìm thấy dữ liệu kịch bản cuộc họp.")
            return []

        # 3. Vector hóa các câu thoại bằng TF-IDF
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(segments["text"].astype(str))

        # 4. Vector hóa câu người dùng tìm kiếm và tính Cosine Similarity (giống hệt Lab 3)
        query_vector = vectorizer.transform([topic])
        similarity_scores = cosine_similarity(query_vector, tfidf_matrix).flatten()
        similar_indices = similarity_scores.argsort()[::-1]

        # 5. Lấy các câu thoại có độ tương đồng cao nhất
        results = []
        for index in similar_indices:
            score = similarity_scores[index]
            if score > 0.05:  # Ngưỡng tương đồng
                row = segments.iloc[index]
                results.append((row["speaker"], row["time"], row["text"], score))
            if len(results) == 3:
                break

        if not results:
            dispatcher.utter_message(text=f"Không tìm thấy đoạn nào trong cuộc họp nói về '{topic}'.")
            return []

        # 6. Trả về kết quả cho người dùng
        message = f"🔍 Các câu thoại liên quan đến '{topic}':\n"
        for spk, t, text, score in results:
            message += f"- [{t}] {spk}: \"{text}\" (độ khớp: {score:.2f})\n"

        dispatcher.utter_message(text=message)
        return []


# ------------------------------------------------------------------------------
# 2. ACTION HỎI CÔNG VIỆC CỦA THÀNH VIÊN (GIAI ĐOẠN 3 - ACTION ITEMS)
# ------------------------------------------------------------------------------
class ActionAskTask(Action):
    def name(self) -> Text:
        return "action_ask_task"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        # 1. Lấy tên người cần hỏi
        person = tracker.get_slot("person")
        if not person:
            dispatcher.utter_message(text="Bạn muốn kiểm tra việc của ai (Thảo, Nam, Hải...)?")
            return []

        # 2. Đọc file danh sách công việc (action_items.csv)
        file_path = get_data_path("action_items.csv")
        try:
            actions = pd.read_csv(file_path)
        except Exception:
            dispatcher.utter_message(text="Chưa có dữ liệu việc cần làm.")
            return []

        # 3. Lọc công việc của người đó
        matched = actions[actions["assignee"].str.lower() == person.strip().lower()]
        if matched.empty:
            dispatcher.utter_message(text=f"Không tìm thấy việc nào được phân công cho {person}.")
            return []

        message = f"📋 Danh sách việc của {person.capitalize()}:\n"
        for _, row in matched.iterrows():
            message += f"- Công việc: {row['task']}\n  Hạn chót: {row['deadline']} | Trạng thái: {row['status']}\n"

        dispatcher.utter_message(text=message)
        return []
