from pathlib import Path
from backend.pipeline.stt import transcribe

def test_transcribe():
    print("=" * 60)
    print("KIỂM THỬ HÀM BÓC BĂNG TRANSCRIBE() (FASTER-WHISPER SMALL INT8)")
    print("=" * 60)

    # 1. Tìm file âm thanh mẫu
    sample_wav = Path("venv/Lib/site-packages/pyannote/audio/sample/sample.wav")
    if not sample_wav.exists():
        sample_wav = Path("backend/storage/kudo/Until You.mp3")

    print(f"File đầu vào kiểm thử: {sample_wav}")

    # 2. Gọi hàm transcribe() với bản small, int8 chạy trên CPU
    print("Đang bóc băng bằng faster-whisper (model='small', device='cpu', compute_type='int8')...")
    result = transcribe(
        audio_path=sample_wav,
        model_size="small",
        device="cpu",
        compute_type="int8"
    )

    print(f"\n✓ Trạng thái: {result['status']}")
    print(f"✓ Ngôn ngữ phát hiện: {result['language']} (Độ tin cậy: {result['language_probability']})")
    print(f"✓ Tổng thời lượng: {result['duration']} giây")
    print(f"✓ Toàn bộ văn bản:\n\"{result['full_text']}\"")
    print(f"\n✓ Số đoạn câu thoại (Segments): {len(result['segments'])}")

    for seg in result['segments'][:3]:
        print(f"   [{seg['start']}s -> {seg['end']}s]: \"{seg['text']}\" (Số từ: {len(seg['words'])})")

    assert result["status"] == "success"
    assert len(result["segments"]) > 0
    assert len(result["full_text"]) > 0

    print("\n🎉 HÀM TRANSCRIBE() HOẠT ĐỘNG HOÀN HẢO 100%!")

if __name__ == "__main__":
    test_transcribe()

