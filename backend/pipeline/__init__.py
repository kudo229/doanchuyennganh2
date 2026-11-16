"""
Module xử lý và chuẩn hóa âm thanh (Audio Pipeline) cho Meeting AI.
Chuẩn hóa mọi định dạng âm thanh (.mp3, .wav, .m4a, .aac, .flac)
về chuẩn 16kHz, Mono, 16-bit PCM WAV theo yêu cầu của Whisper và Pyannote.
"""
from .audio_utils import convert_to_wav_16k_mono, get_audio_duration, get_audio_info
from .stt import transcribe, get_whisper_model
from .diarization import diarize, get_diarization_pipeline
from .aligner import align_segments_with_speakers

__all__ = [
    "convert_to_wav_16k_mono",
    "get_audio_duration",
    "get_audio_info",
    "transcribe",
    "get_whisper_model",
    "diarize",
    "get_diarization_pipeline",
    "align_segments_with_speakers",
]

