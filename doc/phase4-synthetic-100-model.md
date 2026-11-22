# Huấn luyện lại và thay model phần 4

Đã thay artifact classifier của app từ SVM pilot cũ sang TF-IDF + Logistic Regression unigram. App dùng cố định classifier đã huấn luyện, không chạy ViT5 trong luồng chính. Cờ cho phép mô hình nhãn nháp do cấu hình gửi, không còn checkbox trên giao diện. Nhánh trained không chạy TextRank. Thông tin bản chạy có kind/candidate, số câu train/dev và SHA256 artifact.

## Dữ liệu

100 hội thoại tổng hợp, 20 chuỗi × 5 giai đoạn, 2.000 câu. Sau bỏ câu trùng hoàn toàn còn 945 câu trong các khối chỉ dành cho classifier, giữ group_id theo chuỗi. Train 750 câu / 16 nhóm, dev 195 câu / 4 nhóm, seed=42. Vectorizer chỉ fit train, không trùng câu chuẩn hóa giữa train/dev. Các khuôn diễn đạt vẫn dùng chung giữa nhóm: điểm có thể lạc quan, không phải chất lượng trên cuộc họp thực. Toàn bộ nhãn còn nháp.

## So sánh cấu hình trên cùng dev nháp

| Cấu hình | Macro-F1 | Accuracy |
|---|---:|---:|
| dummy | 0.1467 | 0.4154 |
| rules | 0.4357 | 0.4974 |
| nb_ngram1 | 0.9234 | 0.9333 |
| lr_ngram1 | 0.9650 | 0.9744 |
| svm_ngram1 | 0.9617 | 0.9692 |
| nb_ngram2 | 0.9300 | 0.9436 |
| lr_ngram2 | 0.9583 | 0.9692 |
| svm_ngram2 | 0.9650 | 0.9744 |

LR unigram và SVM bigram cùng Macro-F1 ở lần chạy này; chọn LR unigram vì ít đặc trưng hơn. Không diễn giải là LR luôn tốt hơn SVM.

## Model cũ và mới trên đúng cùng 195 câu dev

| Bộ dự đoán | Macro-F1 | Accuracy |
|---|---:|---:|
| old_svm | 0.6799 | 0.6974 |
| new_lr | 0.9650 | 0.9744 |
| rules | 0.4357 | 0.4974 |

Đây là so sánh trên nhãn tổng hợp chưa duyệt; chưa có tập test tiếng Việt thực độc lập và không công bố ROUGE/chất lượng tóm tắt từ điểm phân loại này.

## Triển khai và kiểm tra

Artifact: models/phase4-classical/classifier.json. Model cũ và code trước khi thay được lưu trong workspace work/synthetic-100-model-backup. Giữ nguyên phần 1–3 và các bản tóm tắt lịch sử.
53 kiểm thử Python qua, gồm service lưu biên bản với classifier thật và kiểm tra không nạp TextRank/ViT5 ở nhánh trained; Chrome headless kiểm tra lựa chọn/gửi yêu cầu (API mô phỏng), JavaScript qua kiểm tra cú pháp. Demo offline tạo 12 bản trích xuất trên 4 đầu vào. Không tự tạo dữ liệu mới trong MySQL thật và không dừng tiến trình backend của người dùng.

## Xem trên app

Chạy `scripts/start_meeting_ai.ps1`, mở workspace và Ctrl+F5. Bấm Bắt đầu xử lý hoặc Tạo lại biên bản. Không cần chọn phương pháp hay bật checkbox mô hình. Thông tin mô hình nằm trong mục thu gọn ở phần biên bản. Nhãn nháp vẫn được ghi đúng trạng thái; lịch sử cũ giữ phương pháp từng lần.

Artifact hiện hành nằm ở `models/phase4-classical/classifier.json`. Báo cáo so sánh và dự đoán dev được giữ trong `experiments/phase4/synthetic-100-training/`; artifact ứng viên có thể tạo lại bằng script train, không cần giữ nhiều bản trong dự án.
