# Huấn luyện lại và thay model phần 4

Đã thay artifact classifier của app từ SVM pilot cũ sang TF-IDF + Logistic Regression unigram. App mặc định chọn classifier đã huấn luyện, bật rõ cờ thử nhãn nháp, không bật ViT5. Nhánh trained không chạy TextRank. Thông tin bản chạy có kind/candidate, số câu train/dev và SHA256 artifact.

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

Dừng backend cũ bằng Ctrl+C, chạy lại work/start_meeting_ai.ps1, Ctrl+F5 trên trang app. Chọn C, kiểm tra dropdown TF-IDF + Logistic Regression — synthetic 100 (thử nghiệm), giữ ViT5 tắt, tạo bản mới. Dòng thông tin classifier của bản mới sẽ cho biết Logistic Regression / lr_ngram1 / train 750 câu. Lịch sử cũ vẫn ghi phương pháp cũ.

Cờ thử nhãn nháp được bật mặc định theo yêu cầu triển khai bộ tổng hợp này; cảnh báo nhãn chưa duyệt vẫn được giữ. Nếu tắt cờ, backend từ chối dùng model nhãn nháp. Model được nạp lại khi tạo bản mới; script khởi động đặt PHASE4_CLASSIFIER_JSON trỏ tới artifact đã thay.