# KẾ HOẠCH DỰ ÁN MEETING AI THEO TỪNG CHỨC NĂNG LŨY TIẾN
### (MỖI GIAI ĐOẠN ĐỀU CÓ GIAO DIỆN WEB TRỰC QUAN ĐỂ CHẠY THỬ & THEO DÕI NGAY)

> **Kiến trúc:** Backend Python (FastAPI + Pretrained AI Hugging Face + MySQL) & Frontend Web (HTML + CSS + JavaScript).  
> **Nguyên tắc phát triển:** *Lũy tiến chức năng (Progressive / Vertical Slice)* — Làm xong chức năng nào là mở Web lên xem, bấm thử và kiểm tra ngay kết quả trực quan của chức năng đó!

---

## BẢNG TỔNG QUAN 6 GIAI ĐOẠN CHỨC NĂNG & GIAO DIỆN TƯƠNG ỨNG

```
[Giai đoạn 1] Upload Audio & Quản lý CSDL MySQL 
  ↳ Giao diện: Chọn file, nghe thử, Card thông tin file & Trạng thái lưu CSDL
       ↓
[Giai đoạn 2] Speech-to-Text & Tách người nói (Whisper + pyannote)
  ↳ Giao diện: Kịch bản đối thoại đổi màu theo người nói, mốc giờ [mm:ss], nghe đâu sáng đó
       ↓
[Giai đoạn 3] Bóc tách Công việc & Deadline (NER Hybrid)
  ↳ Giao diện: Bảng công việc trực quan (Ai làm, việc gì, hạn chót YYYY-MM-DD), sửa được trực tiếp
       ↓
[Giai đoạn 4] Phân loại câu và biên bản trích xuất (TF-IDF + Logistic Regression)
  ↳ Giao diện: Nội dung chính, quyết định cần xác nhận, công việc và câu nguồn
       ↓
[Giai đoạn 5] Tự động hóa 1-Click & Xuất file Word (.docx)
  ↳ Giao diện: Thanh tiến trình từng bước AI, nút tải file Word tải về máy tức thì
       ↓
[Giai đoạn 6] Bảng đo đạc thực nghiệm (WER, ROUGE, F1) & Demo bảo vệ
  ↳ Giao diện: Tab phụ "Báo cáo thực nghiệm" phục vụ trình chiếu trực tiếp cho giảng viên
```

---

## GIAI ĐOẠN 1: TIẾP NHẬN AUDIO & QUẢN LÝ DỮ LIỆU MYSQL
*Chức năng nền tảng: Người dùng chọn file âm thanh, nghe thử và lưu trữ an toàn vào hệ thống.*

### 1.1. Xử lý Backend (Python)
- **Công nghệ:** FastAPI, SQLAlchemy, PyMySQL.
- **Nhiệm vụ:**
  - Tạo CSDL MySQL `meeting_ai` với 3 bảng: `meetings`, `transcript_segments`, `action_items`.
  - Cung cấp API `POST /api/upload`: Tiếp nhận file âm thanh (`.mp3`, `.wav`, `.m4a`), lưu vào thư mục `backend/storage/`, tạo một dòng trong bảng `meetings` với trạng thái `UPLOADED` và trả về `meeting_id`.

### 1.2. Giao diện Web trực quan (HTML/CSS/JS)
- **Vùng chọn file (Drag & Drop):** Kéo thả hoặc bấm nút chọn file âm thanh.
- **Trình phát nghe thử (Audio Preview):** Ngay khi chọn file, thẻ `<audio>` kích hoạt để người dùng nghe kiểm tra file trước khi gửi.
- **Card thông tin cuộc họp:** Sau khi bấm nút *"Tải lên Server"*, giao diện hiển thị ngay một thẻ Card xanh lá:
  - Tên file: `hop_nhom_tuan_2.mp3`
  - Kích thước: `12.4 MB`
  - Mã cuộc họp: `#1`
  - Trạng thái: `Đã lưu thành công vào MySQL (UPLOADED)`

### 1.3. Mô phỏng giao diện sau Giai đoạn 1 (Wireframe)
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

### 1.4. Cách chạy & Kiểm tra ngay
1. Bật MySQL (XAMPP hoặc MySQL Workbench).
2. Chạy server: `uvicorn backend.main:app --reload`.
3. Mở file `frontend/index.html` trên trình duyệt Chrome.
4. Chọn 1 file âm thanh bất kỳ $\to$ nghe thử $\to$ bấm **Tải lên Server** $\to$ kiểm tra trong phpMyAdmin bảng `meetings` thấy xuất hiện 1 dòng dữ liệu mới.

---

## GIAI ĐOẠN 2: BÓC BĂNG & PHÂN TÁCH NGƯỜI NÓI (WHISPER + PYANNOTE)
*Chức năng bóc băng: Tự động chuyển đổi âm thanh thành kịch bản đối thoại có tên người nói và mốc thời gian.*

### 2.1. Xử lý Backend (Python)
- **Công nghệ & Mô hình:** `faster-whisper` (bản `small`, chạy CPU `int8`), `pyannote/speaker-diarization-3.1` (Hugging Face Hub), `ffmpeg`.
- **Nhiệm vụ:**
  - Chuẩn hóa âm thanh về 16kHz Mono.
  - Chạy Whisper lấy các câu thoại kèm mốc thời gian (`start`, `end`, `text`).
  - Chạy pyannote lấy các đoạn người nói (`start`, `end`, `speaker`).
  - Chạy thuật toán Alignment ghép cặp: câu nào của người nào.
  - Lưu toàn bộ câu thoại vào bảng `transcript_segments` trong MySQL.
  - Cung cấp API `POST /api/meetings/{id}/transcribe` và `GET /api/meetings/{id}/transcript`.

### 2.2. Giao diện Web trực quan (HTML/CSS/JS)
- **Nút hành động:** Xuất hiện nút bấm màu tím: *"🎙️ Bắt đầu bóc băng & Nhận diện người nói"*.
- **Hiển thị Kịch bản đối thoại sống động (Transcript Viewer):**
  - Mỗi câu nói được đặt trong một khối bo góc đẹp mắt.
  - Có nhãn tên người nói đổi màu: **Người nói A** (Badge xanh dương), **Người nói B** (Badge xanh lá).
  - Có mốc thời gian rõ ràng: `[00:15 - 00:45]`.
- **Tương tác đồng bộ 2 chiều (Audio Sync):**
  - Khi bấm nút `Play` trên trình phát âm thanh, audio phát tới đâu thì câu thoại tương ứng được **tô viền vàng phát sáng (Highlight)** và màn hình **tự động cuộn theo**!
  - Người dùng bấm chuột vào bất kỳ câu nào trong kịch bản $\to$ Audio ngay lập tức nhảy tới đúng giây bắt đầu câu đó!

### 2.3. Mô phỏng giao diện sau Giai đoạn 2 (Wireframe)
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

---

## GIAI ĐOẠN 3: BÓC TÁCH CÔNG VIỆC & HẠN CHÓT (NER HYBRID)
*Chức năng trích xuất thông tin: Tự động phát hiện ai được giao việc gì, deadline khi nào.*

### 3.1. Xử lý Backend (Python)
- **Công nghệ & Mô hình:** Pretrained Hugging Face Token Classification (`NlpHUST/ner-vietnamese-electra-base`), Regex & Temporal Normalizer.
- **Nhiệm vụ:**
  - Quét kịch bản: nhận diện câu có ý định giao việc ("phụ trách", "chịu trách nhiệm", "nộp trước", "hoàn thành").
  - Trích xuất: Tên người làm (`assignee`), công việc (`task_description`), hạn chót (`deadline_raw`).
  - Chuẩn hóa ngày tháng: Đổi "thứ Sáu tuần sau", "ngày mai", "15/11" thành ngày `YYYY-MM-DD`.
  - Lưu kết quả vào bảng `action_items` trong MySQL.
  - Cung cấp API `POST /api/meetings/{id}/extract-actions`.

### 3.2. Giao diện Web trực quan (HTML/CSS/JS)
- **Nút hành động:** Xuất hiện nút màu cam: *"⚡ Bóc tách Việc cần làm & Deadline"*.
- **Bảng phân công việc trực quan (Action Items Table):**
  - Cột 1: **Người phụ trách** (hiển thị kèm icon thành viên).
  - Cột 2: **Nội dung công việc** (văn bản rõ ràng).
  - Cột 3: **Hạn chót** (Badge màu cam: ví dụ `2026-11-13 (Thứ Sáu tới)`).
  - Cho phép người dùng bấm đúp chuột để chỉnh sửa nhanh nội dung hoặc sửa hạn chót nếu muốn!

### 3.3. Mô phỏng giao diện sau Giai đoạn 3 (Wireframe)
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
*Chức năng xuất bản: Gom tất cả các bước thành dòng chảy tự động và tải file Word về máy.*

### 5.1. Xử lý Backend (Python)
- **Công nghệ:** `fastapi.BackgroundTasks`, thư viện `python-docx`.
- **Nhiệm vụ:**
  - Viết Orchestrator chạy tự động liên hoàn: `Upload -> ASR & Diarization -> Alignment -> NER -> Tóm tắt -> Đánh dấu COMPLETED`.
  - Tạo endpoint `GET /api/meetings/{id}/export`: Đọc dữ liệu từ 3 bảng trong MySQL và kết xuất ra file Word `.docx` chuẩn mẫu văn bản công ty/trường học.

### 5.2. Giao diện Web trực quan (HTML/CSS/JS)
- **Chế độ 1-Click thông minh:**
  - Người dùng chỉ cần thả file âm thanh vào và bấm duy nhất 1 nút lớn: *"🚀 Xử lý toàn bộ tự động"*.
- **Thanh trạng thái tiến trình (Live Progress Tracker):**
  - Hiển thị từng bước đang chạy bằng hiệu ứng sinh động:
    - `[✓] 1. Tải file âm thanh lên server`
    - `[✓] 2. Bóc băng giọng nói (Whisper)`
    - `[✓] 3. Phân tách người nói (pyannote)`
    - `[✓] 4. Trích xuất việc & Deadline (NER)`
    - `[✓] 5. Tóm tắt nội dung (ViT5)`
    - `[🎉] HOÀN TẤT 100%!`
- **Nút tải file Word:** Nút xanh lá nổi bật *"📥 Tải Biên bản Word (.docx)"* $\to$ Click là trình duyệt tải ngay file Word về máy!

### 5.3. Bố cục Dashboard hoàn chỉnh sau Giai đoạn 5 (Cột đôi trực quan)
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

## GIAI ĐOẠN 6: TAB BÁO CÁO ĐỊNH LƯỢNG KHOA HỌC & DEMO BẢO VỆ
*Chức năng học thuật: Báo cáo số liệu thực nghiệm đo đạc chính xác để bảo vệ đồ án đạt điểm tối đa.*

### 6.1. Xử lý Backend (Python)
- **Thư viện:** `jiwer` (tính Word Error Rate), `rouge-score` (tính ROUGE-1/2/L).
- **Nhiệm vụ:**
  - Viết sẵn script đánh giá trên 3 file âm thanh mẫu kèm bản chép tay chuẩn.
  - Cung cấp API `GET /api/benchmark`: Trả về các chỉ số đo đạc thực tế của hệ thống.

### 6.2. Giao diện Web trực quan (HTML/CSS/JS)
- Thêm một thanh chuyển Tab nhỏ ở góc trên màn hình:
  - `Tab 1: Ứng dụng Ghi biên bản (Dashboard chính)`
  - `Tab 2: 📊 Báo cáo Thực nghiệm & Đánh giá AI`
- **Nội dung Tab 2 hiển thị các bảng khoa học cực kỳ thuyết phục:**
  1. *Bảng 1 (ASR):* Đo chỉ số **WER (Word Error Rate)** của Whisper trên 3 đoạn ghi âm mẫu (đạt độ chính xác 90% - 94%).
  2. *Bảng 2 (Tóm tắt):* Đo chỉ số **ROUGE-1, ROUGE-2, ROUGE-L** của ViT5.
  3. *Bảng 3 (Hiệu năng hệ thống):* Tỷ lệ thời gian xử lý thực tế ($\text{RTF} \approx 0.3$, file 5 phút xử lý xong trong 1.5 phút).

---

## TỔNG KẾT: TẠI SAO LÀM THEO PLAN NÀY LẠI DỄ DÀNG & CHẮC THẮNG?

1. **Không bao giờ bị "mù mờ" kết quả:** Cứ code xong một khối Backend là viết vài dòng Javascript hiển thị lên Web ngay. Bạn luôn nhìn thấy thành quả chạy trước mắt.
2. **Dễ chia việc và kiểm thử:** Nếu lỗi ở khâu nào (ASR, hay NER, hay Tóm tắt), bạn phát hiện ngay trên giao diện Web mà không cần đoán mò.
3. **Demo bảo vệ cực kỳ ăn điểm:** Thầy cô vừa được trải nghiệm trực tiếp tính năng nghe đồng bộ âm thanh hiện đại, vừa nhìn thấy các bảng số liệu đo đạc khoa học ở Tab Đánh giá.
