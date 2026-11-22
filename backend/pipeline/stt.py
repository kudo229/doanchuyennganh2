import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

from backend.pipeline.audio_utils import convert_to_wav_16k_mono, get_audio_info

# Bộ nhớ đệm lưu mô hình đã tải để tránh phải tải lại nhiều lần
_model_cache: Dict[str, WhisperModel] = {}


def get_whisper_model(
    model_size: str = "small",
    device: str = "cpu",
    compute_type: str = "int8"
) -> WhisperModel:
    """
    Khởi tạo hoặc tái sử dụng mô hình faster-whisper (Singleton Pattern).
    - model_size: 'small' (cân bằng hoàn hảo giữa tốc độ và độ chính xác tiếng Việt).
    - device: 'cpu' (chạy mượt trên mọi máy tính theo đúng yêu cầu đồ án).
    - compute_type: 'int8' (lượng tử hóa 8-bit tiết kiệm RAM/CPU tối đa).
    """
    cache_key = f"{model_size}_{device}_{compute_type}"
    if WhisperModel is None:
        raise RuntimeError("Thư viện 'faster-whisper' chưa được cài đặt trong môi trường Python này.")
    
    if cache_key not in _model_cache:
        print(f"-> Đang khởi tạo WhisperModel (bản '{model_size}', thiết bị '{device}', kiểu '{compute_type}')...")
        _model_cache[cache_key] = WhisperModel(
            model_size_or_path=model_size,
            device=device,
            compute_type=compute_type
        )
        print(f"✓ Đã sẵn sàng WhisperModel: {cache_key}")
        
    return _model_cache[cache_key]


def transcribe(
    audio_path: Union[str, Path],
    model_size: str = "small",
    device: str = "cpu",
    compute_type: str = "int8",
    language: str = "vi",
    beam_size: int = 5,
    word_timestamps: bool = True,
    vad_filter: bool = True
) -> Dict[str, Any]:
    """
    Bóc băng lời nói từ file âm thanh sang văn bản:
    1. Tự động chuẩn hóa file về 16kHz Mono WAV nếu chưa đúng chuẩn.
    2. Chạy mô hình faster-whisper bóc băng tiếng Việt.
    3. Trả về danh sách câu thoại kèm mốc thời gian [start, end], mốc từng từ (words)
       để phục vụ thuật toán gán người nói (Alignment) và đồng bộ âm thanh.

    Parameters
    ----------
    audio_path : str | Path
        Đường dẫn file âm thanh cần bóc băng.
    model_size : str, default 'small'
    device : str, default 'cpu'
    compute_type : str, default 'int8'
    language : str, default 'vi' (Tiếng Việt)
    beam_size : int, default 5 (Tối ưu độ chính xác)
    word_timestamps : bool, default True (Cần thiết cho gán người nói ở Giai đoạn 2)
    vad_filter : bool, default True (Lọc khoảng lặng, tránh sinh từ ma)

    Returns
    -------
    dict
        {
            "status": "success",
            "language": "vi",
            "language_probability": float,
            "duration": float,
            "full_text": str,
            "segments": [
                {
                    "id": int,
                    "start": float,
                    "end": float,
                    "text": str,
                    "words": [{"word": str, "start": float, "end": float, "probability": float}]
                }
            ]
        }
    """
    input_file = Path(audio_path).resolve()
    if not input_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file âm thanh: {input_file}")

    # 1. Đảm bảo file âm thanh đạt chuẩn 16kHz Mono WAV
    info = get_audio_info(input_file)
    if info.get("is_16k_mono") is True:
        wav_path = input_file
    else:
        # Tự động chuẩn hóa về 16kHz mono
        wav_path = convert_to_wav_16k_mono(input_file)

    # 2. Lấy đối tượng mô hình Whisper (đã nạp sẵn trong RAM)
    model = get_whisper_model(
        model_size=model_size,
        device=device,
        compute_type=compute_type
    )

    # 3. Thực thi bóc băng
    segments_generator, transcription_info = model.transcribe(
        audio=str(wav_path),
        language=language,
        beam_size=beam_size,
        word_timestamps=word_timestamps,
        vad_filter=vad_filter,
        vad_parameters=dict(min_silence_duration_ms=500)
    )

    # 4. Gom các đoạn hội thoại có mốc thời gian chi tiết
    segments_list = []
    full_text_parts = []

    for i, seg in enumerate(segments_generator):
        seg_text = seg.text.strip()
        if not seg_text:
            continue

        full_text_parts.append(seg_text)

        words_data = []
        if word_timestamps and seg.words:
            for w in seg.words:
                words_data.append({
                    "word": w.word.strip(),
                    "start": round(w.start, 2),
                    "end": round(w.end, 2),
                    "probability": round(w.probability, 2)
                })

        segments_list.append({
            "id": i + 1,
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg_text,
            "words": words_data
        })

    return {
        "status": "success",
        "language": transcription_info.language,
        "language_probability": round(transcription_info.language_probability, 2),
        "duration": round(transcription_info.duration, 2),
        "full_text": " ".join(full_text_parts),
        "segments": segments_list
    }

