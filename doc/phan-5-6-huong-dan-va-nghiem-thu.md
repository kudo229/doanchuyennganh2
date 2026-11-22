# Phần 5 và phần 6

Ngày cập nhật: 22/11/2026. Đây là phần triển khai nối tiếp pipeline và classifier của phần 1–4. Số đo bên dưới phân biệt kiểm tra chức năng, tập phát triển tự sinh và đánh giá chất lượng có bản chuẩn.

## Phần 5 đã triển khai

- Chọn âm thanh, bấm **Chạy toàn bộ quy trình**: tải lên, chuẩn hóa, Whisper Small, Pyannote (nếu chọn tự động), ghép câu, NER, classifier và lưu biên bản.
- Job được lưu trong `process_jobs`. Trang đọc tiến độ mỗi 2 giây; đóng trang không hủy công việc. Khi mở lại cuộc họp, app đọc tác vụ mới nhất từ DB.
- Một worker AI trong một tiến trình Uvicorn. Chặn hai job cùng cuộc họp bằng khóa duy nhất trong DB; khóa tài nguyên giữa pipeline và các nút ASR/NER/tóm tắt thủ công. Chạy đúng một worker Uvicorn trên máy này.
- Có chế độ **Một người nói / bài giảng**, bỏ Pyannote. Chỉ dùng khi biết nguồn có một người nói. Đây là cấu hình do người dùng chọn, không phải kết quả tự nhận diện số người.
- Có thể dùng lại bản chép lời và công việc đã lưu. Mặc định này giữ các công việc đã sửa. Nếu bỏ dùng lại, pipeline thay bản chép lời và trích lại công việc.
- Hủy tác vụ có hiệu lực giữa các bước; không ngắt ngay một lời gọi native đang chạy. Khi backend bị tắt, lease quá 120 giây được đánh dấu `INTERRUPTED`; bấm chạy lại để dùng phần đã lưu. Không tự tiếp tục từ giữa một lời gọi Whisper/Pyannote.
- Thanh phần trăm báo mốc bước, không phải ETA. Không còn thông báo cố định 10–30 giây cho file dài.
- Xuất `.docx` từ lần tóm tắt đang chọn, gồm nội dung hiển thị/bản sửa, quyết định dự đoán, bảng việc và tùy chọn câu nguồn. Có cảnh báo bản nháp. Từ chối xuất nhầm bản cũ khi nguồn đã thay đổi; API `allow_stale=true` cho phép xuất bản lịch sử có nhãn rõ.
- Dashboard hai cột ở màn hình từ 1.250 px; màn hình nhỏ xếp dọc. Trình phát được đưa cùng kịch bản khi mở cuộc họp đã bóc băng.

## Phần 6 đã triển khai

Tab **Báo cáo thực nghiệm AI** gồm bảng so sánh classifier từ báo cáo huấn luyện đã lưu, latency/RTF của job và đối chiếu từng cuộc họp bằng bản chuẩn.

1. **Classifier:** 750 câu train / 195 câu dev, chia 16/4 nhóm tình huống. Dataset synthetic chưa kiểm duyệt; đây là điểm phát triển, chưa phải điểm test trên cuộc họp thật. Không gán kết quả này cho chất lượng tóm tắt nói chung.
2. **WER:** dùng jiwer, chuẩn hóa Unicode NFC, chữ thường, bỏ dấu câu. Đơn vị là chuỗi cách trắng, gần với âm tiết tiếng Việt. Công bố S/D/I/H và số đơn vị chuẩn. WER có thể vượt 100% khi nhiều từ chèn.
3. **ROUGE-1/2/L:** dùng tokenizer Unicode tiếng Việt, không dùng bộ tách chữ ASCII hoặc stemming tiếng Anh mặc định. Có thể chọn bản trích nguồn/bản sửa hoặc bản ViT5 sinh, cùng một run cụ thể. ROUGE đo độ trùng lặp với bản chuẩn, không xác minh tính đúng sự thật.
4. **Công việc:** precision/recall/F1 khớp chính xác bộ người phụ trách, nội dung và hạn thô sau chuẩn hóa. Khác cách diễn đạt vẫn có thể không khớp; không coi điểm này là đánh giá ngữ nghĩa.
5. **RTF âm thanh:** tổng thời gian chuẩn hóa, ASR, tách người nói nếu bật, ghép/lưu chia thời lượng audio. Không gồm NER/tóm tắt. Tổng latency toàn job được báo riêng. Dùng lại transcript không tính RTF. Không so hai cấu hình tự động/một người như cùng một phép thử.

Bản chuẩn phải được người dùng kiểm tra và ghi tên người đối chiếu. Bỏ trống loại chưa có chuẩn. App không tự tạo điểm chất lượng từ chính đầu ra AI. Mỗi lần đối chiếu lưu tham chiếu, kết quả và hash nguồn trong `evaluation_runs`; nguồn sửa sau đó được đánh dấu đã thay đổi.

## Bằng chứng kiểm tra

- 53 bài hồi quy phần 4: đạt trước khi ghép UI cuối; chạy lại khi nghiệm thu cuối.
- 12 bài phần 5–6: API HTTP qua TestClient, SQLite tách biệt, classifier/ROUGE/jiwer/Word thật; lỗi ASR và hủy được mô phỏng rõ để kiểm tra nhánh lỗi. Đây không phải thử chất lượng ASR.
- Trình duyệt Chrome: kiểm tra chọn cấu hình, khóa nút khi chạy, hủy, hai tab, báo cáo và chiều rộng mobile. API trong bài UI được mô phỏng.
- HTTP thật với mô hình local, SQLite/storage riêng: mẫu 14 giây chế độ một người, 2 đoạn, 0 việc, hoàn thành 4,897 giây; mẫu 55 giây tự động, 2 người, 11 đoạn, 3 việc, hoàn thành 39,8498 giây. CPU, Torch 4 luồng; số đo gồm trạng thái cache lúc thử. Đây là hai lần thử chức năng, không đủ đánh giá hiệu năng chung.
- Chi tiết thời gian: `experiments/phase6/live-acceptance.json`. Biên bản mẫu: `experiments/phase6/bien-ban-mau.docx`. Không dùng DB hoặc ghi đè cuộc họp riêng của người dùng trong lượt smoke này.

## Chạy trên máy hiện tại

Từ PowerShell:

```powershell
cd D:\doanchuyennghanh2-main\doanchuyennghanh2-main
powershell -ExecutionPolicy Bypass -File .\scripts\start_meeting_ai.ps1
```

Mở `http://127.0.0.1:8000/workspace.html`, làm mới cứng Ctrl+F5. Nếu app đang chạy, launcher báo URL thay vì mở tiến trình thứ hai. Nếu vừa cập nhật code, Ctrl+C cửa sổ backend cũ rồi chạy lại. Cổng bận bởi app khác: thêm `-Port 8002`; frontend gọi API cùng origin nên vẫn hoạt động.

Ở máy mới, cài requirements gốc, requirements phần 4 theo hướng dẫn hiện có, thêm `requirements-phase56.txt`, FFmpeg, model local và `.env` của máy đó. Chạy `python scripts/migrate_phase56.py --apply` đúng môi trường Python. Migration chỉ thêm hai bảng; không xóa DB, đổi root hoặc chỉnh sáu bảng cũ. Có thể chỉ định launcher `-Python đường_dẫn_python.exe`.

## Demo bảo vệ khoảng 3 phút

| Thời gian | Thao tác và nội dung trình bày |
|---|---|
| 0:00–0:25 | Nêu đầu vào audio, đầu ra bản chép lời có người nói, công việc, biên bản có nguồn. |
| 0:25–1:05 | Chọn mẫu ngắn; chạy toàn bộ, giải thích các bước và mốc tiến độ. Model chạy local. |
| 1:05–1:35 | Mở kết quả, bấm câu để nghe lại; đối chiếu ba công việc và thời hạn, chỉnh nếu cần. |
| 1:35–2:00 | Giải thích phần 4 TF-IDF + Logistic Regression tự huấn luyện trên nhãn synthetic. ViT5 là thử nghiệm bổ sung. |
| 2:00–2:25 | Tải Word, mở biên bản. Nêu bản nháp và câu nguồn để người kiểm tra. |
| 2:25–3:00 | Chuyển tab báo cáo; phân biệt điểm dev synthetic với đánh giá thực tế, trình bày thời gian xử lý và giới hạn. |

Khi trình bày, chuẩn bị sẵn một cuộc họp hoàn thành để không phải đợi file dài trên CPU. Không tuyên bố độ chính xác WER/ROUGE trên ba cuộc họp thật nếu chưa có bản chuẩn được người kiểm tra xác nhận. Báo cáo nghiệm thu PDF đi kèm chỉ trình bày phần đã đo. Video quay màn hình thực tế và số đo chất lượng trên ba bản chuẩn vẫn cần được bổ sung khi nhóm có dữ liệu được kiểm duyệt; không thay bằng video hoặc điểm giả.

## Giới hạn triển khai

Job runner phục vụ demo local một tiến trình, không phải hàng đợi phân tán. Cơ chế đăng nhập hiện tại của dự án chưa phải xác thực token cho mọi API; giữ app trên localhost, không xem việc truyền `user_id` là ranh giới bảo mật triển khai công khai. CPU 4 luồng áp dụng cho Torch; tốc độ phụ thuộc thời lượng, máy và cache. Dữ liệu synthetic vẫn cần kiểm duyệt độc lập trước khi kết luận chất lượng thực tế.
