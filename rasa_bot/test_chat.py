# ==============================================================================
# SCRIPT CHAT THỬ NGHIỆM TRỰC TIẾP (CLI TEST NHANH THAY THẾ RASA SHELL)
# Cho phép test trực tiếp Custom Actions (TF-IDF & Phân công) ngay trên Python 3.11
# ==============================================================================

import os
import sys
import re

# Thêm thư mục rasa_bot vào đường dẫn tìm kiếm module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from actions.actions import ActionSearchTranscript, ActionAskTask
from rasa_sdk.executor import CollectingDispatcher


class MockTracker:
    def __init__(self, slots):
        self._slots = slots

    def get_slot(self, key):
        return self._slots.get(key)


def predict_intent_and_entities(user_text: str):
    """Phân tích ý định (Intent) và thực thể (Entity) đơn giản từ câu người dùng"""
    text_lower = user_text.strip().lower()

    # 1. Chào hỏi
    if any(w in text_lower for w in ["chào", "hello", "hi", "hey"]):
        return "greet", {}

    # 2. Tạm biệt
    if any(w in text_lower for w in ["tạm biệt", "bye", "goodbye", "cảm ơn", "hẹn gặp lại"]):
        return "goodbye", {}

    # 3. Tra cứu công việc theo người (Giai đoạn 3)
    known_people = ["thảo", "nam", "hải", "phong"]
    for person in known_people:
        if person in text_lower and any(w in text_lower for w in ["việc", "làm gì", "giao", "nhiệm vụ", "hạn chót", "deadline"]):
            return "ask_task", {"person": person}

    # 4. Tìm kiếm kịch bản cuộc họp (Giai đoạn 2 - TF-IDF)
    # Lấy nội dung sau các từ khóa tìm kiếm
    search_keywords = ["tìm đoạn nói về", "tìm về", "tìm câu", "tìm", "có nhắc đến", "ai nói về", "thảo luận về", "nội dung về", "hỏi về"]
    for kw in search_keywords:
        if kw in text_lower:
            idx = text_lower.find(kw) + len(kw)
            topic = user_text[idx:].strip(" ?.,!")
            if topic:
                return "search_transcript", {"topic": topic}

    # Mặc định coi chuỗi nhập vào là chủ đề cần tìm kiếm trong cuộc họp
    return "search_transcript", {"topic": user_text.strip()}


def main():
    print("=" * 65)
    print("🤖 TRỢ LÝ AI CUỘC HỌP (RASA MEETING BOT - TEST SHELL)")
    print("Mô hình hóa theo Lab 1 (PizzaBot) & Lab 3 (TF-IDF Recommender)")
    print("Gõ '/stop' hoặc 'tạm biệt' để thoát chương trình.")
    print("=" * 65 + "\n")

    action_search = ActionSearchTranscript()
    action_task = ActionAskTask()

    while True:
        try:
            user_input = input("Your input -> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nTạm biệt!")
            break

        if not user_input:
            continue
        if user_input.lower() in ["/stop", "exit", "quit"]:
            print("Bot -> Tạm biệt bạn! Hẹn gặp lại trong cuộc họp tiếp theo.")
            break

        intent, entities = predict_intent_and_entities(user_input)

        if intent == "greet":
            print("Bot -> Xin chào! Tôi là Trợ lý Cuộc họp. Bạn có thể hỏi tôi về kịch bản cuộc họp hoặc công việc của từng người!")
        elif intent == "goodbye":
            print("Bot -> Tạm biệt bạn! Hẹn gặp lại trong cuộc họp tiếp theo.")
            break
        elif intent == "ask_task":
            dispatcher = CollectingDispatcher()
            tracker = MockTracker(entities)
            action_task.run(dispatcher, tracker, {})
            for msg in dispatcher.messages:
                print(f"Bot -> {msg['text']}")
        elif intent == "search_transcript":
            dispatcher = CollectingDispatcher()
            tracker = MockTracker(entities)
            action_search.run(dispatcher, tracker, {})
            for msg in dispatcher.messages:
                print(f"Bot -> {msg['text']}")
        print()


if __name__ == "__main__":
    main()
