// ==================== LOGIC XỬ LÝ TRANG QUẢN TRỊ VIÊN (ADMIN DASHBOARD) ====================
document.addEventListener('DOMContentLoaded', () => {
    // 1. Kiểm tra xác thực quyền Admin
    const currentUser = requireAuth(['admin']);
    if (!currentUser) return;

    // 2. Khởi tạo thanh điều hướng Navbar
    initNavbar('admin');

    // 3. DOM Elements
    const statTotalUsers = document.getElementById('statTotalUsers');
    const statTotalMeetings = document.getElementById('statTotalMeetings');
    const statCompletedMeetings = document.getElementById('statCompletedMeetings');
    const statProcessingMeetings = document.getElementById('statProcessingMeetings');
    const adminUsersTableBody = document.getElementById('adminUsersTableBody');
    const adminShowAddUserBtn = document.getElementById('adminShowAddUserBtn');
    const adminAddUserBox = document.getElementById('adminAddUserBox');
    const adminAddUserForm = document.getElementById('adminAddUserForm');
    const adminCancelAddUserBtn = document.getElementById('adminCancelAddUserBtn');

    // 4. Tải dữ liệu Dashboard ban đầu
    loadAdminDashboardData();

    // 5. Hiện / Ẩn Form Thêm Thành Viên Mới
    adminShowAddUserBtn.addEventListener('click', () => {
        adminAddUserBox.style.display = 'block';
        document.getElementById('adminNewFullname').focus();
    });

    adminCancelAddUserBtn.addEventListener('click', () => {
        adminAddUserBox.style.display = 'none';
        adminAddUserForm.reset();
    });

    // 6. Xử lý Thêm Thành Viên Mới
    adminAddUserForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const fullname = document.getElementById('adminNewFullname').value.trim();
        const username = document.getElementById('adminNewUsername').value.trim();
        const password = document.getElementById('adminNewPassword').value;
        const phone = document.getElementById('adminNewPhone').value.trim();
        const email = document.getElementById('adminNewEmail').value.trim() || null;
        const role = document.getElementById('adminNewRole').value;
        const dob = document.getElementById('adminNewDob').value || null;

        const genderInput = document.querySelector('input[name="adminNewGender"]:checked');
        const gender = genderInput ? genderInput.value : 'Nam';

        if (!fullname || !username || !password || !phone) {
            alert('Vui lòng điền đầy đủ các thông tin bắt buộc (*)');
            return;
        }

        const phoneRegex = /^0\d{9}$/;
        if (!phoneRegex.test(phone)) {
            alert(`⚠️ Số điện thoại không hợp lệ! Phải có đúng 10 chữ số và bắt đầu bằng số 0 (Ví dụ: 0987654321). Hiện tại bạn đang nhập ${phone.length} số.`);
            document.getElementById('adminNewPhone').focus();
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/api/admin/users`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    fullname,
                    username,
                    password,
                    role,
                    gender,
                    dob,
                    phone,
                    email
                })
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(formatApiError(data, 'Không thể tạo tài khoản mới.'));
            }

            alert(`✓ Đã tạo thành công tài khoản "${username}" (Quyền ${role.toUpperCase()})!`);
            adminAddUserForm.reset();
            adminAddUserBox.style.display = 'none';
            loadAdminDashboardData();

        } catch (err) {
            alert(`Lỗi: ${err.message}`);
        }
    });

    // ==================== HÀM TẢI DỮ LIỆU THỐNG KÊ & BẢNG USER ====================
    async function loadAdminDashboardData() {
        try {
            const response = await fetch(`${API_BASE}/api/admin/stats`);
            if (!response.ok) throw new Error('Không thể tải dữ liệu thống kê từ máy chủ.');

            const json = await response.json();
            const { stats, users } = json.data;

            if (statTotalUsers) statTotalUsers.textContent = stats.total_users || 0;
            if (statTotalMeetings) statTotalMeetings.textContent = stats.total_meetings || 0;
            if (statCompletedMeetings) statCompletedMeetings.textContent = stats.completed_meetings || 0;
            if (statProcessingMeetings) statProcessingMeetings.textContent = stats.processing_meetings || 0;

            renderAdminUsersTable(users);
        } catch (err) {
            console.error('Lỗi khi tải trang Admin:', err);
        }
    }

    function renderAdminUsersTable(users) {
        if (!adminUsersTableBody) return;
        adminUsersTableBody.innerHTML = '';

        if (!users || users.length === 0) {
            adminUsersTableBody.innerHTML = `<tr><td colspan="10" style="text-align: center; color: #888;">Chưa có tài khoản nào trong hệ thống.</td></tr>`;
            return;
        }

        users.forEach(u => {
            const tr = document.createElement('tr');

            const roleBadge = u.role === 'admin'
                ? `<span class="badge badge-admin">Admin</span>`
                : `<span class="badge badge-user">User</span>`;

            let actionHtml = '';
            if (u.username === 'admin') {
                actionHtml = `<span style="color: #64748b; font-size: 0.8rem; font-style: italic;">🛡️ Mặc định</span>`;
            } else {
                actionHtml = `<button class="btn btn-sm btn-danger btn-delete-user" data-id="${u.id}" data-username="${u.username}" style="padding: 4px 8px; font-size: 0.8rem;">🗑️ Xóa</button>`;
            }

            tr.innerHTML = `
                <td><strong>#${u.id}</strong></td>
                <td><strong>${u.fullname || '-'}</strong></td>
                <td><code>${u.username}</code></td>
                <td style="text-align: center;">${roleBadge}</td>
                <td style="text-align: center;">${u.gender || 'Nam'}</td>
                <td>${u.dob || '-'}</td>
                <td>${u.phone || '-'}</td>
                <td style="word-break: break-all; max-width: 170px;">${u.email || '-'}</td>
                <td style="text-align: center;"><strong>${u.total_meetings || 0}</strong></td>
                <td style="text-align: center;">${actionHtml}</td>
            `;

            adminUsersTableBody.appendChild(tr);
        });

        // Gắn sự kiện nút xóa
        document.querySelectorAll('.btn-delete-user').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const id = e.currentTarget.getAttribute('data-id');
                const username = e.currentTarget.getAttribute('data-username');
                handleDeleteUser(id, username);
            });
        });
    }

    async function handleDeleteUser(userId, username) {
        if (!confirm(`⚠️ BẠN CÓ CHẮC CHẮN MUỐN XÓA TÀI KHOẢN "${username}" (#${userId})?\nToàn bộ dữ liệu cuộc họp liên quan sẽ bị xóa vĩnh viễn!`)) {
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/api/admin/users/${userId}`, {
                method: 'DELETE'
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(formatApiError(data, 'Không thể xóa tài khoản.'));
            }

            alert(`✓ Đã xóa thành công tài khoản "${username}"!`);
            loadAdminDashboardData();

        } catch (err) {
            alert(`Lỗi khi xóa: ${err.message}`);
        }
    }
});

