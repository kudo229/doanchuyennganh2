import urllib.request
import json

def test_extract_actions_api():
    print("=" * 65)
    print("KIỂM THỬ API POST /api/meetings/{id}/extract-actions")
    print("=" * 65)

    meeting_id = 17 # Cuộc họp kiểm thử đã có kịch bản

    # 1. Gọi API POST /api/meetings/{id}/extract-actions
    url = f"http://127.0.0.1:8000/api/meetings/{meeting_id}/extract-actions?device=cpu"
    print(f"-> Gửi POST request tới: {url}")

    req = urllib.request.Request(url, method="POST")
    try:
        with urllib.request.urlopen(req) as response:
            status_code = response.status
            body = json.loads(response.read().decode("utf-8"))

            print(f"✓ Mã phản hồi HTTP: {status_code}")
            print(f"✓ Thông báo: {body.get('message')}")

            data = body.get("data", {})
            actions = data.get("actions", [])
            print(f"✓ Số lượng Action Items bóc tách được: {len(actions)}\n")

            for idx, a in enumerate(actions, 1):
                print(f"[{idx}] ID #{a['id']}")
                print(f"    👤 Người phụ trách: {a['assignee']}")
                print(f"    📋 Nội dung việc:   {a['task']}")
                print(f"    🏷️ Hạn chót (raw):  {a['deadline_raw']}")
                print(f"    📅 Deadline (ISO):  {a['deadline_date']}")
                print(f"    📌 Trạng thái:      {a['status']}")
                print("-" * 50)

            assert status_code == 200, f"Expected 200, got {status_code}"
            assert len(actions) > 0, "Không bóc tách được action item nào!"

    except urllib.error.HTTPError as e:
        print(f"❌ HTTPError: {e.code} - {e.read().decode('utf-8')}")
        raise e

    # 2. Kiểm tra GET /api/meetings/{id} để đảm bảo actions được trả về đầy đủ
    get_url = f"http://127.0.0.1:8000/api/meetings/{meeting_id}"
    print(f"\n-> Kiểm tra GET request tới: {get_url}")
    with urllib.request.urlopen(get_url) as response:
        get_body = json.loads(response.read().decode("utf-8"))
        meeting_data = get_body.get("data", {})
        get_actions = meeting_data.get("actions", [])
        print(f"✓ GET /api/meetings/{meeting_id} trả về {len(get_actions)} actions!")
        assert len(get_actions) == len(actions), "Số lượng action giữa POST và GET không khớp!"

    print("\n" + "=" * 65)
    print("✓ API POST /api/meetings/{id}/extract-actions HOẠT ĐỘNG HOÀN HẢO!")
    print("=" * 65)

if __name__ == "__main__":
    test_extract_actions_api()
