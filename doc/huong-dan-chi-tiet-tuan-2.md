# CẨM NANG HƯỚNG DẪN CHI TIẾT TUẦN 2: SPEECH-TO-TEXT VỚI WHISPER (NHẬN DẠNG GIỌNG NÓI TIẾNG VIỆT)

> **Dự án:** Web App Tự Động Ghi Biên Bản Cuộc Họp (Meeting AI)  
> **Trọng tâm Tuần 2:** Bước 1a trong Pipeline – Chuyển đổi file âm thanh cuộc họp thành văn bản có gắn mốc thời gian (Timestamps: `start`, `end`, `text`).  
> **Thời gian dự kiến hoàn thành:** 5 – 7 ngày.

---

## MỤC LỤC
1. [Mục tiêu tuần 2 & Tiêu chí nghiệm thu (Definition of Done)](#1-mục-tiêu-tuần-2--tiêu-chí-nghiệm-thu)
2. [Phần 1: Tổng quan lý thuyết Speech-to-Text (ASR) & Kiến trúc Whisper](#phần-1-tổng-quan-lý-thuyết-speech-to-text-asr--kiến-trúc-whisper)
3. [Phần 2: Lựa chọn công nghệ: openai-whisper vs faster-whisper vs PhoWhisper](#phần-2-lựa-chọn-công-nghệ-openai-whisper-vs-faster-whisper-vs-phowhisper)
4. [Phần 3: Tiền xử lý âm thanh cuộc họp (Audio Pre-processing)](#phần-3-tiền-xử-lý-âm-thanh-cuộc-họp-audio-pre-processing)
5. [Phần 4: Thiết kế Module `asr.py` & Chuẩn hóa dữ liệu đầu ra](#phần-4-thiết-kế-module-asrpy--chuẩn-hóa-dữ-liệu-đầu-ra)
6. [Phần 5: Thực hành từng bước (Step-by-Step Hands-on)](#phần-5-thực-hành-từng-bước-step-by-step-hands-on)
   - [Bước 1: Cập nhật thư viện & Cài đặt PyTorch, faster-whisper](#bước-1-cập-nhật-thư-viện--cài-đặt-pytorch-faster-whisper)
   - [Bước 2: Viết script thử nghiệm & đo đạc so sánh model (Notebook/Script)](#bước-2-viết-script-thử-nghiệm--đo-đạc-so-sánh-model)
   - [Bước 3: Hoàn thiện Module `backend/pipeline/asr.py`](#bước-3-hoàn-thiện-module-backendpipelineasrpy)
   - [Bước 4: Tích hợp API Endpoint `/api/transcribe` vào FastAPI](#bước-4-tích-hợp-api-endpoint-apitranscribe-vào-fastapi)
   - [Bước 5: Nâng cấp Giao diện Frontend hiển thị kịch bản kèm thời gian](#bước-5-nâng-cấp-giao-diện-frontend-hiển-thị-kịch-bản-kèm-thời-gian)
7. [Phần 6: Bảng so sánh thực nghiệm các cỡ Model Whisper](#phần-6-bảng-so-sánh-thực-nghiệm-các-cỡ-model-whisper)
8. [Phần 7: Bảng tổng hợp lỗi thường gặp & Cách khắc phục (Troubleshooting)](#phần-7-bảng-tổng-hợp-lỗi-thường-gặp--cách-khắc-phục)

---

## 1. MỤC TIÊU TUẦN 2 & TIÊU CHÍ NGHIỆM THU

Kết thúc Tuần 2, bạn cần đạt được các kết quả cụ thể:

- [ ] **Môi trường ASR:** Cài đặt thành công `faster-whisper` và cấu hình chạy được trên CPU hoặc GPU (CUDA).
- [ ] **Tiền xử lý Audio:** Hiểu và áp dụng được chuẩn hóa âm thanh (16kHz, mono) trước khi đưa vào mô hình.
- [ ] **Module `backend/pipeline/asr.py`:** Viết xong hàm `transcribe(audio_path, model_size)` trả về danh sách các segments chuẩn:
  ```json
  [
    {"start": 0.0, "end": 3.42, "text": "Chào mọi người, hôm nay chúng ta bắt đầu cuộc họp dự án."},
    {"start": 3.85, "end": 7.20, "text": "Hôm nay tôi sẽ báo cáo tiến độ tuần vừa qua."}
  ]
  ```
- [ ] **Báo cáo so sánh Model:** Chạy thử nghiệm ít nhất 2 kích cỡ model (`base`/`small` hoặc `small`/`medium`), ghi nhận thời gian chạy (Execution Time) và chất lượng nhận diện tiếng Việt.
- [ ] **Kết nối Full Flow:** Trên giao diện Web, sau khi upload file audio, người dùng có thể bấm nút **"Bắt đầu chuyển giọng nói (Transcribe)"** và giao diện hiển thị danh sách câu nói với mốc thời gian `[mm:ss - mm:ss]`.

---

## PHẦN 1: TỔNG QUAN LÝ THUYẾT SPEECH-TO-TEXT (ASR) & KIẾN TRÚC WHISPER

### 1.1. Automatic Speech Recognition (ASR) là gì?
ASR là bài toán chuyển đổi tín hiệu sóng âm liên tục (audio waveform) thành chuỗi văn bản (text). 

### 1.2. Cách thức hoạt động của OpenAI Whisper
Whisper là mô hình học sâu dạng **Encoder-Decoder Transformer** được OpenAI huấn luyện trên hơn **680.000 giờ** dữ liệu âm thanh đa ngôn ngữ thu thập từ Internet:

```
[Audio thô] 
    │
    ▼ (FFmpeg)
[16.000 Hz, Mono]
    │
    ▼ (Biến đổi Fourier ngắn - STFT)
[Log-Mel Spectrogram 80-channel]
    │
    ▼
┌─────────────────────────┐
│     Audio Encoder       │ (Transformer blocks)
│ Trích xuất đặc trưng âm │
└────────────┬────────────┘
             │ 
             ▼
┌─────────────────────────┐
│     Text Decoder        │ (Autoregressive Transformer)
│ Sinh từng từ/token text │
└────────────┬────────────┘
             │
             ▼
[Văn bản có mốc thời gian: <|0.00|> Chào mọi người <|3.42|>]
```

1. **Chuẩn hóa sóng âm:** Âm thanh đầu vào được cắt thành từng khối 30 giây (30-second chunks), đưa về tần số mẫu 16.000 Hz, kênh mono.
2. **Log-Mel Spectrogram:** Chuyển đổi sóng âm thời gian thành ma trận phổ tần số 80 kênh (mô phỏng cách tai người nghe các dải âm).
3. **Audio Encoder:** Biến đổi phổ âm thanh thành biểu diễn ẩn (hidden representations).
4. **Text Decoder:** Dự đoán chuỗi token văn bản. Điểm đặc biệt của Whisper là sinh kèm **Timestamp Tokens** đặc biệt (ví dụ `<|0.00|>`, `<|2.50|>`), giúp mô hình tự căn chỉnh thời gian bắt đầu và kết thúc của từng câu nói mà không cần thuật toán căn chỉnh ngoài.

---

## PHẦN 2: LỰA CHỌN CÔNG NGHỆ: OPENAI-WHISPER VS FASTER-WHISPER VS PHOWHISPER

Trong dự án này, bạn có 3 lựa chọn chính. Dưới đây là phân tích ưu nhược điểm để đưa ra quyết định tối ưu:

| Tiêu chí | `openai-whisper` (Gốc) | `faster-whisper` (Khuyến nghị số 1) | `PhoWhisper` (VinAI) |
|---|---|---|---|
| **Engine thực thi** | PyTorch thuần | CTranslate2 (C++ Inference Engine) | PyTorch / HuggingFace Transformers |
| **Tốc độ xử lý** | 1x (Chuẩn) | **Nhanh hơn 3x – 4x** | 1x |
| **Tiêu tốn RAM/VRAM** | Cao (dễ tràn VRAM trên GPU máy tính) | **Giảm ~50%** nhờ kỹ thuật lượng tử hóa (int8, float16) | Cao tương đương bản gốc |
| **Hỗ trợ VAD tích hợp** | Phải tự code thêm | **Tích hợp sẵn Silero VAD** (loại bỏ khoảng lặng tự động) | Phải tự cấu hình |
| **Tiếng Việt** | Rất tốt từ bản `small` trở lên | Rất tốt từ bản `small` trở lên | Tối ưu riêng cho phương ngữ tiếng Việt |
| **Khuyến nghị cho dự án** | Phù hợp nghiên cứu | **Lựa chọn tối ưu nhất cho đồ án Web App** | Thử nghiệm đối chiếu nếu cần độ chính xác tối đa |

> 💡 **Quyết định cho dự án:** Chúng ta sẽ sử dụng **`faster-whisper`** làm bộ xử lý cốt lõi. Lý do: Nó chạy cực nhanh, tốn ít tài nguyên máy (chạy mượt trên CPU máy tính cá nhân hoặc GPU tầm trung) và có sẵn **VAD filter** giúp hạn chế hiện tượng Whisper bị lặp từ ("hallucination") khi cuộc họp có khoảng lặng dài.

---

## PHẦN 3: TIỀN XỬ LÝ ÂM THANH CUỘC HỌP (AUDIO PRE-PROCESSING)

Âm thanh cuộc họp thực tế thường gặp 3 vấn đề:
1. File từ các nguồn khác nhau: `.m4a` từ iPhone, `.mp3` từ máy ghi âm, `.wav` từ Zoom/Teams.
2. Tần số mẫu (Sample Rate) khác nhau (44.1kHz, 48kHz) và nhiều kênh âm thanh (Stereo 2 kênh).
3. Khoảng lặng dài giữa các người nói (gây tốn thời gian suy luận và khiến Whisper dễ sinh từ rác).

### Chuẩn hóa bằng FFmpeg trong Python:
Dù `faster-whisper` có thể tự decode file qua ffmpeg ngầm, việc kiểm soát tiền xử lý bằng hàm tiện ích giúp đảm bảo độ ổn định:
```python
# Chuyển đổi âm thanh chuẩn: Mono (1 kênh), 16000Hz Sample rate
import subprocess

def convert_audio_to_16k_mono(input_path: str, output_path: str):
    command = [
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-ac", "1",           # mono (1 kênh)
        "-ar", "16000",       # 16.000 Hz
        "-vn",                # bỏ luồng video nếu có
        str(output_path)
    ]
    subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
```

---

## PHẦN 4: THIẾT KẾ MODULE `ASR.PY` & CHUẨN HÓA DỮ LIỆU ĐẦU RA

Để các tuần sau (Tuần 3 pyannote phân biệt người nói, Tuần 4-5 NER trích xuất việc) hoạt động trơn tru, hàm `transcribe()` bắt buộc phải trả về dữ liệu có cấu trúc đồng nhất:

### Định dạng chuẩn của 1 đoạn câu (Segment):
```python
{
    "id": 0,                # Thứ tự câu trong cuộc họp
    "start": 1.25,          # Giây bắt đầu (float, làm tròn 2 chữ số)
    "end": 5.40,            # Giây kết thúc (float, làm tròn 2 chữ số)
    "text": "Nội dung câu nói đã được loại bỏ khoảng trắng thừa."
}
```

---

## PHẦN 5: THỰC HÀNH TỪNG BƯỚC (STEP-BY-STEP HANDS-ON)

### Bước 1: Cập nhật thư viện & Cài đặt PyTorch, faster-whisper

Kích hoạt môi trường ảo `venv` trên PowerShell:
```powershell
.\venv\Scripts\Activate.ps1
```

Cập nhật file `requirements.txt` tại thư mục gốc:
```txt
fastapi>=0.110.0
uvicorn[standard]>=0.28.0
python-multipart>=0.0.9
pydantic>=2.6.0
aiofiles>=23.2.1
requests>=2.31.0

# Bổ sung cho Tuần 2:
faster-whisper>=1.0.0
torch>=2.1.0
torchaudio>=2.1.0
```

Chạy lệnh cài đặt:
```powershell
pip install -r requirements.txt
```

> **Lưu ý kiểm tra GPU:**
> Mở Python test xem máy bạn có nhận GPU NVIDIA hay không:
> ```powershell
> python -c "import torch; print('CUDA Available:', torch.cuda.is_available())"
> ```
> - Nếu in ra `True`: Bạn có thể dùng `device="cuda", compute_type="float16"`.
> - Nếu in ra `False`: Bạn dùng `device="cpu", compute_type="int8"` (vẫn chạy rất nhanh với faster-whisper!).

---

### Bước 2: Viết script thử nghiệm & đo đạc so sánh model

Tạo một file test độc lập tại `notebooks/test_whisper.py` để chạy thử nghiệm với 1 file âm thanh tiếng Việt ngắn (chuẩn bị sẵn 1 file test khoảng 15-30 giây đặt tại `data/sample_meeting.mp3`):

```python
# notebooks/test_whisper.py
import time
from faster-whisper import WhisperModel

AUDIO_PATH = "data/sample_meeting.mp3"  # Thay bằng đường dẫn file âm thanh thật của bạn
MODEL_SIZE = "small"                    # Thử lần lượt: 'base', 'small', 'medium'

print(f"--- Đang tải mô hình {MODEL_SIZE}... ---")
start_load = time.time()

# Cấu hình CPU int8 (chạy được trên mọi máy tính)
# Nếu máy bạn có GPU NVIDIA, đổi thành: device="cuda", compute_type="float16"
model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
print(f"Tải mô hình xong sau: {time.time() - start_load:.2f} giây")

print(f"--- Bắt đầu nhận diện: {AUDIO_PATH} ---")
start_transcribe = time.time()

# Thực hiện transcribe
segments, info = model.transcribe(
    AUDIO_PATH,
    language="vi",             # Ép ngôn ngữ tiếng Việt để tăng độ chính xác và tốc độ
    beam_size=5,               # Tìm kiếm chùm (beam search) cho kết quả chính xác hơn
    vad_filter=True,           # Bật bộ lọc phát hiện tiếng nói (bỏ qua khoảng lặng)
    vad_parameters=dict(min_silence_duration_ms=500)
)

print(f"Ngôn ngữ phát hiện: {info.language} (Độ tin cậy: {info.language_probability:.2f})")
print(f"Tổng thời lượng audio: {info.duration:.2f} giây\n")
print("=== KẾT QUẢ TỪNG ĐOẠN ===")

result_segments = []
for segment in segments:
    print(f"[{segment.start:05.2f}s -> {segment.end:05.2f}s] {segment.text}")
    result_segments.append({
        "start": round(segment.start, 2),
        "end": round(segment.end, 2),
        "text": segment.text.strip()
    })

elapsed_time = time.time() - start_transcribe
print(f"\nThời gian xử lý: {elapsed_time:.2f} giây")
print(f"Tốc độ: Nhanh gấp {info.duration / elapsed_time:.2f}x so với thời gian thực!")
```

Chạy file test này:
```powershell
python notebooks/test_whisper.py
```

---

### Bước 3: Hoàn thiện Module `backend/pipeline/asr.py`

Bây giờ ta đóng gói logic nhận dạng thành một module chuẩn tại `backend/pipeline/asr.py` để sử dụng cho backend:

```python
# backend/pipeline/asr.py
import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from faster_whisper import WhisperModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Biến toàn cục lưu instance của model (Singleton pattern để không tải lại model mỗi request)
_whisper_model_instance: Optional[WhisperModel] = None
_current_model_size: Optional[str] = None

def get_whisper_model(model_size: str = "small", device: str = "auto") -> WhisperModel:
    """
    Khởi tạo và cache WhisperModel để tái sử dụng giữa các request.
    """
    global _whisper_model_instance, _current_model_size

    if device == "auto":
        try:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            device = "cpu"

    compute_type = "float16" if device == "cuda" else "int8"

    if _whisper_model_instance is None or _current_model_size != model_size:
        logger.info(f"Đang khởi tạo faster-whisper [Model: {model_size}, Device: {device}, Compute: {compute_type}]...")
        _whisper_model_instance = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type
        )
        _current_model_size = model_size
        logger.info("Khởi tạo faster-whisper thành công!")

    return _whisper_model_instance

def transcribe_audio(
    audio_path: str,
    model_size: str = "small",
    language: str = "vi"
) -> Dict[str, Any]:
    """
    Chuyển đổi file âm thanh thành danh sách các câu kèm mốc thời gian.
    
    Args:
        audio_path (str): Đường dẫn tới file âm thanh.
        model_size (str): Kích cỡ model ('base', 'small', 'medium'). Mặc định 'small'.
        language (str): Ngôn ngữ ('vi' cho tiếng Việt).
        
    Returns:
        Dict chứa:
            - duration: Tổng thời lượng audio (giây)
            - language: Ngôn ngữ nhận diện
            - segments: Danh sách các đoạn [{'id', 'start', 'end', 'text'}]
            - full_text: Toàn bộ văn bản gộp lại
    """
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Không tìm thấy file âm thanh tại: {audio_path}")

    model = get_whisper_model(model_size=model_size)

    logger.info(f"Bắt đầu transcribe file: {audio_path}")
    
    segments_generator, info = model.transcribe(
        audio_path,
        language=language,
        beam_size=5,
        vad_filter=True,  # Bật lọc tiếng nói, cắt bỏ khoảng lặng
        vad_parameters=dict(min_silence_duration_ms=500)
    )

    result_segments: List[Dict[str, Any]] = []
    text_chunks: List[str] = []

    for idx, seg in enumerate(segments_generator):
        cleaned_text = seg.text.strip()
        if not cleaned_text:
            continue

        result_segments.append({
            "id": idx,
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": cleaned_text
        })
        text_chunks.append(cleaned_text)

    full_text = " ".join(text_chunks)
    logger.info(f"Hoàn thành transcribe: {len(result_segments)} segments được trích xuất.")

    return {
        "duration": round(info.duration, 2),
        "language": info.language,
        "language_probability": round(info.language_probability, 2),
        "segments": result_segments,
        "full_text": full_text
    }
```

---

### Bước 4: Tích hợp API Endpoint `/api/transcribe` vào FastAPI

Cập nhật file `backend/main.py`: Thêm endpoint `/api/transcribe` để gọi hàm từ module vừa tạo:

```python
# Cập nhật backend/main.py
import os
import shutil
from pathlib import Path
from pydantic import BaseModel
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Import module ASR
from backend.pipeline.asr import transcribe_audio

app = FastAPI(
    title="Meeting AI API",
    description="Backend API phục vụ tự động ghi biên bản cuộc họp",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}

# Schema dữ liệu cho yêu cầu Transcribe
class TranscribeRequest(BaseModel):
    filename: str
    model_size: str = "small"  # Mặc định là 'small'

@app.get("/")
def read_root():
    return {"status": "success", "message": "Meeting AI API is running!"}

@app.post("/api/upload")
async def upload_audio(file: UploadFile = File(...)):
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Định dạng {file_ext} không được hỗ trợ."
        )

    destination_path = STORAGE_DIR / file.filename
    try:
        with open(destination_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size_mb = round(os.path.getsize(destination_path) / (1024 * 1024), 2)
        return {
            "status": "success",
            "message": "Upload file thành công!",
            "data": {
                "filename": file.filename,
                "saved_path": str(destination_path),
                "size_mb": file_size_mb
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        file.file.close()

@app.post("/api/transcribe")
def transcribe_meeting(req: TranscribeRequest):
    """
    Endpoint kích hoạt Speech-to-Text Whisper trên file đã upload.
    """
    target_path = STORAGE_DIR / req.filename
    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file âm thanh trên hệ thống.")

    try:
        # Gọi module ASR xử lý
        result = transcribe_audio(
            audio_path=str(target_path),
            model_size=req.model_size,
            language="vi"
        )
        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi xử lý nhận dạng âm thanh: {str(e)}")
```

---

### Bước 5: Nâng cấp Giao diện Frontend hiển thị kịch bản kèm thời gian

Cập nhật giao diện để sau khi người dùng upload thành công, có thêm tùy chọn chọn cỡ model (`base`, `small`, `medium`), bấm nút **"Chuyển giọng nói sang văn bản"**, và kết quả hiện ra dạng bảng/danh sách câu chuyên nghiệp.

#### 1. Cập nhật `frontend/index.html` (thêm khu vực kịch bản):
Thêm đoạn sau vào bên dưới nút Upload trong `frontend/index.html`:
```html
<!-- Thêm vào bên dưới nút Upload trong card chính -->
<div class="transcribe-controls" id="transcribeControls" style="display: none; margin-top: 20px;">
    <div class="model-select-group">
        <label for="modelSelect"><b>Chọn kích cỡ mô hình Whisper:</b></label>
        <select id="modelSelect">
            <option value="base">Base (Rất nhanh, độ chính xác khá)</option>
            <option value="small" selected>Small (Khuyến nghị: Cân bằng tốt)</option>
            <option value="medium">Medium (Chính xác cao, chạy chậm hơn)</option>
        </select>
    </div>
    <button id="transcribeBtn" class="action-btn" style="background-color: #059669; margin-top: 10px;">
        📝 Bắt đầu chuyển thành văn bản (Transcribe)
    </button>
</div>

<!-- Khu vực hiển thị kịch bản cuộc họp (Transcript) -->
<div id="transcriptSection" class="transcript-section" style="display: none;">
    <div class="section-header">
        <h3>📜 Kịch bản cuộc họp (Transcript)</h3>
        <span id="audioStats" class="stats-badge"></span>
    </div>
    
    <div id="transcriptList" class="transcript-list">
        <!-- Danh sách câu nói sẽ được JS chèn vào đây -->
    </div>
</div>
```

#### 2. Thêm CSS vào `frontend/style.css`:
```css
.model-select-group {
    display: flex;
    flex-direction: column;
    gap: 6px;
}

.model-select-group select {
    padding: 8px 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    font-size: 0.95rem;
}

.transcript-section {
    margin-top: 30px;
    background: #ffffff;
    border-radius: 12px;
    padding: 24px;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    border-bottom: 2px solid var(--border);
    padding-bottom: 8px;
}

.stats-badge {
    background: #e0f2fe;
    color: #0284c7;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 0.85rem;
    font-weight: 600;
}

.transcript-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
    max-height: 450px;
    overflow-y: auto;
}

.transcript-item {
    display: flex;
    gap: 12px;
    padding: 10px 14px;
    background: #f8fafc;
    border-radius: 8px;
    border-left: 4px solid var(--primary);
    transition: background 0.2s;
}

.transcript-item:hover {
    background: #f1f5f9;
}

.timestamp {
    color: #6366f1;
    font-weight: 600;
    font-size: 0.85rem;
    min-width: 95px;
    user-select: none;
}

.segment-text {
    color: var(--text-main);
    line-height: 1.5;
    font-size: 0.95rem;
}
```

#### 3. Bổ sung logic vào `frontend/app.js`:
```javascript
// Bổ sung các biến DOM mới
const transcribeControls = document.getElementById('transcribeControls');
const modelSelect = document.getElementById('modelSelect');
const transcribeBtn = document.getElementById('transcribeBtn');
const transcriptSection = document.getElementById('transcriptSection');
const transcriptList = document.getElementById('transcriptList');
const audioStats = document.getElementById('audioStats');

let uploadedFileName = null;

// Hàm định dạng số giây thành chuỗi mm:ss
function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// Trong hàm xử lý sau khi Upload thành công:
// (Sau khi upload xong và nhận kết quả data.status === 'success')
// Lưu lại tên file đã upload và hiện khu vực nút Transcribe:
function onUploadSuccess(filename) {
    uploadedFileName = filename;
    transcribeControls.style.display = 'block';
}

// Bắt sự kiện bấm nút "Bắt đầu chuyển thành văn bản"
transcribeBtn.addEventListener('click', async () => {
    if (!uploadedFileName) {
        showStatus('Chưa có file âm thanh nào được upload!', 'error');
        return;
    }

    const selectedModel = modelSelect.value;
    transcribeBtn.disabled = true;
    showStatus(`Đang chạy mô hình Whisper (${selectedModel}). Quá trình này có thể mất từ vài chục giây đến 1-2 phút...`, 'info');

    try {
        const response = await fetch('http://127.0.0.1:8000/api/transcribe', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: uploadedFileName,
                model_size: selectedModel
            })
        });

        const resData = await response.json();

        if (!response.ok) {
            throw new Error(resData.detail || 'Lỗi khi nhận diện giọng nói');
        }

        const data = resData.data;
        showStatus('Chuyển đổi âm thanh thành văn bản thành công!', 'success');

        // Hiển thị thông số
        audioStats.textContent = `Thời lượng: ${formatTime(data.duration)} | Tổng số đoạn: ${data.segments.length}`;

        // Xóa danh sách cũ và render từng câu nói
        transcriptList.innerHTML = '';
        data.segments.forEach((seg) => {
            const item = document.createElement('div');
            item.className = 'transcript-item';
            item.innerHTML = `
                <span class="timestamp">[${formatTime(seg.start)} - ${formatTime(seg.end)}]</span>
                <span class="segment-text">${seg.text}</span>
            `;
            transcriptList.appendChild(item);
        });

        transcriptSection.style.display = 'block';

    } catch (err) {
        showStatus(`Thất bại: ${err.message}`, 'error');
    } finally {
        transcribeBtn.disabled = false;
    }
});
```

---

## PHẦN 6: BẢNG SO SÁNH THỰC NGHIỆM CÁC CỠ MODEL WHISPER

Đây là phần kiến thức quan trọng để bạn ghi vào **Báo cáo đồ án môn học** (CLO3, CLO4):

| Kích cỡ Model | Số tham số | Yêu cầu VRAM / RAM | Tốc độ tương đối (trên CPU) | Chất lượng tiếng Việt | Đánh giá phù hợp |
|---|---|---|---|---|---|
| **`tiny`** | 39 triệu | ~1 GB | Cực nhanh (gần thời gian thực) | Thấp, dễ sai dấu tiếng Việt | Chỉ để test code |
| **`base`** | 74 triệu | ~1.5 GB | Rất nhanh | Khá, thỉnh thoảng nhầm từ đồng âm | Thử nghiệm nhanh |
| **`small`** *(Khuyến nghị)* | 244 triệu | ~2.5 GB | Vừa phải (~15s cho 1 phút audio) | **Rất tốt, chuẩn dấu câu và ngữ nghĩa** | **Tốt nhất cho đồ án** |
| **`medium`** | 769 triệu | ~5 GB | Chậm (~45s cho 1 phút audio) | Tuyệt vời, phân biệt tốt từ chuyên ngành | Cần máy có RAM/GPU mạnh |
| **`large-v3`** | 1550 triệu | ~10 GB | Rất chậm trên CPU | Tốt nhất | Chỉ dùng khi có GPU xịn trên Colab/Kaggle |

---

## PHẦN 7: BẢNG TỔNG HỢP LỖI THƯỜNG GẶP & CÁCH KHẮC PHỤC (TROUBLESHOOTING)

| Lỗi gặp phải | Nguyên nhân | Cách khắc phục |
|---|---|---|
| `Could not locate zlibwapi.dll` hoặc lỗi CUDA trên Windows | Máy cài PyTorch bản GPU nhưng thiếu file thư viện CUDA/cuDNN của NVIDIA | Chuyển sang chạy CPU bằng cách đặt `device="cpu", compute_type="int8"` trong code khởi tạo `WhisperModel`. |
| Whisper lặp đi lặp lại 1 câu vô tận ("hallucination") | File âm thanh có khoảng lặng (silence) quá dài khiến bộ giải mã bị kẹt vòng lặp | Bật tùy chọn `vad_filter=True` và `vad_parameters=dict(min_silence_duration_ms=500)` trong lệnh transcribe. |
| Kết quả ra tiếng Anh thay vì tiếng Việt | Mô hình đoán nhầm ngôn ngữ do vài giây đầu âm thanh bị ồn hoặc im lặng | Truyền tường minh tham số `language="vi"` khi gọi `model.transcribe(...)`. |
| Request bị timeout trên trình duyệt khi xử lý file họp dài (5-10 phút) | FastAPI xử lý đồng bộ làm giữ kết nối quá lâu | Với Tuần 2 test file ngắn (30s - 2 phút). Ở Tuần 7 ta sẽ chuyển sang cơ chế bất đồng bộ `BackgroundTasks` hoặc polling job ID. |
| Lỗi tràn RAM khi tải model `medium` hoặc `large` | RAM máy tính không đủ tải trọng số mô hình | Sử dụng mô hình `small` kết hợp kiểu dữ liệu `int8`. |

---

## TỔNG KẾT TUẦN 2 & BƯỚC ĐỆM CHO TUẦN 3

Sau khi hoàn thành Tuần 2:
- Bạn đã có một ASR Engine hoạt động chuẩn xác, biến giọng nói tiếng Việt thành mảng dữ liệu có mốc thời gian rõ ràng.
- Giao diện người dùng đã có thể nghe và nhìn thấy kịch bản cuộc họp.

**Sang Tuần 3 (Phân biệt người nói - Speaker Diarization):**  
Hiện tại văn bản mới chỉ là:  
`[00:15 - 00:45] Tuần sau mình cần nộp báo cáo...`  
Ở Tuần 3, chúng ta sẽ đưa mô hình **`pyannote.audio`** vào để biết chính xác đoạn này là **Ai đang nói**:  
`[00:15 - 00:45] Người nói A: Tuần sau mình cần nộp báo cáo...`
