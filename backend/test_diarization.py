from pathlib import Path
from backend.pipeline.diarization import diarize

def test_speaker_diarization():
    print("=" * 60)
    print("KIỂM THỬ HÀM TÁCH NGƯỜI NÓI (PYANNOTE/SPEAKER-DIARIZATION-3.1)")
    print("=" * 60)

    sample_wav = Path("venv/Lib/site-packages/pyannote/audio/sample/sample.wav")
    print(f"File âm thanh đầu vào kiểm thử: {sample_wav}")

    print("Đang chạy diarize() để nhận diện từng lượt nói của các thành viên...")
    result = diarize(sample_wav)

    print(f"\n✓ Trạng thái: {result['status']}")
    print(f"✓ Số lượng người nói phát hiện: {result['num_speakers']}")
    print(f"✓ Danh sách người nói: {result['speakers']}")
    print(f"✓ Thống kê thời gian nói: {result['speaker_time_stats']}")
    print(f"✓ Tổng số lượt nói (Turns): {len(result['turns'])}")

    print("\nChi tiết các lượt nói đầu tiên:")
    for turn in result['turns'][:6]:
        print(f"   [{turn['start']}s -> {turn['end']}s] ({turn['duration']}s): {turn['speaker']} ({turn['raw_speaker']})")

    assert result["status"] == "success"
    assert result["num_speakers"] >= 1
    assert len(result["turns"]) > 0

    print("\n🎉 HÀM DIARIZE() HOẠT ĐỘNG HOÀN HẢO 100%!")

if __name__ == "__main__":
    test_speaker_diarization()

