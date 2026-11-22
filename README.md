# Meeting AI

Ứng dụng xử lý âm thanh cuộc họp tiếng Việt: chép lời, phân biệt người nói, trích công việc và tạo biên bản có câu nguồn.

## Chạy trên máy hiện tại

```powershell
cd D:\doanchuyennghanh2-main\doanchuyennghanh2-main
powershell -ExecutionPolicy Bypass -File .\scripts\start_meeting_ai.ps1
```

Mở http://127.0.0.1:8000/workspace.html và Ctrl+F5 sau khi cập nhật giao diện. Nếu cổng bận bởi app khác, thêm `-Port 8002`. Launcher hiện dùng môi trường Python/FFmpeg đã thiết lập trên máy này; máy khác có thể truyền `-Python đường_dẫn_python.exe` và cài FFmpeg trên PATH.

Luồng chính: **Chọn âm thanh → Xử lý → Kiểm tra và xuất Word**. Giao diện chỉ dùng mô hình tóm tắt chính; các nút chọn TextRank/ViT5/classifier đã bỏ khỏi luồng sử dụng.

## Thành phần

| Thư mục | Nội dung cần giữ |
|---|---|
| `backend/` | API, database, xử lý âm thanh và NLP. `backend/storage/` chứa audio người dùng. |
| `frontend/` | Giao diện cuộc họp, đăng nhập, quản trị và báo cáo. |
| `models/` | Pyannote local và classifier đang triển khai. |
| `data/phase4/synthetic_100/` | 100 hội thoại tổng hợp, nhãn và bản bỏ trùng dùng huấn luyện. |
| `data/phase4/pilot/` | Bộ pilot nhỏ phục vụ kiểm tra và công cụ duyệt nhãn. |
| `samples/` | Các audio MP3 mẫu; WAV chuẩn hóa sẽ được tạo khi xử lý. |
| `scripts/` | Khởi động, migration, train, đánh giá và kiểm tra môi trường. |
| `tests/`, `tools/` | Kiểm thử Python/trình duyệt và công cụ duyệt dữ liệu. |
| `experiments/` | Bằng chứng so sánh, báo cáo huấn luyện cuối, nghiệm thu và kiểm tra UI. |
| `doc/`, `contracts/` | Hướng dẫn hiện hành, báo cáo PDF và hợp đồng API phần 4. |

## Mô hình

- Chép lời: Faster-Whisper Small int8; tách người nói: Pyannote local. Chế độ một người nói bỏ Pyannote.
- Công việc: NER Electra kết hợp luật và bộ phân tích thời gian.
- Biên bản: **TF-IDF + Logistic Regression**, artifact duy nhất đang dùng là `models/phase4-classical/classifier.json`.

Dữ liệu huấn luyện chính có 2.000 câu tự tạo, còn 945 câu sau bỏ trùng; chia 750 train / 195 dev theo nhóm tình huống. Nhãn chưa được kiểm duyệt độc lập, nên điểm dev không đại diện chất lượng trên cuộc họp thực. TextRank và ViT5 còn trong mã để đối chứng và đọc lịch sử; không phải mô hình mặc định của app.

## Thiết lập máy mới

1. Tạo môi trường Python tương thích với model, cài requirements và FFmpeg. Các file requirements được giữ riêng có chủ đích:
   - `requirements.txt`: runtime đầy đủ của dự án gốc.
   - `requirements-phase4.txt`: phiên bản môi trường thử ViT5.
   - `requirements-phase4-app.txt`: chạy API phần 4 không cần audio stack.
   - `requirements-phase4-classifier.txt`: thư viện dùng train classifier.
   - `requirements-phase56.txt`: phiên bản bổ sung cho Word và đánh giá phần 5–6.
2. Tạo `.env` từ `.env.example` khi cài máy mới; điền tài khoản MySQL của máy đó. Không ghi đè `.env` đang chạy.
3. Khởi tạo schema bằng `python -m backend.init_db` nếu chưa có DB; kiểm tra và áp dụng migration bằng `python scripts/migrate_phase4_summary.py --apply` và `python scripts/migrate_phase56.py --apply`.
4. Cung cấp model Pyannote và cache Whisper/NER. Không đưa token hay mật khẩu vào Git. `.env`, audio tải lên và model nặng đã được loại khỏi Git.

## Kiểm tra và huấn luyện

Chạy hồi quy (DB kiểm thử tách biệt):

```powershell
python scripts/verify_phase56.py
```

Kiểm tra giao diện: `node tests/ui/workspace-flow.cjs` (cần Chrome/Playwright; xem hướng dẫn UI về đường dẫn runtime).

Huấn luyện thử lại bộ dữ liệu chính, không tự thay model đang chạy:

```powershell
python scripts/train_phase4_classical.py --data-dir data/phase4/synthetic_100/training-deduplicated --allow-draft-pilot
```

## Tài liệu và bằng chứng

- [Giao diện và quy trình mới](doc/giao-dien-va-quy-trinh-moi.md)
- [Dữ liệu và model phần 4](doc/phase4-synthetic-100-model.md)
- [Hướng dẫn phần 5–6](doc/phan-5-6-huong-dan-va-nghiem-thu.md)
- [Báo cáo nghiệm thu PDF](doc/bao-cao-phan-5-6.pdf)
- [Ghi nhận dọn dự án](doc/don-dep-du-an.md)

Các tài liệu kế hoạch cũ, kết quả trung gian và bản sao artifact đã được đưa ra ngoài dự án trong lượt dọn dẹp. Model, dataset, DB và audio người dùng được giữ nguyên. Không công bố WER/ROUGE trên dữ liệu thực nếu chưa có bản chuẩn đã kiểm tra.
