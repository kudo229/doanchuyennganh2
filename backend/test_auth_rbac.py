from fastapi.testclient import TestClient
from backend.main import app
from backend.database import SessionLocal
from backend.models.schema import User, Meeting
import io

client = TestClient(app)

def run_tests():
    print("--- TEST 1: Đăng ký người dùng mới (Role mặc định user) ---")
    db = SessionLocal()
    existing = db.query(User).filter(User.username == 'lananh').first()
    if existing:
        db.delete(existing)
        db.commit()
    db.close()

    reg_payload = {
        'fullname': 'Trần Thị Lan Anh',
        'username': 'lananh',
        'password': 'lananh123',
        'dob': '1999-05-20',
        'gender': 'Nữ',
        'phone': '0987654321',
        'email': 'lananh@gmail.com'
    }

    resp = client.post('/api/auth/register', json=reg_payload)
    print('Register status:', resp.status_code)
    res_json = resp.json()
    print('Register response:', res_json)
    assert resp.status_code == 200
    assert res_json['data']['role'] == 'user', 'Role must be user!'

    # Check in DB
    db = SessionLocal()
    u = db.query(User).filter(User.username == 'lananh').first()
    assert u is not None
    assert u.role == 'user'
    assert u.gender == 'Nữ'
    assert str(u.dob) == '1999-05-20'
    assert u.phone == '0987654321'
    assert u.email == 'lananh@gmail.com'
    print('✓ Database check passed: User saved with exact fields & role=user')
    db.close()

    print('\n--- TEST 2: Đăng ký trùng username ---')
    resp_dup = client.post('/api/auth/register', json=reg_payload)
    print('Duplicate status:', resp_dup.status_code)
    assert resp_dup.status_code == 400
    print('✓ Duplicate username prevented correctly')

    print('\n--- TEST 3: Đăng nhập User & Admin ---')
    resp_login_user = client.post('/api/auth/login', json={'username': 'lananh', 'password': 'lananh123'})
    assert resp_login_user.status_code == 200
    user_data = resp_login_user.json()['data']
    print('User login success:', user_data['username'], '| Role:', user_data['role'])
    assert user_data['role'] == 'user'

    resp_login_admin = client.post('/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
    assert resp_login_admin.status_code == 200
    admin_data = resp_login_admin.json()['data']
    print('Admin login success:', admin_data['username'], '| Role:', admin_data['role'])
    assert admin_data['role'] == 'admin'

    resp_login_fail = client.post('/api/auth/login', json={'username': 'lananh', 'password': 'wrongpassword'})
    assert resp_login_fail.status_code == 401
    print('✓ Wrong password rejected with 401')

    print('\n--- TEST 4: Admin Thống kê & Quản lý người dùng ---')
    resp_stats = client.get('/api/admin/stats')
    assert resp_stats.status_code == 200
    stats_data = resp_stats.json()['data']
    print('Stats:', stats_data['stats'])
    print('Total users count in list:', len(stats_data['users']))
    assert stats_data['stats']['total_users'] >= 2

    # Admin thêm thành viên mới
    db = SessionLocal()
    existing_mod = db.query(User).filter(User.username == 'admin_deputy').first()
    if existing_mod:
        db.delete(existing_mod)
        db.commit()
    db.close()

    admin_create_payload = {
        'fullname': 'Phó Quản Trị Viên',
        'username': 'admin_deputy',
        'password': 'deputy123',
        'phone': '0901234567',
        'email': 'deputy@meeting.ai',
        'role': 'admin',
        'gender': 'Nam'
    }
    resp_create = client.post('/api/admin/users', json=admin_create_payload)
    assert resp_create.status_code == 200
    print('✓ Admin created new member successfully:', resp_create.json()['message'])

    # Thử xóa tài khoản admin mặc định (Phải bị chặn)
    resp_del_admin = client.delete('/api/admin/users/1')
    print('Delete default admin status:', resp_del_admin.status_code)
    assert resp_del_admin.status_code == 400
    print('✓ Protection of default admin verified')

    # Xóa tài khoản deputy vừa tạo
    db = SessionLocal()
    deputy = db.query(User).filter(User.username == 'admin_deputy').first()
    deputy_id = deputy.id
    db.close()
    resp_del_deputy = client.delete(f'/api/admin/users/{deputy_id}')
    assert resp_del_deputy.status_code == 200
    print('✓ Admin deleted member successfully:', resp_del_deputy.json()['message'])

    print('\n--- TEST 5: Upload âm thanh phân tách theo thư mục User ---')
    from pathlib import Path
    fake_audio = io.BytesIO(b'ID3\x03\x00\x00\x00\x00\x00#dummy_audio_bytes')
    fake_audio.name = 'cuoc_hop_ke_toan.mp3'

    user_id = user_data['id']
    resp_upload = client.post(
        '/api/upload',
        files={'file': ('cuoc_hop_ke_toan.mp3', fake_audio, 'audio/mpeg')},
        data={'user_id': user_id}
    )
    assert resp_upload.status_code == 200
    upload_res = resp_upload.json()['data']
    print('Upload success, Meeting ID:', upload_res['meeting_id'], '| User ID:', upload_res['user_id'])
    print('Saved path:', upload_res['saved_path'])
    assert upload_res['user_id'] == user_id
    assert Path(upload_res['saved_path']).parent.name == 'lananh', 'File must be inside storage/lananh/'
    assert Path(upload_res['saved_path']).exists(), 'Saved file must exist on disk'
    print('✓ Verified file is located inside user folder: storage/lananh/')

    # Test upload file trùng tên của cùng user
    fake_audio2 = io.BytesIO(b'ID3\x03\x00\x00\x00\x00\x00#second_audio_bytes')
    resp_upload2 = client.post(
        '/api/upload',
        files={'file': ('cuoc_hop_ke_toan.mp3', fake_audio2, 'audio/mpeg')},
        data={'user_id': user_id}
    )
    assert resp_upload2.status_code == 200
    upload_res2 = resp_upload2.json()['data']
    assert Path(upload_res2['saved_path']).parent.name == 'lananh'
    assert upload_res2['saved_path'] != upload_res['saved_path'], 'Duplicate filename should not overwrite'
    print('✓ Verified duplicate file is safely handled without overwrite')

    # Test upload khách (không đăng nhập)
    fake_guest_audio = io.BytesIO(b'ID3\x03\x00\x00\x00\x00\x00#guest_bytes')
    resp_guest = client.post(
        '/api/upload',
        files={'file': ('guest_sample.mp3', fake_guest_audio, 'audio/mpeg')}
    )
    assert resp_guest.status_code == 200
    guest_res = resp_guest.json()['data']
    assert Path(guest_res['saved_path']).parent.name == 'guest', 'Guest upload should go into storage/guest/'
    print('✓ Verified guest upload goes to storage/guest/')

    resp_my_meetings = client.get(f'/api/meetings/my/{user_id}')
    assert resp_my_meetings.status_code == 200
    my_meetings = resp_my_meetings.json()['data']
    print('User meetings count:', len(my_meetings))
    assert any(m['id'] == upload_res['meeting_id'] for m in my_meetings)
    print('✓ User can see their own meetings!')

    print('\n🎉 TẤT CẢ CÁC BÀI TEST ĐÃ VƯỢT QUA XUẤT SẮC 100%!')

if __name__ == '__main__':
    run_tests()

