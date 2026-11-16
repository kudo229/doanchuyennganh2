import os
import sys
import asyncio
import subprocess
from pathlib import Path
import edge_tts

# Kịch bản cuộc gọi công việc mới: Chiến dịch Marketing & Nâng cấp Hệ thống Website
# Hai nhân vật: Anh Phong (Quản lý) và Thảo (Nhân viên), đề cập đến Nam và Hải
DIALOGUE = [
    {
        "speaker": "Phong (Trưởng phòng)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "A lô, chào Thảo. Anh Phong đây. Chiến dịch ra mắt sản phẩm mới tiến độ thế nào rồi em?"
    },
    {
        "speaker": "Thảo (Chuyên viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ em chào anh Phong. Em vừa hoàn thành khảo sát ý kiến khách hàng và báo cáo số liệu ban đầu rồi ạ."
    },
    {
        "speaker": "Phong (Trưởng phòng)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "Tốt lắm. Vậy tuần tới, em phụ trách hoàn thiện kịch bản quảng cáo và gửi trước thứ Tư tuần sau nhé."
    },
    {
        "speaker": "Thảo (Chuyên viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ vâng anh, em sẽ làm phần kịch bản chi tiết và nộp trước 16 giờ chiều thứ Tư tuần sau ạ."
    },
    {
        "speaker": "Phong (Trưởng phòng)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "Còn phần cấu hình máy chủ dữ liệu website, anh sẽ giao cho Nam chịu trách nhiệm và hoàn thành trước ngày 22 tháng 11."
    },
    {
        "speaker": "Thảo (Chuyên viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ em hiểu rồi, lát nữa em sẽ nhắc Hải làm phần banner hình ảnh truyền thông và nộp trước ngày mai."
    },
    {
        "speaker": "Phong (Trưởng phòng)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "Tuyệt vời, cảm ơn em nhiều nhé. Chúc em một ngày làm việc vui vẻ."
    },
    {
        "speaker": "Thảo (Chuyên viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ em cảm ơn anh Phong. Em chào anh ạ!"
    }
]


async def generate_phone_call():
    output_dir = Path("samples").resolve()
    temp_dir = output_dir / "temp_call2"
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    final_clean = output_dir / "cuoc_goi_marketing_phong_thao.mp3"
    final_telephony = output_dir / "cuoc_goi_marketing_phong_thao_telephony.mp3"
    final_wav_16k = output_dir / "cuoc_goi_marketing_phong_thao_16k.wav"

    print(f"-> Bắt đầu tổng hợp Cuộc gọi Marketing (Phong & Thảo) vào: {output_dir}")

    # 1. Tạo file khoảng lặng (0.5 giây) giữa các lượt nói
    silence_file = temp_dir / "silence.mp3"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
        "-t", "0.5", "-q:a", "9", "-acodec", "libmp3lame", str(silence_file)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    segment_files = []

    for idx, turn in enumerate(DIALOGUE):
        turn_file = temp_dir / f"turn_{idx:02d}.mp3"
        print(f"[{idx+1}/{len(DIALOGUE)}] Đang sinh giọng AI: {turn['speaker']} ({turn['voice']})")
        for attempt in range(3):
            try:
                communicate = edge_tts.Communicate(turn["text"], turn["voice"])
                await communicate.save(str(turn_file))
                break
            except Exception as e:
                print(f"   Thử lại lần {attempt+1} do lỗi: {e}")
                await asyncio.sleep(1.5)
        segment_files.append(turn_file)

    # 2. Tạo danh sách file để ghép nối bằng FFmpeg concat
    concat_list_file = temp_dir / "concat_list.txt"
    with open(concat_list_file, "w", encoding="utf-8") as f:
        for idx, seg in enumerate(segment_files):
            clean_path = str(seg).replace("\\", "/")
            f.write(f"file '{clean_path}'\n")
            if idx < len(segment_files) - 1:
                clean_silence = str(silence_file).replace("\\", "/")
                f.write(f"file '{clean_silence}'\n")

    # 3. Ghép nối thành file MP3 hoàn chỉnh
    print("-> Đang ghép nối các đoạn đàm thoại...")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list_file),
        "-c", "copy",
        str(final_clean)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"✓ Đã tạo file MP3 chất lượng cao: {final_clean}")

    # 4. Xuất file WAV 16kHz Mono chuẩn cho Whisper & Diarization
    print("-> Đang chuyển đổi sang định dạng chuẩn 16kHz mono WAV...")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(final_clean),
        "-ar", "16000", "-ac", "1",
        str(final_wav_16k)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"✓ Đã tạo file 16kHz WAV: {final_wav_16k}")

    # 5. Tạo thêm phiên bản âm thanh điện thoại thực tế (Telephony Bandpass filter 300Hz-3400Hz)
    print("-> Đang tạo phiên bản âm thanh điện thoại thực tế (Telephony filter)...")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(final_clean),
        "-af", "highpass=f=300,lowpass=f=3400,volume=1.2",
        "-b:a", "64k",
        str(final_telephony)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"✓ Đã tạo file Telephony MP3: {final_telephony}")

    # Dọn dẹp thư mục tạm
    try:
        import shutil
        shutil.rmtree(temp_dir)
    except Exception:
        pass

    print("\n============================================================")
    print("🎉 HOÀN THÀNH TẠO BỘ DỮ LIỆU CUỘC GỌI MẪU MỚI!")
    print(f"1. File sạch (High Quality):  {final_clean}")
    print(f"2. File thoại điện thoại:     {final_telephony}")
    print(f"3. File WAV 16kHz tiêu chuẩn: {final_wav_16k}")
    print("============================================================")


if __name__ == "__main__":
    asyncio.run(generate_phone_call())

