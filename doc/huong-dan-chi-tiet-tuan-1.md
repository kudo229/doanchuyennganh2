# CẨM NANG HƯỚNG DẪN CHI TIẾT TUẦN 1: CHUẨN BỊ NỀN TẢNG DỰ ÁN MEETING AI

> **Dự án:** Web App Tự Động Ghi Biên Bản Cuộc Họp (Meeting AI)  
> **Mục tiêu Tuần 1:** Xây dựng khung dự án (Repo Git), cài đặt môi trường (Python, venv, ffmpeg), nắm vững kiến thức cốt lõi (FastAPI, JavaScript Fetch/Audio, Hugging Face Token) và chạy thành công API Upload Audio "End-to-End".  
> **Thời gian dự kiến hoàn thành:** 5 – 7 ngày.

---

## MỤC LỤC
1. [Tổng quan mục tiêu & Checklist nghiệm thu (Definition of Done)](#1-tổng-quan-mục-tiêu--checklist-nghiệm-thu)
2. [Phần 1: Quản lý mã nguồn với Git & GitHub](#phần-1-quản-lý-mã-nguồn-với-git--github)
3. [Phần 2: Môi trường lập trình Python & Cài đặt FFmpeg trên Windows](#phần-2-môi-trường-lập-trình-python--cài-đặt-ffmpeg-trên-windows)
4. [Phần 3: Kiến thức cốt lõi FastAPI cho AI Backend](#phần-3-kiến-thức-cốt-lõi-fastapi-cho-ai-backend)
5. [Phần 4: Kiến thức cốt lõi JavaScript & Web Audio cho Frontend](#phần-4-kiến-thức-cốt-lõi-javascript--web-audio-cho-frontend)
6. [Phần 5: Chuẩn bị tài khoản & Token Hugging Face](#phần-5-chuẩn-bị-tài-khoản--token-hugging-face)
7. [Phần 6: Thực hành từng bước – Xây dựng bộ khung chạy được ngay (Code Mẫu)](#phần-6-thực-hành-từng-bước--xây-dựng-bộ-khung-chạy-được-ngay)
8. [Phần 7: Bảng tổng hợp các lỗi kinh điển và cách xử lý (Troubleshooting)](#phần-7-bảng-tổng-hợp-các-lỗi-kinh-điển-và-cách-xử-lý)

---

## 1. TỔNG QUAN MỤC TIÊU & CHECKLIST NGHIỆM THU

Cuối tuần 1, bạn cần đạt được các kết quả cụ thể sau:

- [ ] **Git Repository:** Khởi tạo xong repo trên GitHub, có cấu trúc thư mục rõ ràng, có `.gitignore` chuẩn.
- [ ] **Môi trường Python:** Cài đặt Python 3.10+, tạo và kích hoạt virtual environment (`venv`), cài đặt các package cơ bản.
- [ ] **FFmpeg:** Cài đặt xong `ffmpeg`, chạy lệnh `ffmpeg -version` trên terminal không bị lỗi.
- [ ] **FastAPI Server:** Chạy server `uvicorn backend.main:app --reload`, truy cập được Swagger UI tại `http://127.0.0.1:8000/docs`.
- [ ] **API Upload Audio:** Endpoint `/api/upload` nhận file âm thanh (`.mp3`, `.wav`, `.m4a`), lưu vào thư mục `storage/` và trả về thông tin file (tên, kích thước, định dạng).
- [ ] **Frontend Web cơ bản:** Giao diện HTML/CSS/JS cho phép chọn file, nghe thử audio qua thẻ `<audio>` và bấm nút gửi file lên FastAPI backend qua `fetch()`.
- [ ] **Tài khoản Hugging Face:** Đã tạo tài khoản, sinh **User Access Token** (quyền Read) và đồng ý các điều khoản mô hình pyannote (để chuẩn bị cho Tuần 3).

---

## PHẦN 1: QUẢN LÝ MÃ NGUỒN VỚI GIT & GITHUB

### 1.1. Tại sao cần Git ngay từ đầu?
Dự án AI gồm nhiều module: Speech-to-Text (Whisper), Diarization (pyannote), NER, Summarization và Web. Nếu code trực tiếp trên một nhánh duy nhất mà không có quy ước, bạn sẽ rất dễ gặp lỗi xung đột (conflict), mất code hoặc vô tình commit các file nặng (file audio hàng trăm MB, model weights vài GB) làm hỏng repository.

### 1.2. Chiến lược phân nhánh (Branching Strategy)
- `main` (hoặc `master`): Nhánh chứa mã nguồn ổn định nhất, chỉ merge vào khi tính năng đã test chạy tốt.
- `dev`: Nhánh phát triển chính. Mọi tính năng mới đều bắt đầu từ đây.
- `feature/<tên-tính-năng>`: Nhánh làm việc riêng (ví dụ: `feature/week1-setup`, `feature/whisper-asr`).

### 1.3. File `.gitignore` chuẩn cho dự án Python AI
Tuyệt đối **KHÔNG** đưa lên GitHub các thư mục sau:
- Môi trường ảo (`venv/`, `.env`)
- File nhị phân cache (`__pycache__/`, `*.pyc`)
- Thư mục lưu file âm thanh upload (`storage/`, `uploads/`)
- Trọng số mô hình tải về (`models/*.bin`, `*.pt`, `*.safetensors`)

---

## PHẦN 2: MÔI TRƯỜNG LẬP TRÌNH PYTHON & CÀI ĐẶT FFMPEG TRÊN WINDOWS

### 2.1. Quản lý môi trường ảo (Virtual Environment - `venv`)
Môi trường ảo giúp cô lập thư viện của dự án, tránh xung đột phiên bản với các dự án khác trên máy.

**Các lệnh thao tác trên Windows PowerShell:**
```powershell
# 1. Kiểm tra phiên bản Python (khuyến nghị 3.10 hoặc 3.11)
python --version

# 2. Tạo môi trường ảo tên là 'venv' tại thư mục gốc của dự án
python -m venv venv

# 3. Kích hoạt môi trường ảo
.\venv\Scripts\Activate.ps1

# (Nếu gặp lỗi Execution Policy chặn script, chạy lệnh này rồi kích hoạt lại):
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
*Dấu hiệu kích hoạt thành công:* Bạn sẽ thấy tiền tố `(venv)` xuất hiện ở đầu dòng lệnh terminal.

### 2.2. FFmpeg là gì và tại sao bắt buộc phải có?
- **Khái niệm:** FFmpeg là thư viện mã nguồn mở hàng đầu thế giới về xử lý đa phương tiện (audio, video).
- **Vai trò trong dự án:**
  - Whisper và PyAnnote không đọc trực tiếp file `.mp3` hay `.m4a` thô; phía sau hậu trường (thông qua `torchaudio` hoặc `soundfile`), chúng gọi `ffmpeg` để giải mã (decode) âm thanh thành mảng số thực sóng âm (waveform dạng float32 với tần số mẫu 16.000 Hz, kênh mono).
  - Nếu thiếu FFmpeg, code Whisper sẽ báo lỗi: `FileNotFoundError: [WinError 2] The system cannot find the file specified` hoặc `ffmpeg not found`.

**Hướng dẫn cài đặt FFmpeg trên Windows (3 cách):**

* **Cách 1: Cài bằng Winget (Nhanh nhất - khuyến nghị):**
  Mở PowerShell (quyền Admin hoặc thường) và chạy:
  ```powershell
  winget install Gyan.FFmpeg
  ```
  Sau khi chạy xong, tắt PowerShell và mở lại một cửa sổ mới.

* **Cách 2: Cài bằng Chocolatey (nếu máy có sẵn Choco):**
  ```powershell
  choco install ffmpeg
  ```

* **Cách 3: Tải file nén thủ công:**
  1. Truy cập [https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/)
  2. Tải bản **ffmpeg-release-essentials.zip**.
  3. Giải nén vào thư mục, ví dụ: `C:\ffmpeg`.
  4. Mở Start menu -> gõ `Environment Variables` (Biến môi trường) -> Chọn **Edit the system environment variables**.
  5. Chọn **Environment Variables...** -> Ở mục **System variables**, chọn dòng `Path` -> Nhấn **Edit**.
  6. Nhấn **New** -> Dán đường dẫn thư mục `bin`: `C:\ffmpeg\bin`.
  7. Nhấn OK và khởi động lại toàn bộ Terminal / VS Code / IDE.

* **Kiểm tra cài đặt thành công:**
  ```powershell
  ffmpeg -version
  ```
  Nếu màn hình in ra thông tin phiên bản FFmpeg thì bạn đã hoàn tất!

---

## PHẦN 3: KIẾN THỨC CỐT LÕI FASTAPI CHO AI BACKEND

### 3.1. Tại sao chọn FastAPI thay vì Flask hay Django?
1. **Hiệu năng cao:** Xây dựng trên nền tảng Starlette và Pydantic, hỗ trợ lập trình bất đồng bộ (`async / await`) cực tốt, rất phù hợp khi xử lý các tác vụ AI mất thời gian dài.
2. **Tự động sinh tài liệu Swagger UI:** Bạn có sẵn giao diện test API tại đường dẫn `/docs` mà không cần cài thêm Postman.
3. **Validation dữ liệu tự động:** Bắt lỗi kiểu dữ liệu ngay từ đầu vào nhờ Pydantic Type Hints.

### 3.2. Cách FastAPI xử lý Upload File: `UploadFile` vs `bytes`
Khi upload file âm thanh có dung lượng từ vài MB đến hàng chục MB:
- Dùng `bytes` thông thường: FastAPI sẽ nạp toàn bộ file vào RAM cùng lúc, dễ gây tràn bộ nhớ (Out-of-Memory).
- Dùng `UploadFile`: FastAPI sử dụng bộ đệm (spooled file). Dữ liệu chỉ ghi tạm vào đĩa/RAM từng phần nhỏ (chunking), an toàn tuyệt đối cho file dung lượng lớn.
- **Thư viện bắt buộc:** Cần cài đặt `python-multipart` (`pip install python-multipart`) để FastAPI parse được định dạng `multipart/form-data`.

### 3.3. Vấn đề CORS (Cross-Origin Resource Sharing)
Khi bạn chạy Frontend ở một cổng (hoặc mở file trực tiếp từ `file:///` hoặc `http://127.0.0.1:5500`) và gọi API tới Backend tại `http://127.0.0.1:8000`, trình duyệt sẽ chặn request do vi phạm chính sách cùng nguồn gốc (Same-Origin Policy).
*Giải pháp:* Luôn cấu hình `CORSMiddleware` trong FastAPI cho phép Frontend truy cập:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Cho phép tất cả nguồn gọi API (trong môi trường dev)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## PHẦN 4: KIẾN THỨC CỐT LÕI JAVASCRIPT & WEB AUDIO CHO FRONTEND

Trong dự án này, bạn không nhất thiết phải dùng các framework phức tạp như React hay Vue ngay từ đầu. HTML + Vanilla JavaScript là đủ nhanh, nhẹ và dễ hiểu.

### 4.1. DOM Manipulation & Event Handling
- `document.getElementById('id')`: Lấy phần tử giao diện.
- `addEventListener('change', callback)`: Bắt sự kiện khi người dùng chọn file âm thanh mới.
- `addEventListener('click', callback)`: Bắt sự kiện khi bấm nút Upload / Phân tích.

### 4.2. Xem trước và phát âm thanh: `URL.createObjectURL` & thẻ `<audio>`
Khi người dùng chọn file từ máy tính, thay vì phải upload lên server rồi mới tải về nghe, bạn có thể tạo một URL tạm trỏ trực tiếp vào bộ nhớ trình duyệt:
```javascript
const fileInput = document.getElementById('audioInput');
const audioElement = document.getElementById('audioPlayer');

fileInput.addEventListener('change', (event) => {
    const file = event.target.files[0];
    if (file) {
        // Tạo link blob tạm thời
        const audioUrl = URL.createObjectURL(file);
        audioElement.src = audioUrl;
        audioElement.style.display = 'block';
    }
});
```

### 4.3. Gửi file lên API bằng `FormData` và `fetch()`
Dữ liệu gửi file bắt buộc phải đóng gói dưới dạng `FormData`:
```javascript
async function uploadAudio(file) {
    const formData = new FormData();
    formData.append('file', file); // 'file' phải trùng tên tham số file: UploadFile trong FastAPI

    const response = await fetch('http://127.0.0.1:8000/api/upload', {
        method: 'POST',
        body: formData // Lưu ý: KHÔNG tự gõ Content-Type: multipart/form-data, trình duyệt sẽ tự sinh boundary
    });

    const data = await response.json();
    return data;
}
```

---

## PHẦN 5: CHUẨN BỊ TÀI KHOẢN & TOKEN HUGGING FACE

Ở Tuần 3, bạn sẽ dùng mô hình `pyannote/speaker-diarization-3.1` để phân biệt ai đang nói đoạn nào. Thư viện này yêu cầu bạn phải có token xác thực với Hugging Face.

### Các bước chuẩn bị ngay trong Tuần 1:
1. **Đăng ký tài khoản:** Vào [https://huggingface.co/join](https://huggingface.co/join) để đăng ký (miễn phí).
2. **Chấp nhận điều khoản mô hình (Gated Models):**
   Đăng nhập tài khoản và truy cập vào 2 liên kết sau, nhấn nút **"Agree and access repository"**:
   - Model 1: [https://huggingface.co/pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
   - Model 2: [https://huggingface.co/pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
3. **Tạo Access Token:**
   - Vào mục **Settings** -> **Access Tokens** ([https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)).
   - Bấm **Create new token**.
   - Chọn loại **Read** (đọc mô hình).
   - Đặt tên token: `meeting-ai-token`.
   - Copy mã token (có dạng `hf_xxxxxxxxxxxxxxxxx`) và lưu vào một file nháp bí mật (sẽ dùng trong file cấu hình `.env` sau này).

---

## PHẦN 6: THỰC HÀNH TỪNG BƯỚC – XÂY DỰNG BỘ KHUNG CHẠY ĐƯỢC NGAY

Dưới đây là các bước thực hành để tạo nên một dự án hoàn chỉnh chạy được 100%.

### Bước 1: Khởi tạo cấu trúc thư mục
Mở terminal tại thư mục dự án và chạy các lệnh tạo thư mục:
```powershell
mkdir backend
mkdir backend\pipeline
mkdir backend\models
mkdir backend\storage
mkdir frontend
mkdir data
mkdir notebooks
```

### Bước 2: Tạo file `.gitignore`
Tạo file `.gitignore` tại thư mục gốc với nội dung:
```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
venv/
.env

# Storage & Uploads
backend/storage/*
!backend/storage/.gitkeep

# Models & Weights
*.pt
*.bin
*.onnx
*.safetensors

# IDE & OS
.vscode/
.idea/
.DS_Store
Thumbs.db
```
*(Tạo thêm file rỗng `backend/storage/.gitkeep` để Git giữ lại thư mục `storage` rỗng).*

### Bước 3: Tạo file `requirements.txt`
Tạo file `requirements.txt` tại thư mục gốc:
```txt
fastapi>=0.110.0
uvicorn[standard]>=0.28.0
python-multipart>=0.0.9
pydantic>=2.6.0
aiofiles>=23.2.1
requests>=2.31.0
```

Cài đặt các gói thư viện vào môi trường ảo:
```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Bước 4: Viết mã nguồn Backend (`backend/main.py`)
Tạo file `backend/main.py`:
```python
import os
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# 1. Khởi tạo FastAPI app
app = FastAPI(
    title="Meeting AI API",
    description="Backend API phục vụ tự động chuyển đổi âm thanh cuộc họp sang biên bản",
    version="1.0.0"
)

# 2. Cấu hình CORS để Frontend gọi được API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong môi trường phát triển, cho phép mọi domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Định nghĩa thư mục lưu trữ file
BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# Danh sách định dạng âm thanh hợp lệ
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}

@app.get("/")
def read_root():
    """Kiểm tra server có đang hoạt động hay không."""
    return {
        "status": "success",
        "message": "Chào mừng bạn đến với Meeting AI API!",
        "version": "1.0.0"
    }

@app.post("/api/upload")
async def upload_audio(file: UploadFile = File(...)):
    """
    Endpoint tiếp nhận file âm thanh từ Frontend và lưu trữ vào thư mục storage.
    """
    # Lấy phần mở rộng của file
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Định dạng file không được hỗ trợ ({file_ext}). Chỉ chấp nhận: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )
    
    # Tạo đường dẫn lưu file an toàn
    # Để tránh trùng lặp tên, trong thực tế có thể thêm timestamp hoặc uuid
    destination_path = STORAGE_DIR / file.filename

    try:
        # Ghi file theo chunk để tối ưu dung lượng RAM
        with open(destination_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        file_size_bytes = os.path.getsize(destination_path)
        file_size_mb = round(file_size_bytes / (1024 * 1024), 2)

        return {
            "status": "success",
            "message": "Upload file âm thanh thành công!",
            "data": {
                "filename": file.filename,
                "saved_path": str(destination_path),
                "extension": file_ext,
                "size_mb": file_size_mb
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi khi lưu file trên server: {str(e)}"
        )
    finally:
        file.file.close()
```

### Bước 5: Viết giao diện Frontend

#### File `frontend/index.html`:
```html
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Meeting AI - Tự động ghi biên bản cuộc họp</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>🎙️ Meeting AI</h1>
            <p class="subtitle">Trợ lý ghi biên bản và trích xuất hành động cuộc họp thông minh</p>
        </header>

        <main class="card">
            <h2>Bước 1: Tải lên file âm thanh cuộc họp</h2>
            <p class="desc">Hỗ trợ các định dạng: MP3, WAV, M4A, AAC, FLAC</p>

            <div class="upload-zone" id="dropZone">
                <input type="file" id="audioInput" accept=".mp3,.wav,.m4a,.aac,.flac">
                <label for="audioInput" class="upload-btn">📁 Chọn file âm thanh</label>
                <p id="selectedFileName">Chưa chọn file nào</p>
            </div>

            <!-- Trình phát nghe trước âm thanh -->
            <div class="audio-preview-section" id="audioPreviewSection" style="display: none;">
                <h3>Nghe thử trước khi gửi:</h3>
                <audio id="audioPlayer" controls></audio>
            </div>

            <button id="uploadBtn" class="action-btn" disabled>🚀 Gửi lên Server (FastAPI)</button>

            <!-- Trạng thái & kết quả -->
            <div id="statusMessage" class="status-box" style="display: none;"></div>
            
            <div id="resultBox" class="result-box" style="display: none;">
                <h3>Kết quả từ Server:</h3>
                <pre id="jsonResult"></pre>
            </div>
        </main>
    </div>

    <script src="app.js"></script>
</body>
</html>
```

#### File `frontend/style.css`:
```css
:root {
    --primary: #4f46e5;
    --primary-hover: #4338ca;
    --bg: #f8fafc;
    --card-bg: #ffffff;
    --text-main: #1e293b;
    --text-muted: #64748b;
    --border: #e2e8f0;
    --success: #10b981;
    --error: #ef4444;
}

* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

body {
    background-color: var(--bg);
    color: var(--text-main);
    display: flex;
    justify-content: center;
    padding: 40px 20px;
}

.container {
    width: 100%;
    max-width: 680px;
}

header {
    text-align: center;
    margin-bottom: 30px;
}

header h1 {
    font-size: 2.2rem;
    color: var(--primary);
    margin-bottom: 8px;
}

.subtitle {
    color: var(--text-muted);
}

.card {
    background: var(--card-bg);
    border-radius: 12px;
    padding: 30px;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1);
}

.card h2 {
    font-size: 1.3rem;
    margin-bottom: 6px;
}

.desc {
    font-size: 0.9rem;
    color: var(--text-muted);
    margin-bottom: 20px;
}

.upload-zone {
    border: 2px dashed var(--border);
    border-radius: 8px;
    padding: 30px;
    text-align: center;
    margin-bottom: 20px;
    background: #fdfdfd;
}

.upload-zone input[type="file"] {
    display: none;
}

.upload-btn {
    display: inline-block;
    background-color: #f1f5f9;
    color: var(--text-main);
    padding: 10px 20px;
    border-radius: 6px;
    font-weight: 600;
    cursor: pointer;
    border: 1px solid var(--border);
    transition: all 0.2s;
}

.upload-btn:hover {
    background-color: #e2e8f0;
}

#selectedFileName {
    margin-top: 12px;
    font-size: 0.9rem;
    color: var(--text-muted);
}

.audio-preview-section {
    margin-bottom: 20px;
}

.audio-preview-section h3 {
    font-size: 0.95rem;
    margin-bottom: 8px;
    color: var(--text-muted);
}

audio {
    width: 100%;
    border-radius: 6px;
}

.action-btn {
    width: 100%;
    padding: 12px;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 6px;
    font-size: 1rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.2s;
}

.action-btn:hover:not(:disabled) {
    background-color: var(--primary-hover);
}

.action-btn:disabled {
    background-color: #cbd5e1;
    cursor: not-allowed;
}

.status-box {
    margin-top: 16px;
    padding: 12px;
    border-radius: 6px;
    font-size: 0.95rem;
}

.status-box.info {
    background-color: #e0f2fe;
    color: #0369a1;
}

.status-box.success {
    background-color: #dcfce7;
    color: #15803d;
}

.status-box.error {
    background-color: #fee2e2;
    color: #b91c1c;
}

.result-box {
    margin-top: 20px;
    border-top: 1px solid var(--border);
    padding-top: 16px;
}

.result-box h3 {
    font-size: 1rem;
    margin-bottom: 8px;
}

pre {
    background: #0f172a;
    color: #38bdf8;
    padding: 12px;
    border-radius: 6px;
    overflow-x: auto;
    font-size: 0.85rem;
}
```

#### File `frontend/app.js`:
```javascript
const audioInput = document.getElementById('audioInput');
const selectedFileName = document.getElementById('selectedFileName');
const audioPreviewSection = document.getElementById('audioPreviewSection');
const audioPlayer = document.getElementById('audioPlayer');
const uploadBtn = document.getElementById('uploadBtn');
const statusMessage = document.getElementById('statusMessage');
const resultBox = document.getElementById('resultBox');
const jsonResult = document.getElementById('jsonResult');

// Cấu hình URL của Backend API
const API_URL = 'http://127.0.0.1:8000/api/upload';

let currentSelectedFile = null;

// 1. Lắng nghe sự kiện người dùng chọn file
audioInput.addEventListener('change', (event) => {
    const file = event.target.files[0];
    if (!file) return;

    currentSelectedFile = file;
    selectedFileName.textContent = `Đã chọn: ${file.name} (${(file.size / (1024 * 1024)).toFixed(2)} MB)`;

    // Tạo URL blob phát âm thanh trực tiếp
    const blobUrl = URL.createObjectURL(file);
    audioPlayer.src = blobUrl;
    audioPreviewSection.style.display = 'block';

    // Kích hoạt nút upload
    uploadBtn.disabled = false;
    
    // Reset thông báo cũ
    hideStatus();
    resultBox.style.display = 'none';
});

// 2. Lắng nghe sự kiện bấm nút Upload
uploadBtn.addEventListener('click', async () => {
    if (!currentSelectedFile) {
        showStatus('Vui lòng chọn một file âm thanh trước!', 'error');
        return;
    }

    // Hiển thị trạng thái đang gửi
    uploadBtn.disabled = true;
    showStatus('Đang tải file lên máy chủ FastAPI... Vui lòng chờ!', 'info');

    // Chuẩn bị dữ liệu FormData
    const formData = new FormData();
    formData.append('file', currentSelectedFile);

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Có lỗi xảy ra khi tải file lên.');
        }

        // Thông báo thành công
        showStatus('Tải lên thành công! File đã được lưu an toàn trên Backend.', 'success');
        
        // Hiển thị chi tiết phản hồi JSON từ Server
        resultBox.style.display = 'block';
        jsonResult.textContent = JSON.stringify(data, null, 2);

    } catch (error) {
        showStatus(`Thất bại: ${error.message}`, 'error');
    } finally {
        uploadBtn.disabled = false;
    }
});

function showStatus(message, type) {
    statusMessage.textContent = message;
    statusMessage.className = `status-box ${type}`;
    statusMessage.style.display = 'block';
}

function hideStatus() {
    statusMessage.style.display = 'none';
}
```

---

### Bước 6: Chạy thử và nghiệm thu hệ thống

1. **Khởi động Backend FastAPI:**
   Mở cửa sổ PowerShell thứ nhất tại thư mục gốc:
   ```powershell
   .\venv\Scripts\Activate.ps1
   uvicorn backend.main:app --reload
   ```
   Bạn sẽ thấy terminal báo: `Application startup complete. Uvicorn running on http://127.0.0.1:8000`.

2. **Kiểm tra Swagger UI tự động:**
   Mở trình duyệt truy cập: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Bạn sẽ thấy giao diện tương tác trực tiếp với API `/api/upload`.

3. **Mở Frontend:**
   - Cách đơn giản: Nhấp đúp trực tiếp vào file `frontend/index.html` để mở trên trình duyệt.
   - Cách chuyên nghiệp (dùng Live Server): Nếu bạn cài extension Live Server trên VS Code, nhấn chuột phải vào `frontend/index.html` -> chọn **Open with Live Server** (chạy tại cổng `http://127.0.0.1:5500`).

4. **Thực hiện Test Upload:**
   - Bấm nút **"📁 Chọn file âm thanh"**, chọn một file bất kỳ (`.mp3` hoặc `.wav`).
   - Nghe thử xem thanh phát `<audio>` có phát được tiếng không.
   - Bấm nút **"🚀 Gửi lên Server (FastAPI)"**.
   - Kiểm tra xem màn hình có hiện hộp màu xanh báo thành công kèm thông tin kích thước file hay không.
   - Vào thư mục `backend/storage/` trên máy kiểm tra xem file đã xuất hiện ở đó chưa.

---

## PHẦN 7: BẢNG TỔNG HỢP CÁC LỖI KINH ĐIỂN VÀ CÁCH XỬ LÝ (TROUBLESHOOTING)

| Hiện tượng lỗi | Nguyên nhân | Cách khắc phục |
|---|---|---|
| `Execution of scripts is disabled on this system` khi chạy `Activate.ps1` | Chính sách bảo mật PowerShell của Windows chặn script bên ngoài | Chạy lệnh `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` rồi activate lại. |
| `Failed to fetch` hoặc `CORS policy blocked` trên Console trình duyệt | Backend chưa cấu hình `CORSMiddleware` hoặc chưa bật server FastAPI | Kiểm tra xem backend đã chạy chưa (`127.0.0.1:8000`) và xác nhận đã có đoạn `app.add_middleware(CORSMiddleware, ...)` trong `main.py`. |
| `422 Unprocessable Entity` khi gọi `/api/upload` | Tên field gửi từ `formData.append('key', ...)` không khớp với tên tham số hàm trong FastAPI | Trong `main.py` khai báo `file: UploadFile = File(...)` thì ở JS bắt buộc phải là `formData.append('file', file)`. |
| `AttributeError: 'NoneType' object has no attribute 'write'` | Chưa cài `python-multipart` | Chạy lệnh `pip install python-multipart`. |
| `ffmpeg: command not found` | Chưa thêm đường dẫn `bin` của FFmpeg vào biến môi trường `Path` | Cài qua `winget install Gyan.FFmpeg` hoặc chỉnh sửa biến môi trường `Path`, sau đó **tắt và mở lại toàn bộ Terminal / VS Code**. |
| Dung lượng file lớn bị ngắt kết nối giữa chừng | Mạng chậm hoặc dùng `read()` toàn bộ thay vì stream/chunk | Dùng `shutil.copyfileobj(file.file, buffer)` như trong code mẫu ở trên. |

---

## TỔNG KẾT TUẦN 1 & BƯỚC ĐỆM CHO TUẦN 2

Khi bạn đã hoàn thành tất cả các bước trên và test upload file thành công, bạn đã:
1. Có cấu trúc dự án chuẩn chỉ theo kiến trúc Client-Server.
2. Nắm vững cơ chế trao đổi dữ liệu giữa Web Frontend và Python Backend.
3. Chuẩn bị sẵn sàng bộ giải mã âm thanh `ffmpeg` và tài khoản Hugging Face.

**Ở Tuần 2:** Chúng ta sẽ tiếp nhận file vừa upload này trong thư mục `storage/`, truyền vào mô hình **OpenAI Whisper / faster-whisper**, tiến hành nhận diện giọng nói tiếng Việt và trả về đoạn text kèm mốc thời gian (timestamps: `start`, `end`, `text`).
