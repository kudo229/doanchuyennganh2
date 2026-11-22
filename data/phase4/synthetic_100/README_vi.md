# 100 hội thoại tiếng Việt tổng hợp cho phần 4

## Phạm vi

100 hội thoại / 2.000 câu, gồm 20 chuỗi chủ đề × 5 giai đoạn: khởi động, lập kế hoạch, rà soát tiến độ, xử lý thay đổi, nghiệm thu/bàn giao. Có lĩnh vực phần mềm, marketing, thư viện, sự kiện, đào tạo, vận hành, môi trường và dịch vụ sinh viên.

Đây là nội dung do Codex/AI tạo từ 20 kịch bản theo miền và 5 bộ khung buổi họp dùng chung. Không phải 100 cuộc họp thực, cũng không phải 100 kịch bản độc lập hoàn toàn. Không thu thập từ AMI, không có file âm thanh hoặc bản dịch. Mọi nhãn và bản tóm tắt tham khảo đều là nháp, 0/100 hội thoại được người duyệt.

## Phân bố nhãn bản đầy đủ

- GIAO_VIEC: 500 câu — giao việc, nhận việc, cam kết, hỗ trợ và bàn giao.
- QUYET_DINH: 360 câu — chốt phạm vi, giữ/đổi/hủy phương án, mốc thời gian.
- THAO_LUAN: 840 câu — tiến độ, vấn đề, câu hỏi, đề xuất chưa chốt.
- KHAC: 300 câu — chào hỏi, cảm ơn, chuyện ngoài nội dung chính.

Các tình huống khó gồm đã làm/sẽ làm/chưa xong, đề xuất so với quyết định, đổi người phụ trách, đổi hạn, cam kết chưa có ngày cụ thể và công việc phụ thuộc điều kiện. Cần đọc ngữ cảnh khi duyệt, không gán nhãn bằng một từ khóa duy nhất.

## File để xem và duyệt

- hoi-thoai.md: đọc đủ 100 hội thoại, người nói và nhãn đề xuất.
- review-labels.csv: mở Excel, điền human_label, reviewed_by, review_notes; giữ nguyên label_suggested để đối chiếu.
- dialogues.jsonl: dữ liệu hội thoại, speaker, group_id, ngày giả định; không có timestamp âm thanh.
- annotations.jsonl: 2.000 nhãn đề xuất, bản trích tham khảo và sự kiện quyết định. Trường legacy gold_actions để rỗng, không tuyên bố đã có nhãn trích xuất người–việc–hạn chuẩn.
- manifest.json: nguồn tổng hợp, nhóm, số liệu và checksum.
- validation.json: kiểm tra cấu trúc/cách nạp dữ liệu, không phải đánh giá chất lượng ngôn ngữ hay độ đúng nhãn.

## Câu lặp và bản dành cho thử huấn luyện

Bản đầy đủ có 945 câu khác nhau sau chuẩn hóa, 1055 lần xuất hiện trùng hoàn toàn do các mẫu xã giao và khuôn buổi họp. Không coi cả 2.000 câu là 2.000 ví dụ độc lập.

training-deduplicated/ giữ 20 nhóm nhưng bỏ câu trùng hoàn toàn, sau đó đóng thành 22 khối 20–50 câu để dùng cho classifier và tương thích kiểm tra schema. Đây KHÔNG phải các cuộc họp mới: mỗi khối có thể ghép câu từ nhiều giai đoạn, source_sample_ids và mã câu gốc giữ để tra lại 100 hội thoại đầy đủ. Không dùng các khối này đánh giá tóm tắt/ngày họp. Khi có nhiều bản sao, chọn một bằng hash để không dồn toàn bộ câu chung vào nhóm đầu. Có 945 câu còn lại: {"KHAC": 81, "THAO_LUAN": 327, "QUYET_DINH": 132, "GIAO_VIEC": 405}. Bản trích tham khảo trong view này chỉ là ghép câu còn giữ, không phải tóm tắt do người viết.

Đã kiểm tra loader với cờ cho phép nháp: 750 câu train, 195 câu dev, không trùng văn bản chuẩn hóa giữa hai tập. Các mẫu diễn đạt gần giống vẫn còn và template gia đình xuất hiện ở nhiều nhóm, vì vậy điểm trên synthetic dev có thể lạc quan. Chưa huấn luyện hoặc thay model app.

## Nguyên tắc sử dụng

Giữ cả năm buổi thuộc cùng group_id trong cùng tập. Không trộn bản đầy đủ và bản dedup thành dữ liệu mới gấp đôi. Bản pilot 200 câu cũ giữ riêng. Không đưa bộ tổng hợp này vào test cuối để khẳng định chất lượng ngoài thực tế. Cần người duyệt nhãn và tập hội thoại tiếng Việt thực độc lập.

Nếu muốn chạy thử kỹ thuật sau khi kiểm tra dữ liệu, từ gốc dự án dùng Python phase4-venv:

```powershell
& $p scripts/train_phase4_classical.py --data-dir data/phase4/synthetic_100/training-deduplicated --allow-draft-pilot
```

Không đổi review_status sang human_reviewed trước khi người thực sự đọc xác nhận. Bộ hiện tại dùng nhãn ở mức câu theo quy ước của dự án; đây là dữ liệu tổng hợp hỗ trợ train, chưa phải benchmark đã nghiệm thu.
