import time
from backend.pipeline.stt import transcribe
from backend.pipeline.diarization import diarize
from backend.pipeline.aligner import align_segments_with_speakers

audio_file = "samples/cuoc_goi_cong_viec_mau.mp3"
print(f"=== BẮT ĐẦU TEST BÓC BĂNG & TÁCH NGƯỜI NÓI: {audio_file} ===")

t0 = time.time()
print("1. Đang bóc băng bằng Faster-Whisper...")
stt = transcribe(audio_file)
t_stt = time.time() - t0
print(f"✓ Bóc băng xong trong {t_stt:.2f}s! Tìm thấy {len(stt['segments'])} câu thoại.")

t1 = time.time()
print("2. Đang phân đoạn người nói bằng Pyannote...")
diar = diarize(audio_file)
t_diar = time.time() - t1
print(f"✓ Phân đoạn người nói xong trong {t_diar:.2f}s! Nhận diện {diar['num_speakers']} người nói: {diar['speakers']}")

print("3. Đang căn chỉnh Alignment (Maximum Overlap)...")
aligned = align_segments_with_speakers(stt['segments'], diar['turns'])

print("\n--- KẾT QUẢ KỊCH BẢN ĐỐI THOẠI ---")
for seg in aligned:
    print(f"[{seg['start']:.1f}s - {seg['end']:.1f}s] {seg['speaker']}: {seg['text']}")

print(f"\nTổng thời gian xử lý: {t_stt + t_diar:.2f}s (rất nhanh!)")

