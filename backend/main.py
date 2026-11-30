# Windows pipes/consoles may otherwise use a legacy code page for logs.
import os
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="backslashreplace")

# Tự động nạp NVIDIA CUDA DLL (cuBLAS, cuDNN) cho GPU trên Windows
_venv_nvidia = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
if _venv_nvidia.exists():
    for _sub in ("cublas", "cudnn", "cuda_nvrtc"):
        _bin = _venv_nvidia / _sub / "bin"
        if _bin.exists():
            os.environ["PATH"] = str(_bin) + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(_bin))
                except Exception:
                    pass

try:
    import torch
    # Tương thích PyTorch 2.6+: Cho phép Pyannote và các mô hình AI nạp checkpoint pickle an toàn
    _orig_torch_load = torch.load

    def _safe_torch_load(*args, **kwargs):
        if kwargs.get("weights_only") is None:
            kwargs["weights_only"] = False
        return _orig_torch_load(*args, **kwargs)

    torch.load = _safe_torch_load
except ImportError:
    pass

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.core.config import STORAGE_DIR
from backend.controllers import auth_router, admin_router, meeting_router

# 1. Khởi tạo FastAPI App
app = FastAPI(
    title="Meeting AI API",
    description="Backend API phục vụ tự động chuyển đổi âm thanh cuộc họp sang biên bản & Quản lý người dùng (Kiến trúc MVC)",
    version="1.2.0"
)

# 2. Cấu hình CORS (Cho phép Frontend kết nối)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Phục vụ phát file âm thanh trực tiếp cho trình duyệt
app.mount("/api/storage", StaticFiles(directory=str(STORAGE_DIR)), name="storage")

# 4. Đăng ký các Controllers (Routers)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(meeting_router)
from backend.controllers import chat_router
app.include_router(chat_router)
from backend.controllers.processing_controller import router as processing_router
app.include_router(processing_router)

# 5. API Healthcheck Endpoint
@app.get("/api/health", summary="Health Check API")
def read_root():
    return {
        "status": "success",
        "message": "Chào mừng bạn đến với Meeting AI API (Kiến trúc MVC)!",
        "version": "1.2.0"
    }

# 6. Phục vụ toàn bộ giao diện Frontend tĩnh (HTML/CSS/JS)
from pathlib import Path
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
