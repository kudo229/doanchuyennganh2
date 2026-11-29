> Cập nhật triển khai 22/11/2026: phần 5 đã có pipeline nền, tiến độ lưu DB và xuất Word. Phần 6 đã có tab benchmark, bộ đo có bản chuẩn và báo cáo nghiệm thu. Chi tiết và giới hạn: [Hướng dẫn phần 5–6](phan-5-6-huong-dan-va-nghiem-thu.md). Kế hoạch cũ bên dưới nhắc ViT5 mặc định; app hiện dùng classifier + trích nguồn, ViT5 là tùy chọn. Chưa có điểm chất lượng trên ba cuộc họp thật đã kiểm duyệt, slide và video bảo vệ thực tế.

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
- [ ] [Giai đoạn 4: Phân loại câu và biên bản trích xuất](#giai-đoạn-4-phân-loại-câu-và-tóm-tắt-biên-bản-trích-xuất)  
  *(Web: Nội dung chính, quyết định cần xác nhận, công việc và câu nguồn)*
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

## GIAI ĐOẠN 4: PHÂN LOẠI CÂU VÀ TÓM TẮT BIÊN BẢN TRÍCH XUẤT

> **Phương án hiện hành:** TF-IDF + Logistic Regression tự huấn luyện để phân loại câu, chọn nội dung quan trọng và tạo biên bản trích xuất có câu nguồn. Không dùng ViT5 hoặc TextRank trong luồng chính trên app. Phần chức năng đã triển khai; chất lượng tóm tắt vẫn cần tiếp tục cải thiện và đánh giá bằng bản chuẩn độc lập.

### 4.1. Phạm vi và đóng góp NLP

- Đọc transcript có người nói, mốc thời gian từ phần 2 và công việc/thời hạn từ phần 3; không thay thế ASR, diarization hoặc NER.
- Đóng góp chính: xây bộ dữ liệu, định nghĩa nhãn, chuẩn bị dữ liệu, huấn luyện và so sánh classifier, chọn nội dung, giảm trùng và tổ chức biên bản có nguồn.
- Mô hình triển khai: `models/phase4-classical/classifier.json`, TF-IDF + Logistic Regression unigram. Nhánh `trained` không chạy TextRank. Không fine-tune ViT5 trong phương án này.

### 4.2. Dữ liệu và huấn luyện

- [x] Xây 100 hội thoại tiếng Việt tổng hợp, gồm 20 chuỗi tình huống × 5 hội thoại, tổng 2.000 câu.
- [x] Bỏ câu trùng hoàn toàn để chuẩn bị dữ liệu classifier: còn 945 câu; train 750 câu thuộc 16 nhóm, dev 195 câu thuộc 4 nhóm, seed 42.
- [x] Chia theo `group_id`, kiểm tra trùng văn bản giữa train/dev; chỉ fit TF-IDF trên tập train.
- [x] Dùng bốn nhãn: `THAO_LUAN`, `QUYET_DINH`, `GIAO_VIEC`, `KHAC`.
- [x] So sánh bộ luật, Dummy, Naive Bayes, Logistic Regression và Linear SVM; chọn LR unigram để triển khai.
- [ ] Rà soát nhãn và chuẩn bị tập kiểm thử cuộc họp thực tế được kiểm duyệt độc lập.

Dữ liệu chính lưu tại `data/phase4/synthetic_100/`; bản dùng train sau bỏ trùng nằm trong `training-deduplicated/`. Đây là dữ liệu tự tạo, nhãn còn nháp, không phải dataset đã được con người xác nhận. Chưa có tập test thực độc lập; không mô tả 195 câu dev là tập test cuối.

Trên cùng dev nháp, LR unigram đạt Macro-F1 **0,9650**, Accuracy **0,9744**. SVM bigram đạt cùng điểm ở lần chạy này; chọn LR unigram vì ít đặc trưng hơn. Các khuôn diễn đạt vẫn có thể giống nhau giữa nhóm nên điểm này có thể lạc quan; không suy ra độ đúng của biên bản hoặc chất lượng trên cuộc họp thật.

### 4.3. Quy trình xử lý phần 4

1. Tách các đoạn thoại thành đơn vị câu; giữ người nói, mốc thời gian và định danh câu nguồn.
2. Biểu diễn câu bằng TF-IDF và dự đoán loại câu bằng Logistic Regression đã huấn luyện.
3. Chọn câu quan trọng trong giới hạn độ dài, ưu tiên nội dung thảo luận, quyết định và giao việc; giữ thứ tự hội thoại và kiểm tra trùng lặp.
4. Tổ chức biên bản theo tiến độ/nội dung trao đổi, giao việc/thời hạn và quyết định cần xác nhận. Ghép bản chụp công việc từ phần 3 để đối chiếu người phụ trách, nội dung và hạn chót.
5. Lưu nội dung hiển thị, câu nguồn, thông tin classifier và lịch sử từng lần; giữ riêng bản người dùng sửa. Đánh dấu biên bản cũ nếu transcript hoặc công việc thay đổi.

Đây là **tóm tắt trích xuất**, không phải mô hình tự viết lại mọi câu thành văn bản mới. Lỗi bóc băng có thể còn trong bản trích; không tự đoán sửa tên người, phủ định, con số hoặc thời hạn. Câu được gán nhãn quyết định chưa đồng nghĩa là quyết định cuối cùng đã được xác nhận.

### 4.4. Backend và giao diện

- [x] API `POST /api/meetings/{id}/summarize`, `GET /api/meetings/{id}/summary`, `PUT /api/meetings/{id}/summary` và lịch sử qua `GET /api/meetings/{id}/summary-runs`.
- [x] Lưu `summary_runs`, `summary_revisions`; trạng thái biên bản độc lập với trạng thái bóc băng.
- [x] Khối riêng **4. Tóm tắt và biên bản**, nút **Tạo biên bản**, hiển thị nội dung chính, câu quyết định, công việc và câu nguồn có thể nghe lại.
- [x] Cho sửa/lưu nội dung, chọn bản lịch sử và nhận cảnh báo cần cập nhật.
- [x] Dùng cố định model đã huấn luyện: không có dropdown A/B/C, chọn classifier, ViT5 hoặc checkbox thử nghiệm trong luồng sử dụng chính. Cấu hình backend cho phép artifact nhãn nháp hiện hành; trạng thái nhãn chưa duyệt vẫn được ghi đúng.

### 4.5. Đối chứng, kiểm tra và phần cần cải thiện

- [x] Giữ TextRank, ViT5 và bộ luật ở vai trò đối chứng/nghiên cứu và đọc kết quả lịch sử; không gọi chúng thay mô hình chính trên giao diện.
- [x] Kiểm tra tích hợp lưu/lấy/sửa biên bản, lịch sử, câu nguồn và model thật; kiểm tra không gọi TextRank/ViT5 trong nhánh chính.
- [ ] Cải thiện việc bỏ câu hỏi/chào hỏi ít thông tin, giảm trùng giữa nội dung chính và bảng công việc, trình bày biên bản gọn hơn. Đây là công việc tiếp theo, không ghi là đã hoàn thành.
- [ ] Đánh giá trên nhiều transcript thực với bản chuẩn: độ bao phủ ý quan trọng, lặp ý, sai người, sai thời hạn, ROUGE và thời gian xử lý. Tách điểm classifier khỏi chất lượng biên bản; không tính phần công việc ghép thêm là bằng chứng mô hình tự sinh đúng.

Chi tiết dữ liệu, điểm dev và model: [Model phần 4](phase4-synthetic-100-model.md). Phần 5–6 có thể sử dụng đầu ra biên bản này; các nội dung khác của kế hoạch dưới đây được giữ nguyên từ bản gốc, không phải xác nhận lại trạng thái nghiệm thu của từng phần.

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
