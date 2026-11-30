import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
try:
    import torch
    # Tương thích PyTorch 2.6+: PyTorch 2.6 mặc định weights_only=True làm gián đoạn nạp checkpoint của Pyannote & Lightning Fabric
    _orig_torch_load = torch.load

    def _safe_torch_load(*args, **kwargs):
        if kwargs.get("weights_only") is None:
            kwargs["weights_only"] = False
        return _orig_torch_load(*args, **kwargs)

    torch.load = _safe_torch_load

    try:
        from torch.torch_version import TorchVersion
        if hasattr(torch.serialization, "add_safe_globals"):
            torch.serialization.add_safe_globals([TorchVersion])
    except Exception:
        pass

    from pyannote.audio import Pipeline
except ImportError:
    torch = None
    Pipeline = None

from backend.core.config import HF_TOKEN
from backend.pipeline.audio_utils import convert_to_wav_16k_mono, get_audio_info

# Bộ nhớ đệm lưu pipeline đã nạp để tối ưu tài nguyên
_cached_diarization_pipeline = None


def get_diarization_pipeline(
    token: Optional[str] = None,
    device: Optional[str] = None
) -> Pipeline:
    """
    Khởi tạo hoặc tái sử dụng Pyannote Diarization Pipeline (Singleton Pattern).
    Mô hình: pyannote/speaker-diarization-3.1
    """
    global _cached_diarization_pipeline

    if Pipeline is None:
        raise RuntimeError("Thư viện 'pyannote.audio' chưa được cài đặt trong môi trường Python này.")

    if _cached_diarization_pipeline is not None:
        return _cached_diarization_pipeline

    local_dir = Path(__file__).resolve().parents[2] / "models" / "pyannote"
    local_config = local_dir / "speaker-diarization-3.1" / "config.yaml"
    if local_config.is_file():
        import yaml
        from pyannote.audio.pipelines import SpeakerDiarization
        config = yaml.safe_load(local_config.read_text(encoding="utf-8"))
        params = dict(config["pipeline"]["params"])
        for key, name in (("segmentation", "segmentation-3.0"),
                          ("embedding", "wespeaker-voxceleb-resnet34-LM")):
            checkpoint = local_dir / name / "pytorch_model.bin"
            if not checkpoint.is_file():
                raise FileNotFoundError(f"Thiếu trọng số model local: {checkpoint}")
            params[key] = str(checkpoint)
        print("-> Đang nạp Pyannote từ models/pyannote trên máy...")
        # Explicitly allow only the metadata classes in these Pyannote checkpoints.
        from torch.torch_version import TorchVersion
        from pyannote.audio.core.task import Specifications, Problem, Resolution
        with torch.serialization.safe_globals([TorchVersion, Specifications, Problem, Resolution]):
            pipeline = SpeakerDiarization(**params)
        pipeline.instantiate(config["params"])
    else:
        auth_token = token or HF_TOKEN
        if not auth_token:
            raise ValueError("Thiếu model local và HF_TOKEN để tải Pyannote.")
        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1", use_auth_token=auth_token.strip()
        )
        if pipeline is None:
            raise RuntimeError("Không nạp được Pyannote; kiểm tra quyền tải model.")

    # Chọn thiết bị chạy (Ưu tiên GPU CUDA nếu có, fallback an toàn về CPU)
    if device in (None, "auto"):
        selected_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    elif str(device).lower() == "cuda" and not torch.cuda.is_available():
        print("⚠️ PyTorch hiện tại chưa cài CUDA, tự động phân bổ Pyannote chạy trên CPU...")
        selected_device = torch.device("cpu")
    else:
        selected_device = torch.device(device)

    print(f"✓ Gán Pyannote Pipeline vào thiết bị: {selected_device}")
    pipeline.to(selected_device)

    _cached_diarization_pipeline = pipeline
    return _cached_diarization_pipeline


def format_speaker_label(raw_speaker: str, speaker_mapping: Dict[str, str]) -> str:
    """
    Chuyển đổi nhãn SPEAKER_00, SPEAKER_01 thành 'Người nói A', 'Người nói B'...
    """
    if raw_speaker not in speaker_mapping:
        index = len(speaker_mapping)
        # Bảng chữ cái A, B, C, D...
        letter = chr(65 + index) if index < 26 else str(index + 1)
        speaker_mapping[raw_speaker] = f"Người nói {letter}"
    return speaker_mapping[raw_speaker]


def diarize(
    audio_path: Union[str, Path],
    token: Optional[str] = None,
    num_speakers: Optional[int] = None,
    min_speakers: Optional[int] = None,
    max_speakers: Optional[int] = None,
    device: Optional[str] = None
) -> Dict[str, Any]:
    """
    Tách và nhận diện các đoạn giọng nói của từng người trong file âm thanh.

    Parameters
    ----------
    audio_path : str | Path
        Đường dẫn file âm thanh cuộc họp.
    token : str, optional
        Hugging Face Access Token. Mặc định lấy từ file .env.
    num_speakers : int, optional
        Số lượng người nói chính xác nếu biết trước (ví dụ: cuộc họp có 2 người).
    min_speakers : int, optional
        Số người nói tối thiểu.
    max_speakers : int, optional
        Số người nói tối đa.
    device : str, optional
        'cuda' hoặc 'cpu'.

    Returns
    -------
    dict
        {
            "status": "success",
            "num_speakers": int,
            "speakers": list,
            "turns": [
                {
                    "start": float,
                    "end": float,
                    "duration": float,
                    "speaker": str,      # 'Người nói A'
                    "raw_speaker": str  # 'SPEAKER_00'
                }
            ]
        }
    """
    input_file = Path(audio_path).resolve()
    if not input_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file âm thanh: {input_file}")

    # 1. Đảm bảo âm thanh chuẩn 16kHz Mono WAV (Yêu cầu bắt buộc của Pyannote)
    info = get_audio_info(input_file)
    if info.get("is_16k_mono") is True:
        wav_path = input_file
    else:
        wav_path = convert_to_wav_16k_mono(input_file)

    # 2. Lấy Pipeline từ cache
    pipeline = get_diarization_pipeline(token=token, device=device)

    # 3. Thiết lập các tham số số lượng người nói nếu có
    pipeline_params = {}
    if num_speakers is not None:
        pipeline_params["num_speakers"] = int(num_speakers)
    if min_speakers is not None:
        pipeline_params["min_speakers"] = int(min_speakers)
    if max_speakers is not None:
        pipeline_params["max_speakers"] = int(max_speakers)

    print(f"-> Đang thực thi tách người nói trên file: {wav_path.name}...")
    diarization_result = pipeline(str(wav_path), **pipeline_params)

    # 4. Trích xuất danh sách các lượt nói (Speaker Turns)
    turns = []
    speaker_mapping = {}
    speaker_total_time = {}

    for turn, _, speaker in diarization_result.itertracks(yield_label=True):
        friendly_label = format_speaker_label(speaker, speaker_mapping)
        turn_duration = round(turn.end - turn.start, 2)

        speaker_total_time[friendly_label] = (
            speaker_total_time.get(friendly_label, 0.0) + turn_duration
        )

        turns.append({
            "start": round(turn.start, 2),
            "end": round(turn.end, 2),
            "duration": turn_duration,
            "speaker": friendly_label,
            "raw_speaker": speaker
        })

    unique_speakers = list(speaker_mapping.values())

    return {
        "status": "success",
        "num_speakers": len(unique_speakers),
        "speakers": unique_speakers,
        "speaker_time_stats": {
            spk: round(sec, 2) for spk, sec in speaker_total_time.items()
        },
        "turns": turns
    }

