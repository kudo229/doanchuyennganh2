import os
import sys
import asyncio
import subprocess
from pathlib import Path
import edge_tts

# Kịch bản cuộc gọi điện thoại trao đổi công việc (2 người nói: Nam và Nữ)
DIALOGUE = [
    {
        "speaker": "Tuấn (Quản lý)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "A lô, chào Lan. Anh Tuấn đây. Dự án phần mềm tuần này tiến độ thế nào rồi em?"
    },
    {
        "speaker": "Lan (Nhân viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ em chào anh Tuấn. Em vừa hoàn thành bản thiết kế giao diện người dùng cho khách hàng rồi ạ."
    },
    {
        "speaker": "Tuấn (Quản lý)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "Rất tốt. Vậy ngày mai, thứ Sáu ngày 15 tháng 11, em phụ trách gửi báo cáo tài chính và tiến độ cho ban giám đốc nhé."
    },
    {
        "speaker": "Lan (Nhân viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ vâng anh, em sẽ tổng hợp toàn bộ số liệu và gửi trước 17 giờ chiều mai ạ."
    },
    {
        "speaker": "Tuấn (Quản lý)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "Còn phần kiểm thử bảo mật và API hệ thống, anh sẽ giao cho Hoàng hoàn thành trước ngày 20 tháng 11."
    },
    {
        "speaker": "Lan (Nhân viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ em hiểu rồi, em sẽ nhắc Hoàng chuẩn bị kịch bản kiểm thử ngay trong ngày hôm nay."
    },
    {
        "speaker": "Tuấn (Quản lý)",
        "voice": "vi-VN-NamMinhNeural",
        "text": "Được rồi, cảm ơn em nhiều nhé. Chúc em một ngày làm việc hiệu quả."
    },
    {
        "speaker": "Lan (Nhân viên)",
        "voice": "vi-VN-HoaiMyNeural",
        "text": "Dạ em cảm ơn anh Tuấn. Em chào anh ạ!"
    }
]


async def generate_phone_call():
    output_dir = Path("samples").resolve()
    temp_dir = output_dir / "temp"
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    final_output = output_dir / "cuoc_goi_cong_viec_mau.mp3"
    print(f"-> Đang tổng hợp cuộc gọi thoại mẫu vào thư mục: {output_dir}")

    # Tạo file khoảng lặng ngắn (0.6 giây) giữa các lượt nói
    silence_file = temp_dir / "silence.mp3"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
        "-t", "0.6", "-q:a", "9", "-acodec", "libmp3lame", str(silence_file)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    segment_files = []

    for idx, turn in enumerate(DIALOGUE):
        turn_file = temp_dir / f"turn_{idx:02d}.mp3"
        print(f"[{idx+1}/{len(DIALOGUE)}] Đang sinh giọng: {turn['speaker']} ({turn['voice']})")
        for attempt in range(3):
            try:
                communicate = edge_tts.Communicate(turn["text"], turn["voice"])
                await communicate.save(str(turn_file))
                break
            except Exception as e:
                print(f"   Thử lại lần {attempt+1} do lỗi: {e}")
                await asyncio.sleep(1.5)
        segment_files.append(turn_file)

    # Tạo danh sách file để ghép nối bằng FFmpeg concat
    concat_list_file = temp_dir / "concat_list.txt"
    with open(concat_list_file, "w", encoding="utf-8") as f:
        for idx, seg in enumerate(segment_files):
            clean_path = str(seg).replace("\\", "/")
            f.write(f"file '{clean_path}'\n")
            if idx < len(segment_files) - 1:
                clean_silence = str(silence_file).replace("\\", "/")
                f.write(f"file '{clean_silence}'\n")

    # Ghép nối bằng ffmpeg
    print("-> Đang ghép nối các đoạn đàm thoại...")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list_file),
        "-c", "copy",
        str(final_output)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    print(f"✓ Đã tạo thành công file ghi âm cuộc gọi mẫu:")
    print(f"   Đường dẫn: {final_output}")
    print(f"   Dung lượng: {final_output.stat().st_size / 1024:.1f} KB")

    # Dọn dẹp file tạm
    for f in temp_dir.glob("*"):
        try:
            f.unlink()
        except Exception:
            pass
    try:
        temp_dir.rmdir()
    except Exception:
        pass


if __name__ == "__main__":
    asyncio.run(generate_phone_call())
