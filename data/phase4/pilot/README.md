# Dữ liệu thí điểm phần 4

10 hội thoại mô phỏng do AI soạn, mỗi mẫu 20 đơn vị; không có audio thực, không có timestamp giả. Nhãn và tóm tắt đều là **draft_pending_human_review**, không phải gold đã được người xác nhận.

Đọc hướng dẫn tại `doc/huong-dan-du-lieu-giai-doan-4.md`. Bắt đầu với `review.md` để duyệt; nguồn sửa chính thức là hai tệp JSONL. Kiểm tra từ gốc dự án:

```sh
node scripts/validate_phase4_data.mjs
node scripts/validate_phase4_data.mjs --render
```

Lệnh thứ hai cập nhật review.md sau khi kiểm tra đạt. Muốn kiểm tra thư mục khác: `--data-dir <đường-dẫn>`. Công cụ không gọi mạng, DB hoặc mô hình; không cài dependencies.

Pilot chỉ dùng phát triển định dạng/hướng dẫn và thử pipeline; không đưa vào test cuối. Đầu vào `actions: null` vì chưa chạy extractor phần 3. Không truyền annotations.jsonl cho model khi suy luận.
