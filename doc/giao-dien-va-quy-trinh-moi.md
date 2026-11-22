# Giao diện và quy trình cuộc họp

Cập nhật ngày 22/11/2026. Giao diện đã được triển khai trực tiếp trong frontend; không cần dùng Figma.

## Luồng chính

1. **Chọn âm thanh:** kéo thả/chọn file, nghe thử, chọn tách người nói tự động hoặc một người nói/bài giảng.
2. **Xử lý cuộc họp:** một nút Bắt đầu xử lý; theo dõi chuẩn hóa, chép lời, người nói, công việc, biên bản. Phần trăm là mốc bước, không phải ETA. Có dừng ở ranh giới bước và tiếp tục dùng phần đã lưu.
3. **Kiểm tra và xuất:** desktop transcript và kết quả đặt cạnh nhau. Các tab Biên bản, Công việc, Quyết định; sửa nội dung, lưu công việc, đối chiếu câu nguồn, tải Word. Khóa xuất khi chưa có biên bản, đang xử lý hoặc nguồn đã thay đổi.

Danh sách cuộc họp và tìm kiếm nằm bên trái. Khi hoàn tất, cấu hình và tiến độ được thu gọn để tập trung kiểm tra. Trên điện thoại, danh sách được thu gọn, có chuyển nhanh bản chép lời/kết quả và trình phát dùng chung. Chuyển tab không nạp lại âm thanh.

Phần 4 dùng cố định TF-IDF + Logistic Regression đã huấn luyện. Không có dropdown chọn TextRank/ViT5/classifier hoặc checkbox thử nghiệm trong luồng chính. Thông tin dữ liệu synthetic và nhãn nháp vẫn có trong chi tiết mô hình, không đổi thành mô hình đã được kiểm duyệt.

Thao tác chạy lại từ âm thanh và trích lại công việc nằm trong Thao tác nâng cao. Chạy lại từ âm thanh cần xác nhận vì sẽ thay transcript/công việc hiện tại. Lịch sử biên bản được giữ. Sau sửa/xóa/trích lại công việc, app kiểm tra lại độ cũ của biên bản.

## Trạng thái và bảo vệ thao tác

- Không còn báo đã hoàn tất khi chỉ mới tải file; không hiển thị đường dẫn lưu trữ, trạng thái MySQL hay các giai đoạn kỹ thuật trong luồng chính.
- Chặn chạy trùng và đổi file trong lúc đang tạo tác vụ. Phản hồi cũ không được thay file/cuộc họp vừa chọn.
- Mất kết nối: giữ trạng thái đang chạy, thử kết nối lại, không tự gửi thêm yêu cầu xử lý.
- Khi dừng/lỗi/hoàn tất, tải lại dữ liệu đã lưu và danh sách cuộc họp. Không tự xóa phần đã hoàn thành.
- Bản tóm tắt là bản nháp. Câu quyết định và thời hạn vẫn cần người kiểm tra.

## Kiểm tra đã thực hiện

Chrome desktop 1480 px và mobile 390 px: chọn file, một người nói, mô hình chính cố định, khóa nút, mất kết nối, dừng, lỗi ở bước NER, tiếp tục, hoàn tất, đổi tab, sửa công việc và báo cũ, tải Word, xác nhận chạy lại, tìm kiếm, chuyển tab báo cáo, kiểm tra không tràn ngang và không có lỗi JavaScript. Các nhánh lỗi dùng API fixture rõ ràng, không phải bằng chứng chất lượng mô hình.

Kiểm tra HTTP thật qua cổng QA 8003, dùng SQLite/storage riêng từ lượt smoke mô hình trước: tải transcript thật đã lưu, phát audio 55 giây, hiển thị 3 công việc, tải Word hợp lệ và giữ phát audio khi chuyển tab mobile. Không chạy suy luận mới trong bài UI này và không ghi vào MySQL dự án. Chi tiết và ảnh nằm trong `experiments/workspace-ui/`.

Chạy lại bài kiểm tra giao diện bằng Node với Playwright và Chrome đã cài: `node tests/ui/workspace-flow.cjs`. Đường dẫn Playwright hiện trỏ runtime Codex của máy này; đổi dòng require khi dùng môi trường khác. Bài kiểm tra dùng API fixture và không cần bật backend.

Mở bản mới: chạy `scripts/start_meeting_ai.ps1`, truy cập `/workspace.html`, nhấn Ctrl+F5. Đợt chỉnh giao diện không tự khởi động backend chính; máy chủ QA tạm thời đã được tắt sau khi kiểm tra.
