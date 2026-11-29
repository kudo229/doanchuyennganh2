# 🤖 TRỢ LÝ AI CUỘC HỌP (RASA MEETING BOT)
**Tích hợp Conversational AI vào Đồ án Meeting AI (Giai đoạn 2 & Giai đoạn 3)**  
*Mô hình hóa chính xác theo bài thực hành Lab 1 (PizzaBot) và Lab 3 (Movie Recommendation Chatbot - TF-IDF & Cosine Similarity), đơn giản, không dùng học sâu phức tạp.*

---

## 1. MỤC TIÊU & TƯ TƯỞNG THIẾT KẾ (DỰA TRÊN LAB 1 & LAB 3)

| Khái niệm | Trong Lab 1 & Lab 3 | Trong Đồ án Meeting AI |
| :--- | :--- | :--- |
| **Dữ liệu CSV** | `movies.csv` (Lab 3: title, genres, description) | `data_meeting/transcript.csv` (Giai đoạn 2: speaker, time, text)<br>`data_meeting/action_items.csv` (Giai đoạn 3: assignee, task, deadline, status) |
| **Ý định (Intent)** | `recommend_movie`, `greet`, `goodbye` | `search_transcript`, `ask_task`, `greet`, `goodbye` |
| **Thực thể (Entity)** | `movie_title` | `topic` (chủ đề cần tìm), `person` (người cần hỏi việc) |
| **Thuật toán xử lý** | `TfidfVectorizer` + `cosine_similarity` (`scikit-learn`) | **TF-IDF + Cosine Similarity** (so khớp ngữ nghĩa câu thoại trong kịch bản) và lọc danh sách việc theo người |
| **Thực thi (Action)** | `action_recommend_movie` (`actions.py`) | `action_search_transcript` & `action_ask_task` (`actions.py`) |

---

## 2. CẤU TRÚC THƯ MỤC
```text
rasa_bot/
├── config.yml                  # Pipeline NLU & Policies cơ bản của Rasa
├── domain.yml                  # Khai báo intents, entities, slots, responses và custom actions
├── endpoints.yml               # Cấu hình webhook kết nối Action Server (http://localhost:5055/webhook)
├── README.md                   # Tài liệu hướng dẫn này
├── actions/
│   ├── __init__.py
│   └── actions.py              # Custom Actions sử dụng Pandas, Scikit-Learn (TF-IDF & Cosine)
├── data/
│   ├── nlu.yml                 # Mẫu câu huấn luyện nhận diện intent và trích xuất entity
│   ├── rules.yml               # Quy tắc ánh xạ intent -> action
│   └── stories.yml             # Luồng đối thoại mẫu
└── data_meeting/
    ├── transcript.csv          # Dữ liệu kịch bản cuộc họp (Giai đoạn 2)
    └── action_items.csv        # Dữ liệu công việc & hạn chót (Giai đoạn 3)
```

---

## 3. HƯỚNG DẪN CHẠY CHATBOT

### Bước 1: Khởi động Action Server (Terminal 1)
Action Server chịu trách nhiệm chạy mã nguồn Python xử lý TF-IDF và đọc file dữ liệu trong `actions/actions.py`:
```bash
cd rasa_bot
rasa run actions
```
*(Server sẽ khởi động và lắng nghe tại `http://localhost:5055`)*

### Bước 2: Huấn luyện mô hình (Chạy 1 lần đầu hoặc khi sửa data)
Mở một Terminal khác:
```bash
cd rasa_bot
rasa train
```
*(Rasa sẽ biên dịch NLU & Core và lưu mô hình vào thư mục `models/`)*

### Bước 3: Trò chuyện thử nghiệm với Bot (Terminal 2)
```bash
cd rasa_bot
rasa shell
```

---

## 4. CÁC CÂU LỆNH TEST MẪU TRONG `rasa shell`

1. **Chào hỏi:**
   - User: `xin chào`
   - Bot: *Xin chào! Tôi là Trợ lý Cuộc họp. Bạn có thể hỏi tôi về kịch bản cuộc họp hoặc công việc của từng người!*

2. **Tìm kiếm câu thoại trong kịch bản (Giai đoạn 2 - TF-IDF & Cosine Similarity):**
   - User: `tìm đoạn nói về bảo mật`
   - User: `trong cuộc họp có nhắc đến kịch bản quảng cáo không`
   - User: `ai nói về máy chủ website`
   - Bot: *🔍 Các câu thoại liên quan đến 'bảo mật':*
     *- [00:15] Nam: "Tôi đã kiểm tra hệ thống bảo mật và cấu hình máy chủ, mọi thứ đang hoạt động ổn định." (độ khớp: 0.62)*

3. **Tra cứu việc cần làm theo thành viên (Giai đoạn 3 - Action Items):**
   - User: `Thảo làm việc gì`
   - User: `Nam được giao việc gì`
   - User: `việc của Hải hạn chót khi nào`
   - Bot: *📋 Danh sách việc của Thảo:*
     *- Công việc: Hoàn thiện kịch bản quảng cáo video*
       *Hạn chót: 2026-12-05 | Trạng thái: In Progress*

4. **Tạm biệt:**
   - User: `tạm biệt`
   - Bot: *Tạm biệt bạn! Hẹn gặp lại trong cuộc họp tiếp theo.*

---

## 5. LƯU Ý KHI BÁO CÁO GIẢNG VIÊN
- Dự án áp dụng đúng kỹ thuật đã học trong **Lab 1** (cấu trúc Rasa Core & NLU cơ bản) và **Lab 3** (Custom Action tích hợp **Scikit-Learn TF-IDF + Cosine Similarity**).
- Không dùng mô hình học sâu (Deep Learning) nặng nề cho phần truy xuất dữ liệu, giúp chatbot phản hồi tức thì, chính xác và bám sát trực tiếp vào kết quả của Giai đoạn 2 (Bóc băng & Nhận diện người nói) và Giai đoạn 3 (Trích xuất đầu việc cuộc họp).
