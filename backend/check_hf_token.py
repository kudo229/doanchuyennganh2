import os
import sys
from dotenv import load_dotenv
from huggingface_hub import HfApi
from huggingface_hub.errors import GatedRepoError, RepositoryNotFoundError

# Load .env file
load_dotenv()

def verify_token():
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN")
    
    if not token or token.strip() == "" or "your_token" in token.lower():
        print("❌ Chưa tìm thấy HF_TOKEN trong file .env!")
        print("👉 Vui lòng thêm dòng: HF_TOKEN=hf_... vào file .env")
        return False

    token = token.strip()
    api = HfApi(token=token)

    print("=" * 60)
    print("KIỂM TRA HUGGING FACE TOKEN CHO PYANNOTE")
    print("=" * 60)

    # 1. Kiểm tra tính hợp lệ của Token
    try:
        user_info = api.whoami()
        username = user_info.get("name", "Unknown")
        print(f"✓ Token hợp lệ! Đã xác thực tài khoản: @{username}")
    except Exception as e:
        print(f"❌ Token không hợp lệ hoặc đã hết hạn: {e}")
        return False

    # 2. Kiểm tra quyền truy cập mô hình pyannote/speaker-diarization-3.1
    print("\nKiểm tra quyền truy cập mô hình 1: pyannote/speaker-diarization-3.1...")
    try:
        api.model_info("pyannote/speaker-diarization-3.1")
        print("✓ ĐÃ CHẤP THUẬN: pyannote/speaker-diarization-3.1")
    except GatedRepoError:
        print("❌ CHƯA CHẤP THUẬN: Bạn chưa bấm 'Agree and access repository' tại:")
        print("   🔗 https://huggingface.co/pyannote/speaker-diarization-3.1")
        return False
    except Exception as e:
        print(f"❌ Lỗi kiểm tra mô hình 1: {e}")
        return False

    # 3. Kiểm tra quyền truy cập mô hình 2: pyannote/segmentation-3.0
    print("\nKiểm tra quyền truy cập mô hình 2: pyannote/segmentation-3.0...")
    try:
        api.model_info("pyannote/segmentation-3.0")
        print("✓ ĐÃ CHẤP THUẬN: pyannote/segmentation-3.0")
    except GatedRepoError:
        print("❌ CHƯA CHẤP THUẬN: Bạn chưa bấm 'Agree and access repository' tại:")
        print("   🔗 https://huggingface.co/pyannote/segmentation-3.0")
        return False
    except Exception as e:
        print(f"❌ Lỗi kiểm tra mô hình 2: {e}")
        return False

    print("\n🎉 XUẤT SẮC! Token đã được chấp thuận đầy đủ cả 2 mô hình!")
    print("Hệ thống đã sẵn sàng 100% để chạy phân đoạn tách người nói cuộc họp.")
    return True

if __name__ == "__main__":
    success = verify_token()
    sys.exit(0 if success else 1)

