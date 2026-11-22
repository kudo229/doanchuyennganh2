# Phiếu duyệt 10 hội thoại thí điểm

Dữ liệu mô phỏng do AI soạn. Nhãn và tóm tắt là bản nháp cần người thật kiểm tra. Không phải tập test cuối hoặc kết quả thực nghiệm.

Nguồn chỉnh sửa: dialogues.jsonl và annotations.jsonl. Chạy validator với --render để cập nhật trang này.

## pilot_001: Phân công đồ án Meeting AI

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_001_u001 | Minh | Chào mọi người, mình bắt đầu buổi họp nhé. | KHAC |
| pilot_001_u002 | Nam | Bản hiện tại đã tải được âm thanh và hiển thị hội thoại. | THAO_LUAN |
| pilot_001_u003 | Lan | Phần trích xuất công việc đã có nhưng chưa được kiểm tra trên nhiều cuộc họp. | THAO_LUAN |
| pilot_001_u004 | Minh | Có nên làm lại giao diện trước khi thêm chức năng tóm tắt không? | THAO_LUAN |
| pilot_001_u005 | Nam | Làm lại giao diện lúc này có thể chậm tiến độ phần NLP. | THAO_LUAN |
| pilot_001_u006 | Lan | Nhóm thống nhất giữ giao diện hiện tại trong đợt phát triển này. | QUYET_DINH |
| pilot_001_u007 | Minh | Phần tiếp theo sẽ tập trung vào tóm tắt hội thoại tiếng Việt. | QUYET_DINH |
| pilot_001_u008 | Nam | Nam kiểm tra luồng bóc băng và gửi danh sách lỗi trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_001_u009 | Lan | Lan chuẩn bị mười hội thoại mẫu trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_001_u010 | Minh | Minh viết hướng dẫn gán nhãn trước ngày 18/11/2026. | GIAO_VIEC |
| pilot_001_u011 | Nam | Mẫu hội thoại nên có cả giao việc và thay đổi thời hạn. | THAO_LUAN |
| pilot_001_u012 | Lan | Nếu chỉ dùng ví dụ có từ khóa rõ ràng thì khó đánh giá trường hợp thực tế. | THAO_LUAN |
| pilot_001_u013 | Minh | Các bản viết lại từ cùng kịch bản phải nằm trong cùng tập dữ liệu. | QUYET_DINH |
| pilot_001_u014 | Nam | Phần tóm tắt cần giữ đúng tên người và hạn nộp. | THAO_LUAN |
| pilot_001_u015 | Lan | Hiện nhóm chưa có kết quả đo chất lượng tóm tắt. | THAO_LUAN |
| pilot_001_u016 | Minh | Chưa công bố tỷ lệ chính xác trước khi có thực nghiệm. | QUYET_DINH |
| pilot_001_u017 | Nam | Minh tổng hợp tài liệu sau khi nhận dữ liệu của Lan, chưa chốt ngày nộp. | GIAO_VIEC |
| pilot_001_u018 | Lan | Kết quả rà soát sẽ giúp xác định mẫu nào cần viết lại. | THAO_LUAN |
| pilot_001_u019 | Minh | Cuộc họp hôm nay chỉ chốt phạm vi và phân công ban đầu. | THAO_LUAN |
| pilot_001_u020 | Nam | Cảm ơn mọi người, kết thúc buổi họp. | KHAC |

**Tóm tắt dự thảo:** Nhóm giữ giao diện hiện tại và ưu tiên chức năng tóm tắt hội thoại. Nam kiểm tra bóc băng trước 20/11; Lan chuẩn bị mười hội thoại trước 19/11; Minh viết hướng dẫn nhãn trước 18/11 và tổng hợp tài liệu sau khi nhận dữ liệu. Các biến thể cùng kịch bản phải ở cùng tập; chất lượng chỉ được công bố sau thực nghiệm.

**Sự kiện quyết định:**

- pilot_001_d1: Giữ giao diện hiện tại. [active]; nguồn: pilot_001_u006.
- pilot_001_d2: Ưu tiên phần tóm tắt hội thoại tiếng Việt. [active]; nguồn: pilot_001_u007.
- pilot_001_d3: Các biến thể cùng kịch bản ở cùng tập dữ liệu. [active]; nguồn: pilot_001_u013.
- pilot_001_d4: Chỉ công bố chất lượng sau thực nghiệm. [active]; nguồn: pilot_001_u016.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_001_a1 | Nam | Kiểm tra luồng bóc băng và gửi danh sách lỗi | 20/11/2026 | 2026-11-20 | active | pilot_001_u008 |
| pilot_001_a2 | Lan | Chuẩn bị mười hội thoại mẫu | 19/11/2026 | 2026-11-19 | active | pilot_001_u009 |
| pilot_001_a3 | Minh | Viết hướng dẫn gán nhãn | 18/11/2026 | 2026-11-18 | active | pilot_001_u010 |
| pilot_001_a4 | Minh | Tổng hợp tài liệu sau khi nhận dữ liệu của Lan | — | — | active | pilot_001_u017 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_002: Chọn cơ sở dữ liệu cho đăng ký sự kiện

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_002_u001 | Hà | Mọi người nghe rõ không, mình bắt đầu nhé. | KHAC |
| pilot_002_u002 | Tuấn | Sự kiện cần lưu người đăng ký, vé và lịch sử thanh toán. | THAO_LUAN |
| pilot_002_u003 | Phương | Máy chủ trường đang có MySQL nhưng nhóm đã thử PostgreSQL trên máy cá nhân. | THAO_LUAN |
| pilot_002_u004 | Hà | PostgreSQL có thể phù hợp nếu sau này cần dữ liệu địa lý. | THAO_LUAN |
| pilot_002_u005 | Tuấn | Trước mắt nhóm chọn PostgreSQL cho bản thử nghiệm. | QUYET_DINH |
| pilot_002_u006 | Phương | Tuy nhiên tài khoản máy chủ trường không cho cài thêm dịch vụ cơ sở dữ liệu. | THAO_LUAN |
| pilot_002_u007 | Hà | Như vậy bản thử nghiệm sẽ khó triển khai lên máy chủ trường. | THAO_LUAN |
| pilot_002_u008 | Tuấn | Nếu dùng MySQL thì nhóm có thể dùng ngay dịch vụ hiện có. | THAO_LUAN |
| pilot_002_u009 | Phương | Nhóm đổi sang MySQL và hủy lựa chọn PostgreSQL vừa chốt. | QUYET_DINH |
| pilot_002_u010 | Hà | Tuấn chuyển lược đồ dữ liệu sang MySQL trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_002_u011 | Tuấn | Phương kiểm tra truy vấn thống kê vé trước ngày 23/11/2026. | GIAO_VIEC |
| pilot_002_u012 | Phương | Không cần đưa dữ liệu địa lý vào bản đầu tiên. | THAO_LUAN |
| pilot_002_u013 | Hà | Bản đầu chỉ quản lý đăng ký, vé và trạng thái thanh toán. | QUYET_DINH |
| pilot_002_u014 | Tuấn | Có nên lưu thông tin thẻ ngân hàng ngay trong bảng người dùng không? | THAO_LUAN |
| pilot_002_u015 | Phương | Hệ thống chỉ nhận mã giao dịch từ cổng thanh toán. | THAO_LUAN |
| pilot_002_u016 | Hà | Không lưu số thẻ ngân hàng trong cơ sở dữ liệu dự án. | QUYET_DINH |
| pilot_002_u017 | Tuấn | Hà cập nhật tài liệu kiến trúc trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_002_u018 | Phương | Dữ liệu thử cần tách khỏi danh sách người đăng ký thật. | THAO_LUAN |
| pilot_002_u019 | Hà | Nhóm sẽ đánh giá lại sau khi triển khai thành công bản đầu. | THAO_LUAN |
| pilot_002_u020 | Tuấn | Cảm ơn, mọi người tiếp tục công việc nhé. | KHAC |

**Tóm tắt dự thảo:** Do máy chủ trường không cho cài thêm dịch vụ, nhóm hủy lựa chọn PostgreSQL và chuyển sang MySQL. Bản đầu quản lý đăng ký, vé, trạng thái thanh toán và không lưu số thẻ. Tuấn chuyển lược đồ trước 20/11, Hà cập nhật tài liệu trước 19/11, Phương kiểm tra thống kê vé trước 23/11.

**Sự kiện quyết định:**

- pilot_002_d1: Chọn PostgreSQL cho bản thử nghiệm. [superseded]; nguồn: pilot_002_u005.
- pilot_002_d2: Đổi sang MySQL, hủy lựa chọn PostgreSQL. [active]; nguồn: pilot_002_u009; thay pilot_002_d1.
- pilot_002_d3: Bản đầu giới hạn ở đăng ký, vé và thanh toán. [active]; nguồn: pilot_002_u013.
- pilot_002_d4: Không lưu số thẻ ngân hàng. [active]; nguồn: pilot_002_u016.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_002_a1 | Tuấn | Chuyển lược đồ dữ liệu sang MySQL | 20/11/2026 | 2026-11-20 | active | pilot_002_u010 |
| pilot_002_a2 | Phương | Kiểm tra truy vấn thống kê vé | 23/11/2026 | 2026-11-23 | active | pilot_002_u011 |
| pilot_002_a3 | Hà | Cập nhật tài liệu kiến trúc | 19/11/2026 | 2026-11-19 | active | pilot_002_u017 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_003: Điều chỉnh lịch giao thiết kế

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_003_u001 | An | Chào cả nhóm thiết kế. | KHAC |
| pilot_003_u002 | Bình | Khách hàng cần bộ ảnh giới thiệu cho chiến dịch cuối tháng. | THAO_LUAN |
| pilot_003_u003 | Chi | Bản nháp hiện có ba phương án màu. | THAO_LUAN |
| pilot_003_u004 | An | Nhóm chọn phương án màu xanh cho bản gửi khách. | QUYET_DINH |
| pilot_003_u005 | Bình | Bình hoàn thành bộ ảnh trước thứ Sáu tuần này. | GIAO_VIEC |
| pilot_003_u006 | Chi | Khách vừa bổ sung hai kích thước cho màn hình điện thoại. | THAO_LUAN |
| pilot_003_u007 | An | Hai kích thước mới cần căn lại chữ và ảnh. | THAO_LUAN |
| pilot_003_u008 | Bình | Nếu giữ hạn cũ thì không đủ thời gian kiểm tra tất cả kích thước. | THAO_LUAN |
| pilot_003_u009 | Chi | Nhóm chấp nhận dời hạn giao bộ ảnh sang thứ Hai tuần sau. | QUYET_DINH |
| pilot_003_u010 | An | Bình giao đủ bộ ảnh vào thứ Hai tuần sau, thay cho hạn thứ Sáu. | GIAO_VIEC |
| pilot_003_u011 | Bình | Chi gửi thông số kích thước mới cho Bình trong ngày hôm nay. | GIAO_VIEC |
| pilot_003_u012 | Chi | Không đổi màu chủ đạo khi thêm kích thước mới. | THAO_LUAN |
| pilot_003_u013 | An | Khách chưa yêu cầu làm video cho chiến dịch này. | THAO_LUAN |
| pilot_003_u014 | Bình | Video nằm ngoài phạm vi đợt giao hiện tại. | QUYET_DINH |
| pilot_003_u015 | Chi | An báo lịch giao mới cho khách vào ngày mai. | GIAO_VIEC |
| pilot_003_u016 | An | Mốc ngày mai được tính theo buổi họp ngày 17/11/2026. | THAO_LUAN |
| pilot_003_u017 | Bình | Đầu ra cần có cả bản xem trước và tệp thiết kế. | THAO_LUAN |
| pilot_003_u018 | Chi | Bộ bàn giao gồm bản xem trước và tệp thiết kế gốc. | QUYET_DINH |
| pilot_003_u019 | An | Không có yêu cầu tăng số phương án màu. | THAO_LUAN |
| pilot_003_u020 | Bình | Buổi họp kết thúc tại đây. | KHAC |

**Tóm tắt dự thảo:** Nhóm chọn màu xanh và bổ sung hai kích thước điện thoại. Hạn giao bộ ảnh của Bình chuyển từ thứ Sáu 20/11 sang thứ Hai 23/11. Chi gửi thông số trong 17/11; An báo khách vào 18/11. Bộ bàn giao gồm bản xem trước và tệp thiết kế gốc, không bao gồm video.

**Sự kiện quyết định:**

- pilot_003_d1: Chọn phương án màu xanh. [active]; nguồn: pilot_003_u004.
- pilot_003_d2: Dời hạn giao bộ ảnh sang 23/11/2026. [active]; nguồn: pilot_003_u009.
- pilot_003_d3: Không làm video trong đợt này. [active]; nguồn: pilot_003_u014.
- pilot_003_d4: Bàn giao bản xem trước và tệp thiết kế gốc. [active]; nguồn: pilot_003_u018.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_003_a1 | Bình | Hoàn thành bộ ảnh | thứ Sáu tuần này | 2026-11-20 | superseded | pilot_003_u005, pilot_003_u009, pilot_003_u010 |
| pilot_003_a2 | Bình | Giao đủ bộ ảnh | thứ Hai tuần sau | 2026-11-23 | active | pilot_003_u009, pilot_003_u010 |
| pilot_003_a3 | Chi | Gửi thông số kích thước mới cho Bình | hôm nay | 2026-11-17 | active | pilot_003_u011 |
| pilot_003_a4 | An | Báo lịch giao mới cho khách | ngày mai | 2026-11-18 | active | pilot_003_u015 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_004: Khảo sát địa điểm hội thảo

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_004_u001 | Mai | Chào mọi người, chúng ta trao đổi về địa điểm hội thảo. | KHAC |
| pilot_004_u002 | Hùng | Hội thảo dự kiến có khoảng tám mươi người. | THAO_LUAN |
| pilot_004_u003 | Ngọc | Phòng A có máy chiếu nhưng chưa xác nhận lịch trống. | THAO_LUAN |
| pilot_004_u004 | Mai | Phòng B rộng hơn nhưng chi phí có thể vượt ngân sách. | THAO_LUAN |
| pilot_004_u005 | Hùng | Hay mình đặt phòng B ngay để giữ chỗ? | THAO_LUAN |
| pilot_004_u006 | Ngọc | Chưa có báo giá chính thức nên chưa đủ căn cứ chọn phòng B. | THAO_LUAN |
| pilot_004_u007 | Mai | Nhóm cũng chưa biết phòng A có trống vào ngày tổ chức hay không. | THAO_LUAN |
| pilot_004_u008 | Hùng | Hôm nay chỉ khảo sát, chưa đặt cọc địa điểm nào. | QUYET_DINH |
| pilot_004_u009 | Ngọc | Hùng hỏi lịch trống và báo giá phòng A trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_004_u010 | Mai | Ngọc lấy báo giá phòng B trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_004_u011 | Hùng | Chi phí cần bao gồm thiết bị và thời gian chuẩn bị. | THAO_LUAN |
| pilot_004_u012 | Ngọc | Máy chiếu là yêu cầu bắt buộc cho phần trình bày. | THAO_LUAN |
| pilot_004_u013 | Mai | Chỉ xem xét địa điểm đáp ứng ít nhất tám mươi chỗ và có máy chiếu. | QUYET_DINH |
| pilot_004_u014 | Hùng | Chưa cần thuê thêm sân khấu riêng. | THAO_LUAN |
| pilot_004_u015 | Ngọc | Nếu cả hai địa điểm vượt ngân sách thì phải tìm phương án khác. | THAO_LUAN |
| pilot_004_u016 | Mai | Mai tổng hợp hai báo giá sau khi Hùng và Ngọc gửi về. | GIAO_VIEC |
| pilot_004_u017 | Hùng | Mai chưa có hạn nộp cụ thể cho bản tổng hợp. | THAO_LUAN |
| pilot_004_u018 | Ngọc | Tên phòng được nhắc trong cuộc họp chưa phải quyết định chọn địa điểm. | THAO_LUAN |
| pilot_004_u019 | Mai | Buổi họp sau sẽ so sánh chi phí và lịch trống. | THAO_LUAN |
| pilot_004_u020 | Hùng | Cảm ơn mọi người đã tham gia. | KHAC |

**Tóm tắt dự thảo:** Nhóm chưa chọn địa điểm và chưa đặt cọc; địa điểm phải có ít nhất tám mươi chỗ và máy chiếu. Hùng hỏi phòng A, Ngọc lấy báo giá phòng B trước 19/11. Mai tổng hợp khi nhận đủ hai báo giá, chưa có hạn cụ thể. Lịch trống và chi phí sẽ được so sánh ở buổi sau.

**Sự kiện quyết định:**

- pilot_004_d1: Chỉ khảo sát, chưa đặt cọc địa điểm. [active]; nguồn: pilot_004_u008.
- pilot_004_d2: Địa điểm phải có ít nhất tám mươi chỗ và máy chiếu. [active]; nguồn: pilot_004_u013.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_004_a1 | Hùng | Hỏi lịch trống và báo giá phòng A | 19/11/2026 | 2026-11-19 | active | pilot_004_u009 |
| pilot_004_a2 | Ngọc | Lấy báo giá phòng B | 19/11/2026 | 2026-11-19 | active | pilot_004_u010 |
| pilot_004_a3 | Mai | Tổng hợp hai báo giá sau khi nhận đủ | — | — | active | pilot_004_u016 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_005: Kiểm thử phiên bản bán hàng

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_005_u001 | Dũng | Mình bắt đầu kiểm tra tiến độ bản bán hàng nhé. | KHAC |
| pilot_005_u002 | Linh | Chức năng đăng nhập đã được kiểm tra trên máy tính. | THAO_LUAN |
| pilot_005_u003 | Quân | Linh đã hoàn thành kiểm thử đăng nhập hôm qua. | THAO_LUAN |
| pilot_005_u004 | Dũng | Kết quả đó chưa bao gồm trình duyệt trên điện thoại. | THAO_LUAN |
| pilot_005_u005 | Linh | Có hai lỗi hiển thị khi mở giỏ hàng trên màn hình nhỏ. | THAO_LUAN |
| pilot_005_u006 | Quân | Đợt này ưu tiên sửa giỏ hàng trên điện thoại. | QUYET_DINH |
| pilot_005_u007 | Dũng | Quân sửa hai lỗi giỏ hàng trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_005_u008 | Linh | Linh kiểm thử lại giỏ hàng trên điện thoại trước ngày 23/11/2026. | GIAO_VIEC |
| pilot_005_u009 | Quân | Không cần tạo lại nhiệm vụ kiểm thử đăng nhập đã hoàn thành. | THAO_LUAN |
| pilot_005_u010 | Dũng | Cổng thanh toán thử nghiệm đang phản hồi chậm. | THAO_LUAN |
| pilot_005_u011 | Linh | Chưa xác định được độ trễ do mạng hay do dịch vụ. | THAO_LUAN |
| pilot_005_u012 | Quân | Dũng ghi log thời gian phản hồi của cổng thanh toán vào ngày mai. | GIAO_VIEC |
| pilot_005_u013 | Dũng | Log cần bỏ thông tin cá nhân của người mua. | THAO_LUAN |
| pilot_005_u014 | Linh | Bản trình diễn sử dụng tài khoản và giao dịch thử nghiệm. | QUYET_DINH |
| pilot_005_u015 | Quân | Chưa có kết quả kiểm thử tải đồng thời. | THAO_LUAN |
| pilot_005_u016 | Dũng | Chưa mở bán thật trước khi hoàn thành kiểm tra thanh toán. | QUYET_DINH |
| pilot_005_u017 | Linh | Quân báo lại kết quả sửa lỗi trong nhóm sau khi hoàn thành. | GIAO_VIEC |
| pilot_005_u018 | Quân | Thông báo sửa xong không thay thế kết quả kiểm thử lại. | THAO_LUAN |
| pilot_005_u019 | Dũng | Bản họp này phân biệt công việc đã xong với công việc mới. | THAO_LUAN |
| pilot_005_u020 | Linh | Cảm ơn cả nhóm. | KHAC |

**Tóm tắt dự thảo:** Kiểm thử đăng nhập trên máy tính đã hoàn thành; nhóm ưu tiên hai lỗi giỏ hàng trên điện thoại. Quân sửa trước 20/11 và báo kết quả, Linh kiểm thử lại trước 23/11. Dũng ghi log cổng thanh toán vào 18/11. Demo dùng dữ liệu thử; chưa mở bán thật trước khi kiểm tra thanh toán xong.

**Sự kiện quyết định:**

- pilot_005_d1: Ưu tiên sửa giỏ hàng trên điện thoại. [active]; nguồn: pilot_005_u006.
- pilot_005_d2: Dùng tài khoản và giao dịch thử nghiệm khi trình diễn. [active]; nguồn: pilot_005_u014.
- pilot_005_d3: Chưa mở bán thật trước khi kiểm tra thanh toán xong. [active]; nguồn: pilot_005_u016.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_005_a1 | Quân | Sửa hai lỗi giỏ hàng | 20/11/2026 | 2026-11-20 | active | pilot_005_u007 |
| pilot_005_a2 | Linh | Kiểm thử lại giỏ hàng trên điện thoại | 23/11/2026 | 2026-11-23 | active | pilot_005_u008 |
| pilot_005_a3 | Dũng | Ghi log thời gian phản hồi cổng thanh toán | ngày mai | 2026-11-18 | active | pilot_005_u012 |
| pilot_005_a4 | Quân | Báo kết quả sửa lỗi trong nhóm sau khi hoàn thành | — | — | active | pilot_005_u017 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_006: Thống nhất cách bảo vệ dữ liệu khảo sát

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_006_u001 | Trang | Chào nhóm khảo sát. | KHAC |
| pilot_006_u002 | Đức | Phiếu khảo sát hiện có tên, số điện thoại và câu trả lời. | THAO_LUAN |
| pilot_006_u003 | Vy | Phần phân tích chỉ cần nhóm tuổi và câu trả lời. | THAO_LUAN |
| pilot_006_u004 | Trang | Lưu số điện thoại sẽ tiện liên hệ nhưng không cần cho thống kê. | THAO_LUAN |
| pilot_006_u005 | Đức | Bộ dữ liệu phân tích không chứa tên và số điện thoại. | QUYET_DINH |
| pilot_006_u006 | Vy | Đức tạo bản dữ liệu đã loại thông tin nhận diện trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_006_u007 | Trang | Vy kiểm tra lại bản dữ liệu đã ẩn danh trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_006_u008 | Đức | Chưa thể khẳng định dữ liệu không còn rủi ro chỉ bằng việc xóa tên. | THAO_LUAN |
| pilot_006_u009 | Vy | Các câu trả lời tự do đôi khi vẫn chứa tên trường hoặc địa chỉ. | THAO_LUAN |
| pilot_006_u010 | Trang | Trang rà soát thông tin nhận diện trong câu trả lời tự do trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_006_u011 | Đức | Có nên chia sẻ ngay bản gốc vào nhóm lớp không? | THAO_LUAN |
| pilot_006_u012 | Vy | Người tham gia chỉ đồng ý dùng câu trả lời cho bài tập của nhóm. | THAO_LUAN |
| pilot_006_u013 | Trang | Không chia sẻ bản dữ liệu gốc ra ngoài nhóm. | QUYET_DINH |
| pilot_006_u014 | Đức | Bản đã xử lý cũng cần kiểm tra phạm vi đồng ý trước khi công khai. | THAO_LUAN |
| pilot_006_u015 | Vy | Báo cáo chỉ trình bày thống kê tổng hợp. | QUYET_DINH |
| pilot_006_u016 | Trang | Nhóm hiện có ba mươi phiếu hợp lệ. | THAO_LUAN |
| pilot_006_u017 | Đức | Số phiếu đó còn ít để suy rộng ra toàn bộ sinh viên. | THAO_LUAN |
| pilot_006_u018 | Vy | Báo cáo phải nêu giới hạn về quy mô mẫu. | QUYET_DINH |
| pilot_006_u019 | Trang | Các kết luận cần bám sát số liệu thực tế thu được. | THAO_LUAN |
| pilot_006_u020 | Đức | Cảm ơn mọi người. | KHAC |

**Tóm tắt dự thảo:** Nhóm loại tên và số điện thoại khỏi dữ liệu phân tích, không chia sẻ bản gốc ngoài nhóm. Đức tạo bản xử lý trước 19/11; Vy kiểm tra lại và Trang rà soát câu trả lời tự do trước 20/11. Báo cáo dùng thống kê tổng hợp và nêu giới hạn của ba mươi phiếu khảo sát.

**Sự kiện quyết định:**

- pilot_006_d1: Loại tên và số điện thoại khỏi dữ liệu phân tích. [active]; nguồn: pilot_006_u005.
- pilot_006_d2: Không chia sẻ bản gốc ngoài nhóm. [active]; nguồn: pilot_006_u013.
- pilot_006_d3: Chỉ trình bày thống kê tổng hợp trong báo cáo. [active]; nguồn: pilot_006_u015.
- pilot_006_d4: Nêu giới hạn quy mô mẫu. [active]; nguồn: pilot_006_u018.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_006_a1 | Đức | Tạo bản dữ liệu loại thông tin nhận diện | 19/11/2026 | 2026-11-19 | active | pilot_006_u006 |
| pilot_006_a2 | Vy | Kiểm tra lại bản dữ liệu đã ẩn danh | 20/11/2026 | 2026-11-20 | active | pilot_006_u007 |
| pilot_006_a3 | Trang | Rà soát thông tin nhận diện trong câu trả lời tự do | 20/11/2026 | 2026-11-20 | active | pilot_006_u010 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_007: Chuẩn bị buổi demo sản phẩm

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_007_u001 | Khoa | Mọi người chuẩn bị trao đổi phần demo nhé. | KHAC |
| pilot_007_u002 | Yến | Thời lượng trình bày của nhóm là mười phút. | THAO_LUAN |
| pilot_007_u003 | Long | Nếu chạy tất cả chức năng trực tiếp thì có thể vượt thời gian. | THAO_LUAN |
| pilot_007_u004 | Khoa | Hay mình dùng video cho toàn bộ phần giới thiệu? | THAO_LUAN |
| pilot_007_u005 | Yến | Video sẽ ổn định hơn nhưng giảng viên có thể muốn thao tác trực tiếp. | THAO_LUAN |
| pilot_007_u006 | Long | Nhóm demo trực tiếp hai chức năng chính và dùng video làm dự phòng. | QUYET_DINH |
| pilot_007_u007 | Khoa | Yến soạn kịch bản demo trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_007_u008 | Yến | Long quay video dự phòng trước ngày 23/11/2026. | GIAO_VIEC |
| pilot_007_u009 | Long | Khoa kiểm tra kết nối máy chiếu vào ngày 24/11/2026. | GIAO_VIEC |
| pilot_007_u010 | Khoa | Mạng ở phòng trình bày chưa được xác nhận. | THAO_LUAN |
| pilot_007_u011 | Yến | Dữ liệu mẫu và mô hình phải sẵn sàng trên máy trước buổi demo. | QUYET_DINH |
| pilot_007_u012 | Long | Nhóm chưa chọn người thuyết trình phần kết quả thực nghiệm. | THAO_LUAN |
| pilot_007_u013 | Khoa | Cần chuẩn bị thêm một trang giải thích giới hạn mô hình trước ngày 23/11/2026; chưa phân công người làm. | GIAO_VIEC |
| pilot_007_u014 | Yến | Yến có thể giới thiệu luồng người dùng nhưng chưa nhận phần thực nghiệm. | THAO_LUAN |
| pilot_007_u015 | Long | Không nên tự gán việc chưa nhận cho Yến trong biên bản. | THAO_LUAN |
| pilot_007_u016 | Khoa | Phần trình bày không công bố số đo chưa được kiểm tra. | QUYET_DINH |
| pilot_007_u017 | Yến | Video dự phòng cần thể hiện đúng phiên bản sẽ demo. | THAO_LUAN |
| pilot_007_u018 | Long | Long ghi mã phiên bản vào mô tả video khi quay xong. | GIAO_VIEC |
| pilot_007_u019 | Khoa | Nếu demo trực tiếp lỗi thì dùng video đã chuẩn bị. | THAO_LUAN |
| pilot_007_u020 | Yến | Cảm ơn mọi người, hẹn buổi chạy thử. | KHAC |

**Tóm tắt dự thảo:** Nhóm demo trực tiếp hai chức năng chính trong mười phút, có video dự phòng và chuẩn bị dữ liệu, mô hình sẵn trên máy. Yến soạn kịch bản trước 20/11; Long quay video trước 23/11 và ghi mã phiên bản; Khoa kiểm tra máy chiếu ngày 24/11. Trang giới hạn mô hình cần trước 23/11 nhưng chưa có người phụ trách. Không công bố số đo chưa kiểm tra.

**Sự kiện quyết định:**

- pilot_007_d1: Demo trực tiếp hai chức năng chính, video làm dự phòng. [active]; nguồn: pilot_007_u006.
- pilot_007_d2: Chuẩn bị dữ liệu mẫu và mô hình sẵn trên máy. [active]; nguồn: pilot_007_u011.
- pilot_007_d3: Không công bố số đo chưa kiểm tra. [active]; nguồn: pilot_007_u016.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_007_a1 | Yến | Soạn kịch bản demo | 20/11/2026 | 2026-11-20 | active | pilot_007_u007 |
| pilot_007_a2 | Long | Quay video dự phòng | 23/11/2026 | 2026-11-23 | active | pilot_007_u008 |
| pilot_007_a3 | Khoa | Kiểm tra kết nối máy chiếu | 24/11/2026 | 2026-11-24 | active | pilot_007_u009 |
| pilot_007_a4 | — | Chuẩn bị trang giải thích giới hạn mô hình | 23/11/2026 | 2026-11-23 | active | pilot_007_u013 |
| pilot_007_a5 | Long | Ghi mã phiên bản vào mô tả video khi quay xong | — | — | active | pilot_007_u018 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_008: Đổi phương án gửi thông báo

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_008_u001 | Hải | Chào mọi người, hôm nay bàn về thông báo lịch học. | KHAC |
| pilot_008_u002 | Thảo | Người dùng cần nhận thông báo khi lịch học thay đổi. | THAO_LUAN |
| pilot_008_u003 | Sơn | Hệ thống hiện có địa chỉ email đã xác minh. | THAO_LUAN |
| pilot_008_u004 | Hải | Nhóm chọn gửi SMS cho bản thử nghiệm. | QUYET_DINH |
| pilot_008_u005 | Thảo | Sơn tích hợp dịch vụ SMS trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_008_u006 | Sơn | Báo giá mới cho thấy chi phí SMS vượt ngân sách thử nghiệm. | THAO_LUAN |
| pilot_008_u007 | Hải | Email có thể dùng hạ tầng hiện có mà không cần mua gói SMS. | THAO_LUAN |
| pilot_008_u008 | Thảo | Tỷ lệ gửi thành công vẫn cần được kiểm tra. | THAO_LUAN |
| pilot_008_u009 | Sơn | Nhóm hủy phương án SMS và chuyển sang gửi email. | QUYET_DINH |
| pilot_008_u010 | Hải | Nhiệm vụ tích hợp SMS được hủy, không triển khai song song. | QUYET_DINH |
| pilot_008_u011 | Thảo | Sơn tích hợp gửi email trước ngày 23/11/2026. | GIAO_VIEC |
| pilot_008_u012 | Sơn | Thảo chuẩn bị nội dung email trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_008_u013 | Hải | Hải kiểm thử gửi email sau khi Sơn tích hợp xong. | GIAO_VIEC |
| pilot_008_u014 | Thảo | Hải chưa cam kết ngày hoàn thành kiểm thử. | THAO_LUAN |
| pilot_008_u015 | Sơn | Địa chỉ email bị sai có thể làm thông báo thất bại. | THAO_LUAN |
| pilot_008_u016 | Hải | Bản thử nghiệm chỉ gửi tới danh sách tài khoản thử đã xác minh. | QUYET_DINH |
| pilot_008_u017 | Thảo | Chưa có yêu cầu gửi thông báo qua ứng dụng di động. | THAO_LUAN |
| pilot_008_u018 | Sơn | Phương án SMS có thể được xem lại ở giai đoạn khác nhưng chưa được duyệt. | THAO_LUAN |
| pilot_008_u019 | Hải | Biên bản cần thể hiện rõ nhiệm vụ SMS đã hủy. | THAO_LUAN |
| pilot_008_u020 | Thảo | Cảm ơn cả nhóm đã thống nhất. | KHAC |

**Tóm tắt dự thảo:** Vì chi phí vượt ngân sách, nhóm hủy phương án và nhiệm vụ tích hợp SMS, chuyển sang email. Sơn tích hợp email trước 23/11, Thảo chuẩn bị nội dung trước 19/11, Hải kiểm thử sau tích hợp nhưng chưa chốt hạn. Bản thử chỉ gửi đến tài khoản thử đã xác minh; SMS chưa được duyệt lại.

**Sự kiện quyết định:**

- pilot_008_d1: Chọn SMS cho bản thử nghiệm. [superseded]; nguồn: pilot_008_u004.
- pilot_008_d2: Hủy SMS, chuyển sang email. [active]; nguồn: pilot_008_u009; thay pilot_008_d1.
- pilot_008_d3: Hủy nhiệm vụ tích hợp SMS. [active]; nguồn: pilot_008_u010.
- pilot_008_d4: Chỉ gửi tới tài khoản thử đã xác minh. [active]; nguồn: pilot_008_u016.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_008_a1 | Sơn | Tích hợp dịch vụ SMS | 20/11/2026 | 2026-11-20 | cancelled | pilot_008_u005, pilot_008_u010 |
| pilot_008_a2 | Sơn | Tích hợp gửi email | 23/11/2026 | 2026-11-23 | active | pilot_008_u011 |
| pilot_008_a3 | Thảo | Chuẩn bị nội dung email | 19/11/2026 | 2026-11-19 | active | pilot_008_u012 |
| pilot_008_a4 | Hải | Kiểm thử gửi email sau khi tích hợp xong | — | — | active | pilot_008_u013 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_009: Tiếp nhận lỗi báo cáo kho

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_009_u001 | Nga | Chào bộ phận hỗ trợ và phát triển. | KHAC |
| pilot_009_u002 | Bảo | Khách báo số tồn kho trên báo cáo khác màn hình chi tiết. | THAO_LUAN |
| pilot_009_u003 | Tâm | Lỗi được ghi nhận ở hai mã hàng sau khi nhập hàng bổ sung. | THAO_LUAN |
| pilot_009_u004 | Nga | Chưa đủ thông tin để kết luận dữ liệu gốc bị mất. | THAO_LUAN |
| pilot_009_u005 | Bảo | Có thể báo cáo đang đọc bộ nhớ đệm cũ. | THAO_LUAN |
| pilot_009_u006 | Tâm | Bảo tái hiện lỗi trên dữ liệu thử sớm nhất có thể. | GIAO_VIEC |
| pilot_009_u007 | Nga | Cụm sớm nhất có thể chưa phải một ngày hoàn thành cụ thể. | THAO_LUAN |
| pilot_009_u008 | Bảo | Nga gửi hai mã hàng và thời điểm xảy ra lỗi trước ngày 18/11/2026. | GIAO_VIEC |
| pilot_009_u009 | Tâm | Khách yêu cầu được biết nhóm đã nhận vấn đề hay chưa. | THAO_LUAN |
| pilot_009_u010 | Nga | Tâm gửi thông báo đã tiếp nhận cho khách trong ngày hôm nay. | GIAO_VIEC |
| pilot_009_u011 | Bảo | Chưa sửa trực tiếp dữ liệu kho trước khi xác định nguyên nhân. | QUYET_DINH |
| pilot_009_u012 | Tâm | Nếu chỉnh số lượng ngay thì khó truy lại nguyên nhân chênh lệch. | THAO_LUAN |
| pilot_009_u013 | Nga | Tạo bản sao dữ liệu để điều tra lỗi. | QUYET_DINH |
| pilot_009_u014 | Bảo | Bảo tạo bản sao dữ liệu phục vụ tái hiện lỗi, chưa chốt hạn. | GIAO_VIEC |
| pilot_009_u015 | Tâm | Chưa có bằng chứng hệ thống đã tính sai tất cả mã hàng. | THAO_LUAN |
| pilot_009_u016 | Nga | Thông báo cho khách chỉ nêu phạm vi hai mã hàng đang kiểm tra. | QUYET_DINH |
| pilot_009_u017 | Bảo | Lịch gửi bản sửa sẽ được xác nhận sau khi tái hiện được lỗi. | THAO_LUAN |
| pilot_009_u018 | Tâm | Cuộc họp này chưa cam kết ngày phát hành bản sửa. | THAO_LUAN |
| pilot_009_u019 | Nga | Không được diễn giải hạn gửi thông tin thành hạn sửa lỗi. | THAO_LUAN |
| pilot_009_u020 | Bảo | Cảm ơn mọi người, kết thúc cuộc họp. | KHAC |

**Tóm tắt dự thảo:** Nhóm điều tra chênh lệch tồn kho ở hai mã hàng, chưa kết luận mất dữ liệu hoặc cam kết ngày sửa xong. Nga gửi thông tin trước 18/11; Tâm báo đã tiếp nhận trong 17/11. Bảo tạo bản sao và tái hiện sớm nhất có thể, chưa có hạn cụ thể. Không sửa dữ liệu gốc trước khi rõ nguyên nhân; thông báo khách đúng phạm vi đang kiểm tra.

**Sự kiện quyết định:**

- pilot_009_d1: Không sửa dữ liệu kho trước khi rõ nguyên nhân. [active]; nguồn: pilot_009_u011.
- pilot_009_d2: Dùng bản sao dữ liệu để điều tra. [active]; nguồn: pilot_009_u013.
- pilot_009_d3: Chỉ thông báo phạm vi hai mã hàng đang kiểm tra. [active]; nguồn: pilot_009_u016.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_009_a1 | Bảo | Tái hiện lỗi trên dữ liệu thử | sớm nhất có thể | — | active | pilot_009_u006 |
| pilot_009_a2 | Nga | Gửi hai mã hàng và thời điểm lỗi | 18/11/2026 | 2026-11-18 | active | pilot_009_u008 |
| pilot_009_a3 | Tâm | Thông báo đã tiếp nhận cho khách | hôm nay | 2026-11-17 | active | pilot_009_u010 |
| pilot_009_a4 | Bảo | Tạo bản sao dữ liệu để tái hiện lỗi | — | — | active | pilot_009_u014 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.

## pilot_010: Đánh giá kết quả thử nghiệm mô hình

Ngày tham chiếu: 2026-11-17. Trạng thái: draft_pending_human_review. Người duyệt: chưa có.

| Unit | Người nói | Nội dung | Nhãn nháp |
|---|---|---|---|
| pilot_010_u001 | Oanh | Chào nhóm, mình xem lại kết quả thử nghiệm hôm nay. | KHAC |
| pilot_010_u002 | Kiên | Ba bản tóm tắt thử có độ dài khác nhau khá nhiều. | THAO_LUAN |
| pilot_010_u003 | Phúc | Bản dài giữ được nhiều nội dung hơn nhưng không thể so công bằng bằng cảm giác. | THAO_LUAN |
| pilot_010_u004 | Oanh | Có ý kiến cho rằng phương pháp mới chắc chắn tốt hơn vì dùng nhiều bước. | THAO_LUAN |
| pilot_010_u005 | Kiên | Hiện chưa có số liệu để khẳng định điều đó. | THAO_LUAN |
| pilot_010_u006 | Phúc | Nhóm so sánh các phương pháp với cùng ngân sách độ dài mục tiêu. | QUYET_DINH |
| pilot_010_u007 | Oanh | Dùng cùng bản tóm tắt tham chiếu cho các phương pháp. | QUYET_DINH |
| pilot_010_u008 | Kiên | Kiên viết script tính ROUGE trước ngày 20/11/2026. | GIAO_VIEC |
| pilot_010_u009 | Phúc | Phúc chuẩn bị bảng chấm độ đúng thông tin trước ngày 19/11/2026. | GIAO_VIEC |
| pilot_010_u010 | Oanh | Một bản sinh đã giữ đúng việc nhưng đổi sai người phụ trách. | THAO_LUAN |
| pilot_010_u011 | Kiên | Điểm trùng từ cao có thể chưa phản ánh lỗi đổi người. | THAO_LUAN |
| pilot_010_u012 | Phúc | Đánh giá riêng lỗi tên người và thời hạn ngoài chỉ số ROUGE. | QUYET_DINH |
| pilot_010_u013 | Oanh | Các hội thoại đã dùng sửa thuật toán không còn phù hợp làm test cuối. | THAO_LUAN |
| pilot_010_u014 | Kiên | Tập test cuối phải dùng nhóm hội thoại chưa tham gia phát triển. | QUYET_DINH |
| pilot_010_u015 | Phúc | Oanh lập danh sách nhóm kịch bản trước ngày 23/11/2026. | GIAO_VIEC |
| pilot_010_u016 | Oanh | Transcript tự động có thể thiếu dấu câu và sai tên riêng. | THAO_LUAN |
| pilot_010_u017 | Kiên | Báo cáo tách kết quả trên transcript chuẩn và transcript tự động. | QUYET_DINH |
| pilot_010_u018 | Phúc | Kiên ghi phiên bản thư viện và cấu hình cùng kết quả đo. | GIAO_VIEC |
| pilot_010_u019 | Oanh | Nếu phương pháp mới kém hơn thì vẫn phải báo cáo và phân tích nguyên nhân. | THAO_LUAN |
| pilot_010_u020 | Kiên | Cảm ơn mọi người, hẹn buổi xem số liệu. | KHAC |

**Tóm tắt dự thảo:** Nhóm so sánh các phương pháp với cùng ngân sách độ dài và bản tham chiếu, đo riêng lỗi tên người và thời hạn. Kiên viết script ROUGE trước 20/11 và lưu cấu hình; Phúc chuẩn bị bảng chấm trước 19/11; Oanh lập nhóm kịch bản trước 23/11. Test cuối dùng hội thoại chưa dùng phát triển, kết quả transcript chuẩn và tự động được báo cáo riêng.

**Sự kiện quyết định:**

- pilot_010_d1: So sánh cùng ngân sách độ dài mục tiêu. [active]; nguồn: pilot_010_u006.
- pilot_010_d2: Dùng cùng bản tham chiếu. [active]; nguồn: pilot_010_u007.
- pilot_010_d3: Đánh giá riêng sai tên và deadline. [active]; nguồn: pilot_010_u012.
- pilot_010_d4: Test cuối dùng nhóm hội thoại chưa dùng phát triển. [active]; nguồn: pilot_010_u014.
- pilot_010_d5: Tách đánh giá transcript chuẩn và tự động. [active]; nguồn: pilot_010_u017.

**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**

| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |
|---|---|---|---|---|---|---|
| pilot_010_a1 | Kiên | Viết script tính ROUGE | 20/11/2026 | 2026-11-20 | active | pilot_010_u008 |
| pilot_010_a2 | Phúc | Chuẩn bị bảng chấm độ đúng thông tin | 19/11/2026 | 2026-11-19 | active | pilot_010_u009 |
| pilot_010_a3 | Oanh | Lập danh sách nhóm kịch bản | 23/11/2026 | 2026-11-23 | active | pilot_010_u015 |
| pilot_010_a4 | Kiên | Ghi phiên bản thư viện và cấu hình cùng kết quả đo | — | — | active | pilot_010_u018 |

- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.
- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.
- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.
- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.
