"""
Service xử lý âm thanh: chuẩn hóa 16kHz Mono bằng FFmpeg, trích xuất thời lượng.
"""
from backend.pipeline.audio_utils import (
    convert_to_wav_16k_mono,
    get_audio_duration,
    get_audio_info,
    check_ffmpeg_installed
)

__all__ = [
    "convert_to_wav_16k_mono",
    "get_audio_duration",
    "get_audio_info",
    "check_ffmpeg_installed"
]

