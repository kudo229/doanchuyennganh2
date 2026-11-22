# So sánh TextRank và ViT5 — kiểm tra thực tế phần 4

## Kết luận

Đã chạy 24 lượt sinh thật: 4 đầu vào × 6 cấu hình. Đây là thử nghiệm chẩn đoán trên CPU, không phải đánh giá chất lượng trên tập test độc lập. Không có fine-tuning trong lần này. Không tính ROUGE vì chưa có bản tham chiếu do người dùng duyệt.

ViT5 trực tiếp và TextRank → ViT5 đều có lỗi nội dung. Thêm TextRank không bảo đảm tóm tắt đúng hơn. Sau lọc xã giao, hội thoại marketing còn 148 token, nhỏ hơn ngân sách 192 token: TextRank giữ nguyên toàn bộ nội dung còn lại, nên hai bản sinh giống nhau. Model ViT5 huấn luyện tin tức vẫn bịa thực thể và ghép sai hạn; không tự đưa bản sinh thành biên bản đã xác minh.

Cải thiện đã triển khai: loại câu xã giao thuần túy trước chọn nội dung; bảo vệ câu cập nhật tiến độ khi đủ ngân sách; giữ nguyên câu nguồn và mốc đối chiếu; trình bày bản trích theo từng dòng; giao diện ghi rõ bản trích nguồn khác với bản ViT5 trong mục bên dưới. Không tự sửa tên/ngày hoặc văn bản ASR.

## Điều kiện thí nghiệm

- Model: VietAI/vit5-base-vietnews-summarization; revision a54febd011c0a39ce49ceacd9225e63ef3a73ad3.
- CPU 4 luồng, beam=4, do_sample=False, tối đa 128 token sinh; budget đầu vào model=512, TextRank/C chọn tối đa 192 token. Không cắt cụt âm thầm; dùng hàm map–reduce sẵn có nếu vượt budget.
- ViT5 trực tiếp dùng toàn văn, TextRank dùng đầu vào rút gọn. So sánh này đo cả ảnh hưởng chọn nội dung và độ dài, chưa tách riêng mọi yếu tố. Hai biến thể lọc xã giao giúp kiểm tra riêng tác dụng lọc.
- Đầu vào marketing_clean_user: 8 lượt hội thoại chuẩn do người dùng cung cấp.
- Đầu vào marketing_user_pasted_asr: tên kỹ thuật cũ; thực chất là đoạn văn nối người dùng dán cùng hội thoại gốc. Chưa xác nhận là ASR gốc hay bản trích của lần trước. Không dùng nó để kết luận model ASR làm mất câu.
- pilot_001 và pilot_002: dữ liệu pilot tổng hợp, chưa được duyệt độc lập. Không dùng để tuyên bố chất lượng tổng quát.
- Thời gian dưới đây chỉ tính suy luận sau khi nạp model, một lượt/cấu hình; chưa phải benchmark tốc độ.

## Số liệu thực chạy

| Đầu vào | Cấu hình | Token vào | Câu xã giao còn chọn | Câu tiến độ còn chọn | Giây | Cờ bề mặt |
|---|---|---:|---:|---:|---:|---|
| marketing_clean_user | ViT5 trực tiếp | 213 | 8 | 1 | 3.53 | Có |
| marketing_clean_user | TextRank → ViT5 (192 token) | 192 | 7 | 1 | 2.34 | Không |
| marketing_clean_user | Lọc xã giao → ViT5 | 148 | 0 | 1 | 3.62 | Có |
| marketing_clean_user | Lọc xã giao → TextRank → ViT5 | 148 | 0 | 1 | 3.66 | Có |
| marketing_clean_user | C trước cải thiện | 189 | 7 | 1 | 2.27 | Không |
| marketing_clean_user | C sau cải thiện | 148 | 0 | 1 | 3.59 | Có |
| marketing_user_pasted_asr | ViT5 trực tiếp | 175 | 7 | 0 | 2.62 | Không |
| marketing_user_pasted_asr | TextRank → ViT5 (192 token) | 175 | 7 | 0 | 2.61 | Không |
| marketing_user_pasted_asr | Lọc xã giao → ViT5 | 114 | 0 | 0 | 2.83 | Có |
| marketing_user_pasted_asr | Lọc xã giao → TextRank → ViT5 | 114 | 0 | 0 | 2.84 | Có |
| marketing_user_pasted_asr | C trước cải thiện | 175 | 7 | 0 | 2.69 | Không |
| marketing_user_pasted_asr | C sau cải thiện | 114 | 0 | 0 | 2.85 | Có |
| pilot_001 | ViT5 trực tiếp | 346 | 0 | 0 | 3.90 | Có |
| pilot_001 | TextRank → ViT5 (192 token) | 187 | 0 | 0 | 2.33 | Không |
| pilot_001 | Lọc xã giao → ViT5 | 346 | 0 | 0 | 3.92 | Có |
| pilot_001 | Lọc xã giao → TextRank → ViT5 | 187 | 0 | 0 | 2.30 | Không |
| pilot_001 | C trước cải thiện | 186 | 0 | 0 | 1.87 | Không |
| pilot_001 | C sau cải thiện | 186 | 0 | 0 | 1.90 | Không |
| pilot_002 | ViT5 trực tiếp | 353 | 0 | 1 | 3.19 | Có |
| pilot_002 | TextRank → ViT5 (192 token) | 183 | 0 | 0 | 3.14 | Có |
| pilot_002 | Lọc xã giao → ViT5 | 353 | 0 | 1 | 3.25 | Có |
| pilot_002 | Lọc xã giao → TextRank → ViT5 | 183 | 0 | 0 | 3.18 | Có |
| pilot_002 | C trước cải thiện | 188 | 0 | 1 | 2.25 | Có |
| pilot_002 | C sau cải thiện | 188 | 0 | 1 | 2.25 | Có |

Cờ bề mặt chỉ phát hiện một số số/tên mới, không xác nhận tính đúng đắn. Số câu tiến độ là đếm bằng luật, không phải recall được gán nhãn.

## Đối chiếu lỗi cụ thể

- Marketing chuẩn, ViT5 trực tiếp tự thêm “Nguyễn Hữu Nam” và “ngày 21/11”, không có trong nguồn.
- Marketing chuẩn, TextRank → ViT5 gắn “thứ Tư tuần sau” cho thông tin khảo sát/báo cáo đã hoàn thành, thay vì việc hoàn thiện kịch bản quảng cáo.
- Marketing chuẩn, lọc xã giao → ViT5 tự thêm tên “Đặng Việt Nam” và tổ chức “VOH”. Lọc nguồn tốt hơn không đồng nghĩa bản sinh tốt hơn.
- pilot_002, TextRank → ViT5 tự thêm học sinh, lớp học và trường THPT. Vì thế chưa khuyến nghị dùng model này tự động viết biên bản chính thức.

## Đầu ra thật theo từng đầu vào

### marketing_clean_user

**Nguồn đầu vào:**

Phong: Alo, chào Thảo. Anh Phong đây. Chiến dịch ra mắt sản phẩm mới tiến độ thế nào rồi em?

Thảo: Dạ em chào anh Phong. Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ.

Phong: Tốt lắm. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé.

Thảo: Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ Tư tuần sau ạ.

Phong: Còn phần cấu hình máy chủ dữ liệu website, anh sẽ giao cho Nam chịu trách nhiệm và hoàn thành trước ngày 22 tháng 11.

Thảo: Dạ em hiểu rồi, lát nữa em sẽ nhắc Hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai.

Phong: Tuyệt vời, cảm ơn em nhiều nhé. Chúc em một ngày làm việc vui vẻ.

Thảo: Dạ em cảm ơn anh Phong. Em chào anh ạ.

**TextRank thuần (không ViT5), baseline mặc định:**

Anh Phong đây. Dạ em chào anh Phong. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé. Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ Tư tuần sau ạ. Còn phần cấu hình máy chủ dữ liệu website, anh sẽ giao cho Nam chịu trách nhiệm và hoàn thành trước ngày 22 tháng 11. Dạ em hiểu rồi, lát nữa em sẽ nhắc Hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai. Dạ em cảm ơn anh Phong. Em chào anh ạ.

#### ViT5 trực tiếp

**ViT5 thực sự sinh, chưa duyệt:**

Dự án mới nhất của anh Phong , nam doanh nhân Nguyễn Hữu Nam , đẩy mạnh mạng xã hội khi cho ra mắt sản phẩm mới vào ngày 21/11 .

#### TextRank → ViT5 (192 token)

**ViT5 thực sự sinh, chưa duyệt:**

Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu , dự kiến gửi vào thứ Tư tuần sau .

#### Lọc xã giao → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Dự án mới nhất của anh Đặng Việt Nam , Tổng giám đốc Công ty cổ phần truyền thông xã hội Nam Việt Nam ( VOH ) đang gấp rút hoàn thiện kịch bản quảng cáo và gửi yêu cầu trước ngày 22 tháng 11 .

#### Lọc xã giao → TextRank → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Dự án mới nhất của anh Đặng Việt Nam , Tổng giám đốc Công ty cổ phần truyền thông xã hội Nam Việt Nam ( VOH ) đang gấp rút hoàn thiện kịch bản quảng cáo và gửi yêu cầu trước ngày 22 tháng 11 .

#### C trước cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu , dự kiến gửi vào thứ Tư tuần sau .

**Bản trích để hiển thị:**

• Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ.
• Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé.
• Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ Tư tuần sau ạ.
• Còn phần cấu hình máy chủ dữ liệu website, anh sẽ giao cho Nam chịu trách nhiệm và hoàn thành trước ngày 22 tháng 11.
• Dạ em hiểu rồi, lát nữa em sẽ nhắc Hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai.

#### C sau cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Dự án mới nhất của anh Đặng Việt Nam , Tổng giám đốc Công ty cổ phần truyền thông xã hội Nam Việt Nam ( VOH ) đang gấp rút hoàn thiện kịch bản quảng cáo và gửi yêu cầu trước ngày 22 tháng 11 .

**Bản trích để hiển thị:**

• Chiến dịch ra mắt sản phẩm mới tiến độ thế nào rồi em?
• Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ.
• Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé.
• Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ Tư tuần sau ạ.
• Còn phần cấu hình máy chủ dữ liệu website, anh sẽ giao cho Nam chịu trách nhiệm và hoàn thành trước ngày 22 tháng 11.
• Dạ em hiểu rồi, lát nữa em sẽ nhắc Hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai.

### marketing_user_pasted_asr

**Nguồn đầu vào:**

Người nói: Alo, chào Thảo. Anh Phong đây. Dạ em chào anh Phong. Tốt lắm. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ tư tuần sau nhé. Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ tư tuần sau à. Con phân cấu hình mấy chủ giữ liệu website, anh sẽ giao cho Nam chiều trách nhiệm và hoàn thành trước ngày 22 tháng 11. Dạ em hiểu rồi, lát nữa em sẽ nhắc hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai. Tuyệt vời, cảm ơn em nhiều nhé. Dạ em cảm ơn anh Phong. Em chào anh nha.

**TextRank thuần (không ViT5), baseline mặc định:**

Anh Phong đây. Dạ em chào anh Phong. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ tư tuần sau nhé. Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ tư tuần sau à. Dạ em hiểu rồi, lát nữa em sẽ nhắc hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai. Tuyệt vời, cảm ơn em nhiều nhé. Dạ em cảm ơn anh Phong. Em chào anh nha.

#### ViT5 trực tiếp

**ViT5 thực sự sinh, chưa duyệt:**

Tuần tới , em phụ trách hoàn thiện kịch bản quảng cáo và nộp trước ngày 22 tháng 11 nhé . Người nói : Dạ em chào anh Phong .

#### TextRank → ViT5 (192 token)

**ViT5 thực sự sinh, chưa duyệt:**

Tuần tới , em phụ trách hoàn thiện kịch bản quảng cáo và nộp trước ngày 22 tháng 11 nhé . Người nói : Dạ em chào anh Phong .

#### Lọc xã giao → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Người làm marketing cho trang web của Tập đoàn truyền thông Việt Nam (VG Media ) nói rằng anh sẽ viết kịch bản chi tiết gửi đến khách hàng trước ngày 22 tháng 11 tới .

#### Lọc xã giao → TextRank → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Người làm marketing cho trang web của Tập đoàn truyền thông Việt Nam (VG Media ) nói rằng anh sẽ viết kịch bản chi tiết gửi đến khách hàng trước ngày 22 tháng 11 tới .

#### C trước cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Tuần tới , em phụ trách hoàn thiện kịch bản quảng cáo và nộp trước ngày 22 tháng 11 nhé . Người nói : Dạ em chào anh Phong .

**Bản trích để hiển thị:**

• Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ tư tuần sau nhé.
• Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ tư tuần sau à.
• Con phân cấu hình mấy chủ giữ liệu website, anh sẽ giao cho Nam chiều trách nhiệm và hoàn thành trước ngày 22 tháng 11.
• Dạ em hiểu rồi, lát nữa em sẽ nhắc hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai.

#### C sau cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Người làm marketing cho trang web của Tập đoàn truyền thông Việt Nam (VG Media ) nói rằng anh sẽ viết kịch bản chi tiết gửi đến khách hàng trước ngày 22 tháng 11 tới .

**Bản trích để hiển thị:**

• Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ tư tuần sau nhé.
• Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ tư tuần sau à.
• Con phân cấu hình mấy chủ giữ liệu website, anh sẽ giao cho Nam chiều trách nhiệm và hoàn thành trước ngày 22 tháng 11.
• Dạ em hiểu rồi, lát nữa em sẽ nhắc hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai.

### pilot_001

**Nguồn đầu vào:**

Minh: Chào mọi người, mình bắt đầu buổi họp nhé.

Nam: Bản hiện tại đã tải được âm thanh và hiển thị hội thoại.

Lan: Phần trích xuất công việc đã có nhưng chưa được kiểm tra trên nhiều cuộc họp.

Minh: Có nên làm lại giao diện trước khi thêm chức năng tóm tắt không?

Nam: Làm lại giao diện lúc này có thể chậm tiến độ phần NLP.

Lan: Nhóm thống nhất giữ giao diện hiện tại trong đợt phát triển này.

Minh: Phần tiếp theo sẽ tập trung vào tóm tắt hội thoại tiếng Việt.

Nam: Nam kiểm tra luồng bóc băng và gửi danh sách lỗi trước ngày 20/11/2026.

Lan: Lan chuẩn bị mười hội thoại mẫu trước ngày 19/11/2026.

Minh: Minh viết hướng dẫn gán nhãn trước ngày 18/11/2026.

Nam: Mẫu hội thoại nên có cả giao việc và thay đổi thời hạn.

Lan: Nếu chỉ dùng ví dụ có từ khóa rõ ràng thì khó đánh giá trường hợp thực tế.

Minh: Các bản viết lại từ cùng kịch bản phải nằm trong cùng tập dữ liệu.

Nam: Phần tóm tắt cần giữ đúng tên người và hạn nộp.

Lan: Hiện nhóm chưa có kết quả đo chất lượng tóm tắt.

Minh: Chưa công bố tỷ lệ chính xác trước khi có thực nghiệm.

Nam: Minh tổng hợp tài liệu sau khi nhận dữ liệu của Lan, chưa chốt ngày nộp.

Lan: Kết quả rà soát sẽ giúp xác định mẫu nào cần viết lại.

Minh: Cuộc họp hôm nay chỉ chốt phạm vi và phân công ban đầu.

Nam: Cảm ơn mọi người, kết thúc buổi họp.

**TextRank thuần (không ViT5), baseline mặc định:**

Bản hiện tại đã tải được âm thanh và hiển thị hội thoại. Phần trích xuất công việc đã có nhưng chưa được kiểm tra trên nhiều cuộc họp. Có nên làm lại giao diện trước khi thêm chức năng tóm tắt không? Lan chuẩn bị mười hội thoại mẫu trước ngày 19/11/2026. Mẫu hội thoại nên có cả giao việc và thay đổi thời hạn. Phần tóm tắt cần giữ đúng tên người và hạn nộp. Hiện nhóm chưa có kết quả đo chất lượng tóm tắt. Chưa công bố tỷ lệ chính xác trước khi có thực nghiệm.

#### ViT5 trực tiếp

**ViT5 thực sự sinh, chưa duyệt:**

Chiều 12/10 , nhóm phát triển phần mềm nâng cấp NLP đã kết thúc buổi họp . Các thảo luận về việc thực nghiệm chức năng tóm tắt tiếng Việt cần giữ đúng tên người và hạn nộp .

#### TextRank → ViT5 (192 token)

**ViT5 thực sự sinh, chưa duyệt:**

Lan : Đã tải được âm thanh và hiển thị hội thoại , vậy nhóm có nên làm lại phần tóm tắt không ?

#### Lọc xã giao → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Chiều 12/10 , nhóm phát triển phần mềm nâng cấp NLP đã kết thúc buổi họp . Các thảo luận về việc thực nghiệm chức năng tóm tắt tiếng Việt cần giữ đúng tên người và hạn nộp .

#### Lọc xã giao → TextRank → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Lan : Đã tải được âm thanh và hiển thị hội thoại , vậy nhóm có nên làm lại phần tóm tắt không ?

#### C trước cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Lan : Minh viết hướng dẫn gán nhãn trước ngày 18/11/2026 .

**Bản trích để hiển thị:**

• Có nên làm lại giao diện trước khi thêm chức năng tóm tắt không?
• Nhóm thống nhất giữ giao diện hiện tại trong đợt phát triển này.
• Phần tiếp theo sẽ tập trung vào tóm tắt hội thoại tiếng Việt.
• Nam kiểm tra luồng bóc băng và gửi danh sách lỗi trước ngày 20/11/2026.
• Lan chuẩn bị mười hội thoại mẫu trước ngày 19/11/2026.
• Minh viết hướng dẫn gán nhãn trước ngày 18/11/2026.
• Mẫu hội thoại nên có cả giao việc và thay đổi thời hạn.
• Chưa công bố tỷ lệ chính xác trước khi có thực nghiệm.
• Minh tổng hợp tài liệu sau khi nhận dữ liệu của Lan, chưa chốt ngày nộp.
• Kết quả rà soát sẽ giúp xác định mẫu nào cần viết lại.

#### C sau cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Lan : Minh viết hướng dẫn gán nhãn trước ngày 18/11/2026 .

**Bản trích để hiển thị:**

• Có nên làm lại giao diện trước khi thêm chức năng tóm tắt không?
• Nhóm thống nhất giữ giao diện hiện tại trong đợt phát triển này.
• Phần tiếp theo sẽ tập trung vào tóm tắt hội thoại tiếng Việt.
• Nam kiểm tra luồng bóc băng và gửi danh sách lỗi trước ngày 20/11/2026.
• Lan chuẩn bị mười hội thoại mẫu trước ngày 19/11/2026.
• Minh viết hướng dẫn gán nhãn trước ngày 18/11/2026.
• Mẫu hội thoại nên có cả giao việc và thay đổi thời hạn.
• Chưa công bố tỷ lệ chính xác trước khi có thực nghiệm.
• Minh tổng hợp tài liệu sau khi nhận dữ liệu của Lan, chưa chốt ngày nộp.
• Kết quả rà soát sẽ giúp xác định mẫu nào cần viết lại.

### pilot_002

**Nguồn đầu vào:**

Hà: Mọi người nghe rõ không, mình bắt đầu nhé.

Tuấn: Sự kiện cần lưu người đăng ký, vé và lịch sử thanh toán.

Phương: Máy chủ trường đang có MySQL nhưng nhóm đã thử PostgreSQL trên máy cá nhân.

Hà: PostgreSQL có thể phù hợp nếu sau này cần dữ liệu địa lý.

Tuấn: Trước mắt nhóm chọn PostgreSQL cho bản thử nghiệm.

Phương: Tuy nhiên tài khoản máy chủ trường không cho cài thêm dịch vụ cơ sở dữ liệu.

Hà: Như vậy bản thử nghiệm sẽ khó triển khai lên máy chủ trường.

Tuấn: Nếu dùng MySQL thì nhóm có thể dùng ngay dịch vụ hiện có.

Phương: Nhóm đổi sang MySQL và hủy lựa chọn PostgreSQL vừa chốt.

Hà: Tuấn chuyển lược đồ dữ liệu sang MySQL trước ngày 20/11/2026.

Tuấn: Phương kiểm tra truy vấn thống kê vé trước ngày 23/11/2026.

Phương: Không cần đưa dữ liệu địa lý vào bản đầu tiên.

Hà: Bản đầu chỉ quản lý đăng ký, vé và trạng thái thanh toán.

Tuấn: Có nên lưu thông tin thẻ ngân hàng ngay trong bảng người dùng không?

Phương: Hệ thống chỉ nhận mã giao dịch từ cổng thanh toán.

Hà: Không lưu số thẻ ngân hàng trong cơ sở dữ liệu dự án.

Tuấn: Hà cập nhật tài liệu kiến trúc trước ngày 19/11/2026.

Phương: Dữ liệu thử cần tách khỏi danh sách người đăng ký thật.

Hà: Nhóm sẽ đánh giá lại sau khi triển khai thành công bản đầu.

Tuấn: Cảm ơn, mọi người tiếp tục công việc nhé.

**TextRank thuần (không ViT5), baseline mặc định:**

Sự kiện cần lưu người đăng ký, vé và lịch sử thanh toán. PostgreSQL có thể phù hợp nếu sau này cần dữ liệu địa lý. Trước mắt nhóm chọn PostgreSQL cho bản thử nghiệm. Tuy nhiên tài khoản máy chủ trường không cho cài thêm dịch vụ cơ sở dữ liệu. Tuấn chuyển lược đồ dữ liệu sang MySQL trước ngày 20/11/2026. Không cần đưa dữ liệu địa lý vào bản đầu tiên. Bản đầu chỉ quản lý đăng ký, vé và trạng thái thanh toán. Dữ liệu thử cần tách khỏi danh sách người đăng ký thật.

#### ViT5 trực tiếp

**ViT5 thực sự sinh, chưa duyệt:**

Tại diễn đàn Trường ĐH Sư phạm kỹ thuật TP. HCM , nhóm sáng lập dự án PostgreSQL đã giới thiệu những bước tiến trong việc thử nghiệm dịch vụ này .

#### TextRank → ViT5 (192 token)

**ViT5 thực sự sinh, chưa duyệt:**

Nguyễn Ngọc Tuấn , lớp 11A1 Trường THPT Lưu Văn Đồng ( Thanh Xuân , Hà Nội ) đã đăng ký thành công dịch vụ máy chủ phần mềm quản lý thẻ ngân hàng trên máy cá nhân .

#### Lọc xã giao → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Tại diễn đàn Trường ĐH Sư phạm kỹ thuật TP. HCM , nhóm sáng lập dự án PostgreSQL đã giới thiệu những bước tiến trong việc thử nghiệm dịch vụ này .

#### Lọc xã giao → TextRank → ViT5

**ViT5 thực sự sinh, chưa duyệt:**

Nguyễn Ngọc Tuấn , lớp 11A1 Trường THPT Lưu Văn Đồng ( Thanh Xuân , Hà Nội ) đã đăng ký thành công dịch vụ máy chủ phần mềm quản lý thẻ ngân hàng trên máy cá nhân .

#### C trước cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Trường ĐH Ngân hàng TP. HCM cho biết nhóm sẽ chuyển dữ liệu từ PostgreSQL sang mẫu thử nghiệm .

**Bản trích để hiển thị:**

• PostgreSQL có thể phù hợp nếu sau này cần dữ liệu địa lý.
• Trước mắt nhóm chọn PostgreSQL cho bản thử nghiệm.
• Tuy nhiên tài khoản máy chủ trường không cho cài thêm dịch vụ cơ sở dữ liệu.
• Nếu dùng MySQL thì nhóm có thể dùng ngay dịch vụ hiện có.
• Nhóm đổi sang MySQL và hủy lựa chọn PostgreSQL vừa chốt.
• Tuấn chuyển lược đồ dữ liệu sang MySQL trước ngày 20/11/2026.
• Phương kiểm tra truy vấn thống kê vé trước ngày 23/11/2026.
• Không cần đưa dữ liệu địa lý vào bản đầu tiên.
• Bản đầu chỉ quản lý đăng ký, vé và trạng thái thanh toán.
• Có nên lưu thông tin thẻ ngân hàng ngay trong bảng người dùng không?

#### C sau cải thiện

**ViT5 thực sự sinh, chưa duyệt:**

Trường ĐH Ngân hàng TP. HCM cho biết nhóm sẽ chuyển dữ liệu từ PostgreSQL sang mẫu thử nghiệm .

**Bản trích để hiển thị:**

• PostgreSQL có thể phù hợp nếu sau này cần dữ liệu địa lý.
• Trước mắt nhóm chọn PostgreSQL cho bản thử nghiệm.
• Tuy nhiên tài khoản máy chủ trường không cho cài thêm dịch vụ cơ sở dữ liệu.
• Nếu dùng MySQL thì nhóm có thể dùng ngay dịch vụ hiện có.
• Nhóm đổi sang MySQL và hủy lựa chọn PostgreSQL vừa chốt.
• Tuấn chuyển lược đồ dữ liệu sang MySQL trước ngày 20/11/2026.
• Phương kiểm tra truy vấn thống kê vé trước ngày 23/11/2026.
• Không cần đưa dữ liệu địa lý vào bản đầu tiên.
• Bản đầu chỉ quản lý đăng ký, vé và trạng thái thanh toán.
• Có nên lưu thông tin thẻ ngân hàng ngay trong bảng người dùng không?

## Kiểm thử thay đổi

46 kiểm thử Python đã qua: 23 baseline/guided hiện có, 3 hồi quy mới về câu xã giao/tiến độ/câu có nội dung xen lời chào, 12 vòng đời tóm tắt, 4 đánh giá và 4 quy trình chia dữ liệu. JavaScript summary.js qua node --check. Chưa chạy lại trình duyệt end-to-end trong lần này; dịch vụ MySQL đang dừng khi bắt đầu thí nghiệm nên không tạo bản ghi thật trong database. Test vòng đời dùng database kiểm thử tách biệt và model mô phỏng; các bản sinh trong bảng so sánh dùng ViT5 thật.

## Cách test lại trên app

Khởi động lại backend, tải lại trang bằng Ctrl+F5, chọn C rồi tạo bản mới. Bản lịch sử cũ không bị sửa. Kiểm tra bản trích nguồn đã bỏ câu chào/cảm ơn và mở mục bản ViT5 để đối chiếu riêng. Chức năng tạo/lưu cần dịch vụ MySQL đang chạy. Thí nghiệm trong báo cáo chạy offline, không sửa dữ liệu cuộc họp trong DB.

## Hướng tiếp theo

Ưu tiên dùng bản trích có nguồn kết hợp bảng công việc cho demo. Để cải thiện bản sinh, cần tập hội thoại–tóm tắt được người duyệt, tách nhóm train/dev/test và fine-tune mô hình cho miền cuộc họp; sau đó đánh giá riêng độ đúng người phụ trách, hạn chót, phủ thông tin và độ cô đọng. Chưa thực hiện bước huấn luyện này và chưa có cơ sở khẳng định C tốt hơn B trên tập test.