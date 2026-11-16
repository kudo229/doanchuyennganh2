import os
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Optional, Union, Dict, Any


def check_ffmpeg_installed() -> bool:
    """
    Kiểm tra xem ffmpeg đã có trong PATH hay chưa.
    """
    return shutil.which("ffmpeg") is not None


def convert_to_wav_16k_mono(
    input_path: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
    overwrite: bool = True
) -> Path:
    """
    Chuẩn hóa file âm thanh bất kỳ (.mp3, .wav, .m4a, .aac, .flac, v.v.)
    về định dạng chuẩn quốc tế cho mô hình AI:
    - Định dạng: WAV (RIFF header)
    - Tần số lấy mẫu (Sample Rate): 16,000 Hz (16kHz)
    - Số kênh (Channels): 1 (Mono)
    - Bộ giải mã (Codec): pcm_s16le (16-bit Little-Endian PCM)

    Parameters
    ----------
    input_path : str | Path
        Đường dẫn file âm thanh đầu vào.
    output_path : str | Path, optional
        Đường dẫn file WAV đầu ra. Nếu None, tự động lưu cùng thư mục với hậu tố '_16k.wav'.
    overwrite : bool, default True
        Có ghi đè nếu file WAV đích đã tồn tại hay không.

    Returns
    -------
    Path
        Đường dẫn tuyệt đối đến file WAV 16kHz Mono đã chuẩn hóa.
    """
    in_file = Path(input_path).resolve()
    if not in_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file âm thanh đầu vào: {in_file}")

    if not check_ffmpeg_installed():
        raise RuntimeError(
            "Không tìm thấy 'ffmpeg' trong hệ thống (PATH). "
            "Vui lòng cài đặt FFmpeg để tiếp tục xử lý âm thanh."
        )

    # Nếu không chỉ định output_path, tạo cùng thư mục với hậu tố _16k.wav
    if output_path is None:
        out_file = in_file.parent / f"{in_file.stem}_16k.wav"
    else:
        out_file = Path(output_path).resolve()

    # Đảm bảo thư mục cha của output tồn tại
    out_file.parent.mkdir(parents=True, exist_ok=True)

    # Nếu file đã tồn tại và không muốn ghi đè
    if out_file.exists() and not overwrite:
        return out_file

    # Cấu hình lệnh FFmpeg:
    # -y: Ghi đè file nếu đã tồn tại
    # -i: File đầu vào
    # -vn: Bỏ qua phần video (nếu file là mp4 chứa audio)
    # -acodec pcm_s16le: Chuẩn mã hóa âm thanh 16-bit PCM không nén
    # -ar 16000: Tần số lấy mẫu chính xác 16,000 Hz
    # -ac 1: Trộn về 1 kênh âm thanh (Mono)
    cmd = [
        "ffmpeg",
        "-y" if overwrite else "-n",
        "-i", str(in_file),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(out_file)
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Lỗi khi thực thi FFmpeg (mã thoát: {result.returncode}):\n{result.stderr}"
            )

        if not out_file.exists() or out_file.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg chạy xong nhưng không tạo được file hợp lệ: {out_file}")

        return out_file

    except Exception as e:
        # Nếu có lỗi và file rỗng bị tạo ra, dọn dẹp nó
        if out_file.exists() and out_file.stat().st_size == 0:
            try:
                out_file.unlink()
            except OSError:
                pass
        raise e


def get_audio_info(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Đọc thông số kỹ thuật của file âm thanh:
    - Duration (giây)
    - Sample rate (Hz)
    - Channels (1: Mono, 2: Stereo)
    - Bit depth (bits)
    - File size (MB)
    """
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {path}")

    file_size_mb = round(path.stat().st_size / (1024 * 1024), 2)

    # Nếu là file WAV, đọc siêu tốc bằng module chuẩn 'wave' của Python
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as wf:
                channels = wf.getnchannels()
                sample_rate = wf.getframerate()
                sample_width = wf.getsampwidth() # 2 bytes = 16-bit
                frames = wf.getnframes()
                duration = round(frames / float(sample_rate), 2) if sample_rate > 0 else 0.0

                return {
                    "format": "wav",
                    "channels": channels,
                    "channel_str": "Mono" if channels == 1 else ("Stereo" if channels == 2 else f"{channels} channels"),
                    "sample_rate": sample_rate,
                    "bit_depth": sample_width * 8,
                    "duration_seconds": duration,
                    "size_mb": file_size_mb,
                    "is_16k_mono": (sample_rate == 16000 and channels == 1)
                }
        except Exception:
            pass

    # Fallback cho MP3, M4A hoặc file WAV đặc biệt: sử dụng ffprobe
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "stream=channels,sample_rate,duration",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path)
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        
        # ffprobe output
        channels = 1
        sample_rate = 16000
        duration = 0.0
        
        for val in lines:
            try:
                num = float(val)
                if num.is_integer() and int(num) in (1, 2, 6, 8):
                    channels = int(num)
                elif num >= 8000:
                    sample_rate = int(num)
                else:
                    duration = round(num, 2)
            except ValueError:
                continue

        return {
            "format": path.suffix.lower().lstrip("."),
            "channels": channels,
            "channel_str": "Mono" if channels == 1 else "Stereo",
            "sample_rate": sample_rate,
            "duration_seconds": duration,
            "size_mb": file_size_mb,
            "is_16k_mono": (sample_rate == 16000 and channels == 1)
        }
    except Exception as e:
        return {
            "format": path.suffix.lower().lstrip("."),
            "duration_seconds": 0.0,
            "size_mb": file_size_mb,
            "error": str(e)
        }


def get_audio_duration(file_path: Union[str, Path]) -> float:
    """
    Lấy thời lượng âm thanh (tính bằng giây).
    """
    info = get_audio_info(file_path)
    return info.get("duration_seconds", 0.0)

