# Dọn dẹp dự án

Ngày thực hiện: 22/11/2026. Chỉ dọn file dư và sắp xếp lại hướng dẫn; không cải tiến thuật toán tóm tắt trong lượt này.

## Đã bỏ khỏi dự án

- Cache Python và cache kiểm thử có thể tạo lại.
- Tài liệu kế hoạch/tuần/baseline đã cũ và brief Figma không còn dùng.
- Các thư mục kết quả chạy thử trung gian; giữ lại bộ so sánh TextRank/ViT5, báo cáo huấn luyện cuối, dự đoán dev và nghiệm thu để phục vụ báo cáo môn học.
- Các artifact ứng viên và bản sao classifier trong experiment; giữ nguyên model triển khai ở `models/phase4-classical/classifier.json`.
- Hai WAV chuẩn hóa trong `samples/`, sinh lại được từ MP3 khi chạy FFmpeg.
- Bản sao `.env` cũ, giữ nguyên `.env` hiện tại và thêm `.env.example` không chứa thông tin thật.

Tổng cộng 194 file, khoảng 7.34 MiB. Tài liệu hướng dẫn chính còn bốn file hiện hành và bản ghi dọn dẹp này. README gốc được viết lại để chỉ rõ cách chạy, thành phần và tài liệu cần đọc.

## Giữ nguyên

Đã đối chiếu SHA256 của 55 file thuộc model, dataset, audio tải lên và cấu hình đang dùng: không thay đổi. Không xóa meeting/user trong MySQL, không sửa mật khẩu, không xóa audio để ép giảm dung lượng. Phần lớn dung lượng là audio người dùng và model cần thiết nên dự án không thể giảm mạnh dung lượng nếu vẫn giữ các dữ liệu đó.

Các file requirements, script train, baseline và công cụ duyệt dữ liệu có vai trò khác nhau nên vẫn giữ. Bộ kiểm thử nhãn nháp được sửa để kiểm tra trực tiếp model hiện hành thay vì phụ thuộc artifact lịch sử đã bỏ. Không bỏ tính năng hoặc model đối chứng khỏi mã nguồn.

## Khôi phục

File bỏ đi và bản trước khi sửa được lưu ngoài dự án:

`C:\Users\ADMIN\Documents\Codex\2026-11-16\https-github-com-groupnlp1-doanchuyennghanh2-https\work\project-cleanup\20261122T213519\removed-and-before.zip`

Archive đã được kiểm tra CRC. Nội dung `removed/` giữ đường dẫn cũ; `before/` chứa các file trước khi chỉnh sửa. Đây là bản sao cục bộ, không cần đưa lên Git; có chứa bản cấu hình cũ nên không chia sẻ công khai.

## Kiểm tra sau dọn

- 65/65 bài kiểm tra Python đạt; dùng DB tách biệt.
- Kiểm tra Chrome desktop/mobile đạt: chọn file, model chính, xử lý, mất kết nối, lỗi, dừng/tiếp tục, sửa công việc, cảnh báo biên bản cũ và tải Word. API fixture được ghi rõ trong báo cáo kiểm tra, không dùng để suy ra chất lượng mô hình.
- Model, dataset, audio và `.env` đã được đối chiếu nguyên vẹn. Không bật/tắt backend của người dùng trong lượt dọn này.

Để tạo lại trang duyệt pilot khi cần: chạy `node scripts/build_phase4_review.mjs` trước `node scripts/serve_phase4_review.mjs`.
