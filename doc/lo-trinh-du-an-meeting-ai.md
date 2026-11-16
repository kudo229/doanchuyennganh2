# LỘ TRÌNH DỰ ÁN MEETING AI THEO TỪNG CHỨC NĂNG LŨY TIẾN
**Hệ thống Web App Tự Động Ghi Biên Bản Cuộc Họp Thông Minh**  
**Học phần:** Đồ án Chuyên ngành / Xử lý Ngôn ngữ Tự nhiên (NLP)  
**Kiến trúc:** Backend Python (FastAPI + Pretrained Hugging Face + MySQL) & Frontend Web (HTML/CSS/JS)  
**Nguyên tắc cốt lõi:** *Lũy tiến chức năng (Vertical Slice)* — Mỗi giai đoạn làm xong là mở Web lên xem, nghe thử và kiểm tra ngay kết quả trực quan!

---

## MỤC LỤC & TIẾN ĐỘ TỔNG QUAN

- [x] [Giai đoạn 1: Tiếp nhận Audio & Lưu trữ CSDL MySQL](#giai-đoạn-1-tiếp-nhận-audio--lưu-trữ-csdl-mysql)  
  *(Web: Chọn file, nghe thử audio, Card thông báo đã lưu vào MySQL)*
- [x] [Giai đoạn 2: Bóc băng Speech-to-Text & Tách người nói](#giai-đoạn-2-bóc-băng-speech-to-text--tách-người-nói)  
  *(Web: Kịch bản đối thoại đổi màu theo người nói, mốc giờ [mm:ss], nghe đâu sáng đó)*
- [ ] [Giai đoạn 3: Bóc tách Việc cần làm & Hạn chót (NER Hybrid)](#giai-đoạn-3-bóc-tách-việc-cần-làm--hạn-chót-ner-hybrid)  
  *(Web: Bảng công việc Ai làm - Việc gì - Deadline YYYY-MM-DD, sửa trực tiếp)*
- [ ] [Giai đoạn 4: Tóm tắt cuộc họp tự động (ViT5 Map-Reduce)](#giai-đoạn-4-tóm-tắt-cuộc-họp-tự-động-vit5-map-reduce)  
  *(Web: Thẻ biên bản tóm tắt 3 phần: Mục tiêu, Thảo luận, Quyết định)*
- [ ] [Giai đoạn 5: Tự động hóa 1-Click & Xuất file Word (.docx)](#giai-đoạn-5-tự-động-hóa-1-click--xuất-file-word-docx)  
  *(Web: Thanh tiến trình chạy AI trực tiếp, nút tải file Word tải về máy tức thì)*
- [ ] [Giai đoạn 6: Tab Báo cáo Thực nghiệm & Demo Bảo vệ](#giai-đoạn-6-tab-báo-cáo-thực-nghiệm--demo-bảo-vệ)  
  *(Web: Tab phụ hiển thị số liệu WER, ROUGE, F1 để trình chiếu trước Hội đồng)*

---

## GIAI ĐOẠN 1: TIẾP NHẬN AUDIO & LƯU TRỮ CSDL MYSQL
> **Mục tiêu:** Tạo khung dự án, thiết lập CSDL MySQL và xây dựng chức năng upload file âm thanh có nghe thử trực tiếp trên Web.

### 1. Checklist công việc cần làm
- [x] **Database MySQL:**
  - [x] Tạo database `meeting_ai` với bộ mã `utf8mb4` và collation `utf8mb4_unicode_ci`.
  - [x] Chạy DDL tạo 3 bảng quan hệ: `meetings`, `transcript_segments`, `action_items`.
- [x] **Backend Python (FastAPI):**
  - [x] Viết module `backend/database.py` kết nối SQLAlchemy qua driver `pymysql`.
  - [x] Định nghĩa các Models ORM trong `backend/models/schema.py`.
  - [x] Viết API `POST /api/upload`: nhận file (`.mp3`, `.wav`, `.m4a`), lưu vào thư mục `backend/storage/`, tạo bản ghi trong bảng `meetings` với trạng thái `UPLOADED` và trả về `meeting_id`.
- [x] **Frontend Web (HTML/CSS/JS):**
  - [x] Vùng chọn file có hỗ trợ kéo thả (`drag & drop`).
  - [x] Tích hợp thẻ `<audio>` để nghe thử (preview) âm thanh ngay trên trình duyệt khi vừa chọn file.
  - [x] Nút "🚀 Tải lên Server" gọi `fetch(POST /api/upload)`.
  - [x] Hiển thị Card thông báo xanh lá xác nhận file đã lưu thành công kèm mã cuộc họp `#ID`.

### 2. Giao diện Web nhìn thấy bằng mắt sau Giai đoạn 1
```
+---------------------------------------------------------------+
|                      🎙️ MEETING AI DASHBOARD                  |
+---------------------------------------------------------------+
|  [📁 Kéo thả hoặc Chọn file âm thanh (.mp3, .wav, .m4a)]      |
|  Đã chọn: hop_nhom_tuan_2.mp3 (12.4 MB)                       |
|  Nghe thử: [ ▶  || ----------------------- 00:00 / 03:20 ]     |
|                                                               |
|  [ 🚀 Tải lên Server ]                                        |
|                                                               |
|  +---------------------------------------------------------+  |
|  | ✓ Tải lên thành công! Cuộc họp #1 đã lưu vào MySQL      |  |
|  +---------------------------------------------------------+  |
+---------------------------------------------------------------+
```

### 3. Cách chạy kiểm tra ngay trên trình duyệt
1. Bật MySQL trong XAMPP / MySQL Workbench.
2. Chạy server: `uvicorn backend.main:app --reload`.
3. Mở `frontend/index.html` $\to$ chọn 1 file mp3 $\to$ nghe thử phát tốt $\to$ bấm "Tải lên" $\to$ Card xanh hiện lên.
4. Mở phpMyAdmin kiểm tra bảng `meetings` thấy có 1 dòng dữ liệu mới.

---

## GIAI ĐOẠN 2: BÓC BĂNG SPEECH-TO-TEXT & TÁCH NGƯỜI NÓI
> **Mục tiêu:** Chuyển đổi âm thanh thành kịch bản đối thoại, hiển thị trực quan theo từng người nói và đồng bộ âm thanh với văn bản 2 chiều.

### 1. Checklist công việc cần làm
- [x] **Backend Python (faster-whisper + pyannote.audio):**
  - [x] Cài đặt `faster-whisper`, `pyannote.audio`, `torch`, `torchaudio`.
  - [x] Chuẩn bị token Hugging Face đã chấp thuận điều khoản mô hình pyannote.
  - [x] Viết hàm chuẩn hóa âm thanh về 16kHz Mono bằng `ffmpeg`.
  - [x] Viết hàm bóc băng `transcribe()` bằng `faster-whisper` (bản `small`, `int8` chạy mượt trên CPU).
  - [x] Viết hàm tách người nói bằng `pyannote/speaker-diarization-3.1`.
  - [x] Cài đặt **Thuật toán Alignment (Maximum Overlap)** để gán câu thoại vào đúng người nói (`Người nói A`, `Người nói B`).
  - [x] Lưu các câu thoại vào bảng `transcript_segments` trong MySQL.
  - [x] Viết API `POST /api/meetings/{id}/transcribe` và `GET /api/meetings/{id}`.
- [x] **Frontend Web (Kịch bản đối thoại & Audio Sync):**
  - [x] Thêm nút bấm: "🎙️ Bắt đầu bóc băng & Nhận diện người nói".
  - [x] Hiển thị danh sách các câu thoại có mốc giờ `[mm:ss - mm:ss]` và Badge tên người nói đổi màu sinh động.
  - [x] **Đồng bộ âm thanh chiều 1:** Audio phát đến đâu, câu thoại sáng viền vàng (Highlight) và tự động cuộn màn hình tới đó.
  - [x] **Đồng bộ âm thanh chiều 2:** Click vào bất kỳ câu thoại nào trong kịch bản $\to$ audio nhảy tới đúng giây bắt đầu câu đó và phát.

### 2. Giao diện Web nhìn thấy bằng mắt sau Giai đoạn 2
```
+---------------------------------------------------------------+
|  Trình phát: [ ▶  || -----------------●----- 00:20 / 03:20 ]  |
+---------------------------------------------------------------+
|  KỊCH BẢN ĐỐI THOẠI CUỘC HỌP (Bấm vào câu để nghe):           |
|                                                               |
|  [00:00 - 00:15] [Người nói A]                                |
|  Chào các bạn, hôm nay chúng ta bắt đầu họp phân công đồ án.  |
|                                                               |
|  >>> [00:16 - 00:30] [Người nói B] (ĐANG PHÁT - SÁNG VIỀN) <<<|
|  Dạ em phụ trách thiết kế giao diện, nộp trước thứ Sáu tới.   |
|                                                               |
|  [00:31 - 00:45] [Người nói A]                                |
|  Tốt, còn Nam chịu trách nhiệm cơ sở dữ liệu MySQL nhé.       |
+---------------------------------------------------------------+
```

### 3. Cách chạy kiểm tra ngay trên trình duyệt
1. Sau khi upload file ở Giai đoạn 1 $\to$ Bấm nút "Bắt đầu bóc băng".
2. Đợi server xử lý xong $\to$ Kịch bản hiện ra trên màn hình.
3. Bấm Play audio $\to$ câu thoại tự động sáng theo từng giây nói.
4. Bấm chuột vào câu của Người nói B $\to$ Audio lập tức nhảy đến giây thứ 16.

---

## GIAI ĐOẠN 3: BÓC TÁCH VIỆC CẦN LÀM & HẠN CHÓT (NER HYBRID)
> **Mục tiêu:** Quét kịch bản cuộc họp để tự động nhận dạng ai được giao việc gì, deadline khi nào và hiển thị dạng bảng trực quan.

### 1. Checklist công việc cần làm
- [x] **Backend Python (Hugging Face NER + Temporal Parser):**
  - [x] Tải pipeline Token Classification từ Hugging Face: `NlpHUST/ner-vietnamese-electra-base`.
  - [x] Xây dựng bộ lọc từ khóa hành động giao việc: `["phụ trách", "chịu trách nhiệm", "nộp trước", "hoàn thành", "làm phần"]`.
  - [x] Bóc tách thực thể Tên người (`PER`) và Thời gian (`DATETIME`/`TIME`).
  - [x] Viết hàm đổi ngày tương đối: "thứ Sáu tuần sau", "ngày mai", "15/11" $\to$ ngày cụ thể dạng `YYYY-MM-DD`.
  - [x] Lưu các công việc vào bảng `action_items` trong MySQL.
  - [x] Viết API `POST /api/meetings/{id}/extract-actions`.
- [x] **Frontend Web (Bảng công việc Action Items):**
  - [x] Thêm nút bấm: "⚡ Bóc tách Việc cần làm & Deadline".
  - [x] Hiển thị Bảng quản lý công việc gồm 3 cột rõ ràng: *Người phụ trách | Nội dung công việc | Hạn chót*.
  - [x] Hạn chót được gắn Badge màu cam nổi bật (ví dụ: `2026-11-13 (Thứ Sáu tới)`).
  - [x] Cho phép người dùng chỉnh sửa nhanh trực tiếp trên bảng.

### 2. Giao diện Web nhìn thấy bằng mắt sau Giai đoạn 3
```
+---------------------------------------------------------------+
|  ✅ DANH SÁCH VIỆC CẦN LÀM (ACTION ITEMS ĐÃ BÓC TÁCH)        |
+--------------------+--------------------------+---------------+
| Người phụ trách    | Nội dung công việc       | Hạn chót      |
+--------------------+--------------------------+---------------+
| 👤 Tuấn            | Thiết kế giao diện web   | 🏷️ 13/11/2026  |
| 👤 Nam             | Làm cơ sở dữ liệu MySQL  | 🏷️ 15/11/2026  |
+--------------------+--------------------------+---------------+
| [ + Thêm việc thủ công ]                     [ 💾 Lưu thay đổi ]
+---------------------------------------------------------------+
```

### 3. Cách chạy kiểm tra ngay trên trình duyệt
1. Khi đã có kịch bản đối thoại $\to$ Bấm nút "Bóc tách Việc cần làm & Deadline".
2. Bảng Action Items xuất hiện ngay phía dưới kịch bản với đầy đủ tên người, công việc và ngày deadline chuẩn hóa.

---

## GIAI ĐOẠN 4: TÓM TẮT CUỘC HỌP TỰ ĐỘNG (VIT5 MAP-REDUCE)
> **Mục tiêu:** Tự động đọc toàn bộ kịch bản và cô đọng thành biên bản tóm tắt 3 phần súc tích.

### 1. Checklist công việc cần làm
- [ ] **Backend Python (ViT5 Seq2Seq + Map-Reduce Chunking):**
  - [ ] Tải mô hình `VietAI/vit5-base-vietnews-summarization` từ Hugging Face.
  - [ ] Cài đặt thuật toán **Map-Reduce Chunking**:
    - Cắt kịch bản dài thành các khối 400 từ ngắt theo dấu câu.
    - Map: Chạy ViT5 tóm tắt từng khối con.
    - Reduce: Gộp các tóm tắt con và tóm tắt lần cuối để sinh biên bản tổng thể.
  - [ ] Lưu bản tóm tắt vào cột `summary` trong bảng `meetings`.
  - [ ] Viết API `POST /api/meetings/{id}/summarize`.
- [ ] **Frontend Web (Thẻ Biên bản Tóm tắt):**
  - [ ] Thêm nút bấm: "📝 Tóm tắt cuộc họp tự động".
  - [ ] Hiển thị Thẻ Biên bản Tóm tắt (Summary Card) chuyên nghiệp gồm 3 mục rõ ràng:
    - 🎯 *Mục tiêu cuộc họp*
    - 💬 *Nội dung thảo luận chính*
    - 📌 *Các quyết định đã thống nhất*
  - [ ] Cho phép người dùng click vào gõ chỉnh sửa trực tiếp (`contenteditable`).

### 2. Giao diện Web nhìn thấy bằng mắt sau Giai đoạn 4
```
+---------------------------------------------------------------+
|  📝 BIÊN BẢN TÓM TẮT CUỘC HỌP                                 |
+---------------------------------------------------------------+
|  🎯 Mục tiêu: Cuộc họp triển khai tiến độ đồ án Meeting AI.    |
|                                                               |
|  💬 Thảo luận chính: Nhóm đã thống nhất sử dụng kiến trúc     |
|     Client-Server với FastAPI và CSDL MySQL.                  |
|                                                               |
|  📌 Quyết định: Phân công Tuấn hoàn thành giao diện trước     |
|     13/11 và Nam hoàn thiện CSDL MySQL trước ngày 15/11.      |
+---------------------------------------------------------------+
```

---

## GIAI ĐOẠN 5: TỰ ĐỘNG HÓA 1-CLICK & XUẤT FILE WORD (.DOCX)
> **Mục tiêu:** Xâu chuỗi toàn bộ pipeline thành 1 nút bấm tự động duy nhất và xuất file Word biên bản hoàn chỉnh.

### 1. Checklist công việc cần làm
- [ ] **Backend Python (Orchestrator & python-docx):**
  - [ ] Viết Orchestrator điều phối chạy ngầm qua `BackgroundTasks`: `Upload -> ASR & Diarization -> Alignment -> NER -> ViT5 Summarization -> status=COMPLETED`.
  - [ ] Viết module `backend/pipeline/export_docx.py` dùng `python-docx`: tạo file Word có tiêu đề, ngày họp, tóm tắt, bảng việc cần làm và kịch bản chi tiết.
  - [ ] Viết API `GET /api/meetings/{id}/export`: trả về file Word đính kèm để trình duyệt tự động tải xuống.
- [ ] **Frontend Web (Dashboard hoàn chỉnh & Xuất file):**
  - [ ] Thiết kế lại giao diện dạng Dashboard 2 cột (Cột trái: Trình phát + Kịch bản; Cột phải: Tóm tắt + Bảng việc).
  - [ ] Nút lớn: "🚀 Xử lý toàn bộ tự động (1-Click)".
  - [ ] Thanh trạng thái tiến trình (Live Progress Bar) báo tiến độ từng bước.
  - [ ] Nút xanh lá: "📥 Tải Biên bản Word (.docx)" $\to$ Tải file Word về máy chỉ sau 1 click.

### 2. Giao diện Dashboard hoàn chỉnh sau Giai đoạn 5
```
+-----------------------------------------------------------------------------+
|                            🎙️ MEETING AI DASHBOARD                          |
+-----------------------------------------------------------------------------+
| [ Tải file âm thanh ] -> [ 🚀 Xử lý toàn bộ 1-Click ] -> [ Trạng thái: 100% ] |
+--------------------------------------+--------------------------------------+
| CỘT TRÁI: NGHE LẠI & KỊCH BẢN        | CỘT PHẢI: TÓM TẮT & CÔNG VIỆC        |
+--------------------------------------+--------------------------------------+
| [ ▶ || -------------- 00:25 / 03:20 ]| 📝 BIÊN BẢN TÓM TẮT:                 |
|                                      | • Mục tiêu cuộc họp: ...             |
| [00:00 - 00:15] [Người nói A]:       | • Thảo luận & Quyết định: ...        |
| Chào các bạn, hôm nay họp đồ án...   |--------------------------------------|
|                                      | ✅ VIỆC CẦN LÀM & DEADLINE:          |
| >>> [00:16 - 00:30] [Người nói B]:   | • Tuấn: Thiết kế giao diện (13/11)   |
| Dạ em phụ trách giao diện... (SÁNG)  | • Nam: Thiết kế CSDL MySQL (15/11)   |
|                                      |--------------------------------------|
| [00:31 - 00:45] [Người nói A]:       | [ 📥 Tải Biên bản Word (.docx) ]     |
| Tốt, còn Nam làm CSDL nhé...         |                                      |
+--------------------------------------+--------------------------------------+
```

---

## GIAI ĐOẠN 6: TAB BÁO CÁO THỰC NGHIỆM & DEMO BẢO VỆ
> **Mục tiêu:** Thu thập các số liệu khoa học chính xác và tạo màn hình báo cáo phục vụ bảo vệ đồ án trước Hội đồng.

### 1. Checklist công việc cần làm
- [ ] **Backend Python (Đo đạc chỉ số):**
  - [ ] Dùng `jiwer` đo WER (Word Error Rate) của Whisper trên 3 file mẫu.
  - [ ] Dùng `rouge-score` đo ROUGE-1, ROUGE-2, ROUGE-L của ViT5.
  - [ ] Đo thời gian xử lý thực tế (Latency / Real-Time Factor).
- [ ] **Frontend Web (Màn hình Báo cáo Thực nghiệm):**
  - [ ] Thêm thanh chuyển Tab ở góc trên: `[Ứng dụng chính]` và `[📊 Báo cáo Thực nghiệm AI]`.
  - [ ] Khi click sang Tab Báo cáo: Hiển thị bảng số liệu so sánh mô hình phục vụ trình chiếu trực tiếp cho giảng viên.
- [ ] **Báo cáo & Slide:**
  - [ ] Hoàn thiện báo cáo đồ án (PDF).
  - [ ] Chuẩn bị slide thuyết trình (Canva/PPT) và quay video demo 3 phút dự phòng.
