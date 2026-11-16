import os
from pathlib import Path
from backend.pipeline.audio_utils import (
    convert_to_wav_16k_mono,
    get_audio_info,
    get_audio_duration,
    check_ffmpeg_installed
)

def test_audio_normalization():
    print("=" * 60)
    print("KIỂM THỬ MODULE CHUẨN HÓA ÂM THANH (FFMPEG -> 16kHz MONO WAV)")
    print("=" * 60)

    # 1. Kiểm tra FFmpeg có sẵn trong hệ thống
    ffmpeg_ok = check_ffmpeg_installed()
    print(f"1. Trạng thái FFmpeg trong PATH: {'✓ Sẵn sàng' if ffmpeg_ok else '❌ Chưa có'}")
    assert ffmpeg_ok, "FFmpeg phải được cài đặt và có trong PATH!"

    # 2. Tìm file âm thanh mẫu
    sample_mp3 = Path("backend/storage/kudo/Until You.mp3")
    
    if not sample_mp3.exists():
        # Nếu không có, tìm bất kỳ file mp3/wav nào khác
        found_files = list(Path("backend/storage").glob("**/*.mp3")) + list(Path("backend/storage").glob("**/*.wav"))
        if found_files:
            sample_mp3 = found_files[0]
        else:
            print("Tạo file âm thanh test 3 giây bằng FFmpeg...")
            sample_mp3 = Path("backend/storage/test_input.mp3")
            import subprocess
            subprocess.run([
                "ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=1000:duration=3",
                "-ar", "44100", "-ac", "2", str(sample_mp3)
            ], check=True, capture_output=True)

    print(f"\n2. File đầu vào mẫu: {sample_mp3}")
    orig_info = get_audio_info(sample_mp3)
    print(f"   - Định dạng: {orig_info.get('format')}")
    print(f"   - Tần số gốc: {orig_info.get('sample_rate')} Hz")
    print(f"   - Kênh gốc: {orig_info.get('channel_str')}")
    print(f"   - Thời lượng: {orig_info.get('duration_seconds')} giây")
    print(f"   - Dung lượng: {orig_info.get('size_mb')} MB")

    # 3. Thực hiện chuẩn hóa về 16kHz Mono WAV
    print("\n3. Đang chuyển đổi bằng convert_to_wav_16k_mono()...")
    wav_16k = convert_to_wav_16k_mono(sample_mp3)
    print(f"   ✓ File xuất ra: {wav_16k}")
    assert wav_16k.exists(), "File WAV xuất ra phải tồn tại!"
    assert wav_16k.stat().st_size > 0, "File WAV xuất ra không được rỗng!"

    # 4. Kiểm tra thông số kỹ thuật của file đã chuẩn hóa
    print("\n4. Kiểm tra thông số file sau khi chuẩn hóa:")
    norm_info = get_audio_info(wav_16k)
    print(f"   - Định dạng: {norm_info.get('format')} (16-bit PCM)")
    print(f"   - Tần số: {norm_info.get('sample_rate')} Hz (Yêu cầu: 16000)")
    print(f"   - Kênh: {norm_info.get('channel_str')} (Yêu cầu: Mono)")
    print(f"   - Thời lượng: {norm_info.get('duration_seconds')} giây")
    print(f"   - Chuẩn 16k Mono: {norm_info.get('is_16k_mono')}")

    assert norm_info["format"] == "wav", "Format phải là wav"
    assert norm_info["sample_rate"] == 16000, "Sample rate phải là 16,000 Hz"
    assert norm_info["channels"] == 1, "Channels phải là 1 (Mono)"
    assert norm_info["bit_depth"] == 16, "Bit depth phải là 16-bit"
    assert norm_info["is_16k_mono"] is True, "Cờ is_16k_mono phải là True"

    print("\n🎉 MODULE CHUẨN HÓA ÂM THANH HOẠT ĐỘNG HOÀN HẢO 100%!")

if __name__ == "__main__":
    test_audio_normalization()

