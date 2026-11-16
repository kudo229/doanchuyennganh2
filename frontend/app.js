// ==================== CẤU HÌNH API BASE URL ====================
const API_BASE = 'http://127.0.0.1:8000';

// ==================== DOM ELEMENTS ====================
// Navigation & User Info
const navUserSection = document.getElementById('navUserSection');
const navRoleBadge = document.getElementById('navRoleBadge');
const navUserGreeting = document.getElementById('navUserGreeting');
const navAdminSwitchBtn = document.getElementById('navAdminSwitchBtn');
const navWorkspaceSwitchBtn = document.getElementById('navWorkspaceSwitchBtn');
const logoutBtn = document.getElementById('logoutBtn');

// Auth Section
const authSection = document.getElementById('authSection');
const tabLoginBtn = document.getElementById('tabLoginBtn');
const tabRegisterBtn = document.getElementById('tabRegisterBtn');
const loginForm = document.getElementById('loginForm');
const registerForm = document.getElementById('registerForm');
const authStatusMessage = document.getElementById('authStatusMessage');

// User Workspace Section
const userSection = document.getElementById('userSection');
const audioInput = document.getElementById('audioInput');
const dropZone = document.getElementById('dropZone');
const selectedFileName = document.getElementById('selectedFileName');
const audioPreviewSection = document.getElementById('audioPreviewSection');
const audioPlayer = document.getElementById('audioPlayer');
const uploadBtn = document.getElementById('uploadBtn');
const statusMessage = document.getElementById('statusMessage');
const resultBox = document.getElementById('resultBox');
const userMeetingsList = document.getElementById('userMeetingsList');
const refreshMeetingsBtn = document.getElementById('refreshMeetingsBtn');

// AI Action & Transcript Section (Giai đoạn 2)
const aiActionBox = document.getElementById('aiActionBox');
const startAiBtn = document.getElementById('startAiBtn');
const aiLoadingIndicator = document.getElementById('aiLoadingIndicator');
const transcriptSection = document.getElementById('transcriptSection');
const transcriptBadges = document.getElementById('transcriptBadges');
const dialogueList = document.getElementById('dialogueList');

// Action Items Section (Giai đoạn 3)
const quickExtractActionsBtn = document.getElementById('quickExtractActionsBtn');
const actionItemsSection = document.getElementById('actionItemsSection');
const actionItemsCountBadge = document.getElementById('actionItemsCountBadge');
const extractActionsBtn = document.getElementById('extractActionsBtn');
const addManualActionBtn = document.getElementById('addManualActionBtn');
const manualActionBox = document.getElementById('manualActionBox');
const manualActionForm = document.getElementById('manualActionForm');
const manualAssignee = document.getElementById('manualAssignee');
const manualTask = document.getElementById('manualTask');
const manualDeadlineDate = document.getElementById('manualDeadlineDate');
const manualStatus = document.getElementById('manualStatus');
const cancelManualActionBtn = document.getElementById('cancelManualActionBtn');
const nerLoadingIndicator = document.getElementById('nerLoadingIndicator');
const actionItemsTableBody = document.getElementById('actionItemsTableBody');
const actionItemsEmptyHint = document.getElementById('actionItemsEmptyHint');

// Admin Section
const adminSection = document.getElementById('adminSection');
const statTotalUsers = document.getElementById('statTotalUsers');
const statTotalMeetings = document.getElementById('statTotalMeetings');
const statCompletedMeetings = document.getElementById('statCompletedMeetings');
const statProcessingMeetings = document.getElementById('statProcessingMeetings');
const adminUsersTableBody = document.getElementById('adminUsersTableBody');
const adminShowAddUserBtn = document.getElementById('adminShowAddUserBtn');
const adminAddUserBox = document.getElementById('adminAddUserBox');
const adminAddUserForm = document.getElementById('adminAddUserForm');
const adminCancelAddUserBtn = document.getElementById('adminCancelAddUserBtn');

// ==================== STATE ====================
let currentUser = null;
let currentSelectedFile = null;
let currentMeetingId = null;
let lastActiveBubble = null;

// Màu sắc badge phân biệt cho từng người nói
const SPEAKER_COLORS = [
    'speaker-0', // Xanh dương
    'speaker-1', // Xanh lá
    'speaker-2', // Tím
    'speaker-3', // Cam
    'speaker-4', // Hồng
    'speaker-5'  // Teal
];
const speakerColorMap = new Map();

function getSpeakerColorClass(speaker) {
    if (!speakerColorMap.has(speaker)) {
        const idx = speakerColorMap.size % SPEAKER_COLORS.length;
        speakerColorMap.set(speaker, SPEAKER_COLORS[idx]);
    }
    return speakerColorMap.get(speaker);
}

// Format giây sang định dạng mm:ss
function formatTime(seconds) {
    if (isNaN(seconds) || seconds === null) return "00:00";
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// Trích xuất thông báo lỗi thân thiện từ API FastAPI (đặc biệt là lỗi validation Pydantic 422)
function formatApiError(resData, defaultMsg = 'Đã xảy ra lỗi.') {
    if (!resData) return defaultMsg;
    if (typeof resData === 'string') return resData;
    if (typeof resData.detail === 'string') return resData.detail;

    // Nếu FastAPI trả về danh sách lỗi validation Pydantic
    if (Array.isArray(resData.detail)) {
        return resData.detail.map(err => {
            const field = err.loc ? err.loc[err.loc.length - 1] : '';
            const fieldNames = {
                fullname: 'Họ và tên',
                username: 'Tên đăng nhập',
                password: 'Mật khẩu',
                phone: 'Số điện thoại',
                email: 'Email',
                dob: 'Ngày sinh',
                gender: 'Giới tính',
                role: 'Phân quyền'
            };
            const fieldLabel = fieldNames[field] || field;

            let msg = err.msg || 'Không hợp lệ';
            if (msg.startsWith('Value error, ')) {
                msg = msg.replace('Value error, ', '');
            } else if (msg.includes('at least') || err.type === 'string_too_short') {
                const min = err.ctx?.min_length || '';
                msg = `phải có tối thiểu ${min} ký tự.`;
            } else if (msg.includes('at most') || err.type === 'string_too_long') {
                const max = err.ctx?.max_length || '';
                msg = `không được dài quá ${max} ký tự.`;
            } else if (msg.includes('valid date') || err.type?.includes('date')) {
                msg = `định dạng ngày không hợp lệ.`;
            }

            return fieldLabel ? `• ${fieldLabel}: ${msg}` : `• ${msg}`;
        }).join('\n');
    }

    if (typeof resData.message === 'string') return resData.message;
    return defaultMsg;
}

// ==================== KHỞI TẠO ỨNG DỤNG ====================
window.addEventListener('DOMContentLoaded', () => {
    // 1. Kiểm tra phiên đăng nhập đã lưu trong sessionStorage
    const savedUser = sessionStorage.getItem('meeting_ai_user');
    if (savedUser) {
        try {
            currentUser = JSON.parse(savedUser);
            applyUserSession(currentUser);
        } catch (e) {
            console.error('Không thể đọc dữ liệu phiên:', e);
            sessionStorage.removeItem('meeting_ai_user');
            showAuthView();
        }
    } else {
        showAuthView();
    }

    // 2. Khôi phục kết quả upload gần nhất nếu có
    const savedUpload = sessionStorage.getItem('last_upload_result');
    if (savedUpload) {
        try {
            const data = JSON.parse(savedUpload);
            if (data && data.data) {
                renderMeetingCard(data.data);
                currentMeetingId = data.data.meeting_id;
                aiActionBox.style.display = 'block';
            }
        } catch (e) {
            console.error('Lỗi khôi phục upload cũ:', e);
        }
    }
});

// ==================== CHUYỂN ĐỔI GIAO DIỆN AUTH / USER / ADMIN ====================
function showAuthView() {
    currentUser = null;
    authSection.style.display = 'block';
    userSection.style.display = 'none';
    adminSection.style.display = 'none';
    navUserSection.style.display = 'none';
    hideAuthStatus();
}

function applyUserSession(user) {
    authSection.style.display = 'none';
    navUserSection.style.display = 'flex';

    navUserGreeting.textContent = `Xin chào, ${user.fullname || user.username}`;
    
    if (user.role === 'admin') {
        navRoleBadge.textContent = 'Quản Trị Viên (Admin)';
        navRoleBadge.className = 'badge badge-admin';

        navAdminSwitchBtn.style.display = 'inline-block';
        navWorkspaceSwitchBtn.style.display = 'inline-block';

        showAdminDashboard();
    } else {
        navRoleBadge.textContent = 'Thành Viên (User)';
        navRoleBadge.className = 'badge badge-user';

        navAdminSwitchBtn.style.display = 'none';
        navWorkspaceSwitchBtn.style.display = 'none';

        showUserWorkspace();
    }
}

function showUserWorkspace() {
    userSection.style.display = 'block';
    adminSection.style.display = 'none';
    navWorkspaceSwitchBtn.classList.add('btn-primary');
    navAdminSwitchBtn.classList.remove('btn-primary');

    if (currentUser) {
        loadUserMeetings(currentUser.id);
    }
}

function showAdminDashboard() {
    adminSection.style.display = 'block';
    userSection.style.display = 'none';
    navAdminSwitchBtn.classList.add('btn-primary');
    navWorkspaceSwitchBtn.classList.remove('btn-primary');

    loadAdminDashboardData();
}

navAdminSwitchBtn.addEventListener('click', showAdminDashboard);
navWorkspaceSwitchBtn.addEventListener('click', showUserWorkspace);

// Nút Đăng Xuất
logoutBtn.addEventListener('click', () => {
    sessionStorage.removeItem('meeting_ai_user');
    sessionStorage.removeItem('last_upload_result');
    currentUser = null;
    currentSelectedFile = null;
    currentMeetingId = null;
    audioPlayer.src = '';
    audioPreviewSection.style.display = 'none';
    selectedFileName.textContent = 'Chưa chọn file nào';
    uploadBtn.disabled = true;
    resultBox.style.display = 'none';
    aiActionBox.style.display = 'none';
    transcriptSection.style.display = 'none';
    hideStatus();
    showAuthView();
});

// ==================== AUTH TABS (ĐĂNG NHẬP / ĐĂNG KÝ) ====================
tabLoginBtn.addEventListener('click', () => {
    tabLoginBtn.classList.add('active');
    tabRegisterBtn.classList.remove('active');
    loginForm.style.display = 'flex';
    registerForm.style.display = 'none';
    hideAuthStatus();
});

tabRegisterBtn.addEventListener('click', () => {
    tabRegisterBtn.classList.add('active');
    tabLoginBtn.classList.remove('active');
    registerForm.style.display = 'flex';
    loginForm.style.display = 'none';
    hideAuthStatus();
});

// ==================== XỬ LÝ ĐĂNG KÝ NGƯỜI DÙNG MỚI (CHỈ ROLE 'USER') ====================
registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideAuthStatus();

    const fullname = document.getElementById('regFullname').value.trim();
    const username = document.getElementById('regUsername').value.trim();
    const password = document.getElementById('regPassword').value;
    const dob = document.getElementById('regDob').value || null;
    const phone = document.getElementById('regPhone').value.trim();
    const email = document.getElementById('regEmail').value.trim() || null;

    const genderInput = document.querySelector('input[name="regGender"]:checked');
    const gender = genderInput ? genderInput.value : 'Nam';

    if (!fullname || !username || !password || !phone) {
        showAuthStatus('Vui lòng điền đầy đủ các thông tin bắt buộc (*)', 'error');
        return;
    }

    if (password.length < 4) {
        showAuthStatus('Mật khẩu cần tối thiểu 4 ký tự.', 'error');
        return;
    }

    const phoneRegex = /^0\d{9}$/;
    if (!phoneRegex.test(phone)) {
        showAuthStatus(`⚠️ Số điện thoại không hợp lệ! Phải có đúng 10 chữ số và bắt đầu bằng số 0 (Ví dụ: 0987654321). Hiện tại bạn đang nhập ${phone.length} số.`, 'error');
        document.getElementById('regPhone').focus();
        return;
    }

    showAuthStatus('Đang đăng ký tài khoản...', 'info');

    try {
        const response = await fetch(`${API_BASE}/api/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                fullname,
                username,
                password,
                dob,
                gender,
                phone,
                email
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(formatApiError(data, 'Đăng ký tài khoản thất bại.'));
        }

        showAuthStatus(`✓ Đăng ký thành công tài khoản "${username}" (Quyền User)! Đang chuyển sang màn hình Đăng nhập...`, 'success');
        registerForm.reset();

        setTimeout(() => {
            tabLoginBtn.click();
            document.getElementById('loginUsername').value = username;
            document.getElementById('loginPassword').focus();
        }, 1500);

    } catch (err) {
        showAuthStatus(`Lỗi: ${err.message}`, 'error');
    }
});

// ==================== XỬ LÝ ĐĂNG NHẬP ====================
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideAuthStatus();

    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value;

    if (!username || !password) {
        showAuthStatus('Vui lòng nhập đầy đủ Tên đăng nhập và Mật khẩu.', 'error');
        return;
    }

    showAuthStatus('Đang xác thực thông tin...', 'info');

    try {
        const response = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        const resData = await response.json();

        if (!response.ok) {
            throw new Error(formatApiError(resData, 'Đăng nhập không thành công.'));
        }

        currentUser = resData.data;
        sessionStorage.setItem('meeting_ai_user', JSON.stringify(currentUser));

        applyUserSession(currentUser);

    } catch (err) {
        showAuthStatus(`Đăng nhập thất bại: ${err.message}`, 'error');
    }
});

function showAuthStatus(message, type) {
    authStatusMessage.textContent = message;
    authStatusMessage.className = `status-box ${type}`;
    authStatusMessage.style.display = 'block';
}

function hideAuthStatus() {
    authStatusMessage.style.display = 'none';
}

// ==================== ADMIN: THỐNG KÊ & QUẢN LÝ USER ====================
async function loadAdminDashboardData() {
    try {
        const response = await fetch(`${API_BASE}/api/admin/stats`);
        if (!response.ok) throw new Error('Không thể tải dữ liệu thống kê từ máy chủ.');

        const json = await response.json();
        const { stats, users } = json.data;

        statTotalUsers.textContent = stats.total_users || 0;
        statTotalMeetings.textContent = stats.total_meetings || 0;
        statCompletedMeetings.textContent = stats.completed_meetings || 0;
        statProcessingMeetings.textContent = stats.processing_meetings || 0;

        renderAdminUsersTable(users);
    } catch (err) {
        console.error('Lỗi khi tải trang Admin:', err);
    }
}

function renderAdminUsersTable(users) {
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
            actionHtml = `<button class="btn btn-sm btn-danger" onclick="handleDeleteUser(${u.id}, '${u.username}')" style="padding: 4px 8px; font-size: 0.8rem;">🗑️ Xóa</button>`;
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
}

adminShowAddUserBtn.addEventListener('click', () => {
    adminAddUserBox.style.display = 'block';
    document.getElementById('adminNewFullname').focus();
});

adminCancelAddUserBtn.addEventListener('click', () => {
    adminAddUserBox.style.display = 'none';
    adminAddUserForm.reset();
});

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

    // Kiểm tra định dạng số điện thoại 10 số
    const phoneRegex = /^0\d{9}$/;
    if (!phoneRegex.test(phone)) {
        alert(`⚠️ Số điện thoại không hợp lệ!\n\nSố điện thoại phải có đúng 10 chữ số và bắt đầu bằng số 0 (Ví dụ: 0987654321).\nSố bạn vừa nhập: "${phone}" (${phone.length} chữ số).\n\nVui lòng kiểm tra lại để tiếp tục.`);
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
                phone,
                email,
                role,
                dob,
                gender
            })
        });

        const res = await response.json();
        if (!response.ok) throw new Error(formatApiError(res, 'Không thể tạo người dùng.'));

        alert(`✓ Thêm thành công tài khoản "${username}" với quyền [${role.toUpperCase()}]!`);
        adminAddUserForm.reset();
        adminAddUserBox.style.display = 'none';

        loadAdminDashboardData();
    } catch (err) {
        alert(`Lỗi:\n${err.message}`);
    }
});

window.handleDeleteUser = async function (userId, username) {
    if (!confirm(`Bạn có chắc chắn muốn xóa tài khoản "${username}" (#${userId})?`)) return;

    try {
        const response = await fetch(`${API_BASE}/api/admin/users/${userId}`, { method: 'DELETE' });
        const res = await response.json();
        if (!response.ok) throw new Error(formatApiError(res, 'Không thể xóa người dùng.'));

        alert(`✓ Đã xóa tài khoản "${username}" thành công.`);
        loadAdminDashboardData();
    } catch (err) {
        alert(`Lỗi khi xóa: ${err.message}`);
    }
};

// ==================== USER WORKSPACE: QUẢN LÝ CUỘC HỌP RIÊNG ====================
async function loadUserMeetings(userId) {
    try {
        const response = await fetch(`${API_BASE}/api/meetings/my/${userId}`);
        if (!response.ok) return;

        const json = await response.json();
        const meetings = json.data || [];

        if (meetings.length === 0) {
            userMeetingsList.innerHTML = `<p class="empty-hint">Chưa có cuộc họp nào được ghi lại. Hãy chọn file âm thanh phía trên để tải lên!</p>`;
            return;
        }

        userMeetingsList.innerHTML = meetings.map(m => {
            const isCompleted = m.status === 'COMPLETED';
            const statusBadge = isCompleted 
                ? `<span class="badge badge-success">✓ Hoàn tất</span>`
                : `<span class="badge" style="background: #e2e8f0; color: #475569;">${m.status}</span>`;

            return `
                <div class="meeting-list-item" onclick="loadMeetingDetails(${m.id})">
                    <div>
                        <strong>Mã #${m.id}: ${m.title || m.filename}</strong>
                        <div style="font-size: 0.8rem; color: #64748b; margin-top: 3px;">
                            📁 ${m.filename} | 📅 ${m.created_at || '-'}
                        </div>
                    </div>
                    <div style="display: flex; align-items: center; gap: 8px;">
                        ${statusBadge}
                        <button class="btn btn-sm btn-secondary" onclick="event.stopPropagation(); loadMeetingDetails(${m.id})">🔍 Xem</button>
                    </div>
                </div>
            `;
        }).join('');

    } catch (err) {
        console.error('Lỗi khi tải danh sách cuộc họp cá nhân:', err);
    }
}

if (refreshMeetingsBtn) {
    refreshMeetingsBtn.addEventListener('click', () => {
        if (currentUser && currentUser.id) {
            loadUserMeetings(currentUser.id);
        }
    });
}

// Mở và xem chi tiết cuộc họp
window.loadMeetingDetails = async function(meetingId) {
    try {
        showStatus(`Đang mở thông tin cuộc họp #${meetingId}...`, 'info');
        const response = await fetch(`${API_BASE}/api/meetings/${meetingId}`);
        if (!response.ok) throw new Error('Không thể tải chi tiết cuộc họp.');

        const res = await response.json();
        const meeting = res.data;
        currentMeetingId = meeting.id;

        hideStatus();

        // Gắn file âm thanh vào Audio Player
        if (meeting.audio_url) {
            audioPlayer.src = `${API_BASE}${meeting.audio_url}`;
            audioPreviewSection.style.display = 'block';
            selectedFileName.textContent = `Đang nghe: ${meeting.filename} (Mã #${meeting.id})`;
        }

        // Cập nhật thẻ kết quả
        renderMeetingCard({
            meeting_id: meeting.id,
            filename: meeting.filename,
            size_mb: '-',
            db_status: meeting.status,
            relative_path: meeting.audio_url ? meeting.audio_url.replace('/api/', '') : meeting.filename
        });

        // Nếu đã có kịch bản đối thoại bóc băng
        if (meeting.segments && meeting.segments.length > 0) {
            renderTranscript(meeting);
            aiActionBox.style.display = 'block';
            startAiBtn.textContent = '🔄 Bóc băng lại bằng AI';

            // Giai đoạn 3: Hiển thị Action Items
            actionItemsSection.style.display = 'block';
            renderActionItems(meeting.actions || []);

            transcriptSection.scrollIntoView({ behavior: 'smooth' });
        } else {
            // Chưa có kịch bản -> Bật hộp kích hoạt bóc băng AI
            aiActionBox.style.display = 'block';
            startAiBtn.textContent = '🎙️ Bắt đầu bóc băng & Nhận diện người nói';
            transcriptSection.style.display = 'none';
            actionItemsSection.style.display = 'none';
        }

    } catch (err) {
        showStatus(`Lỗi khi mở cuộc họp: ${err.message}`, 'error');
    }
};

// ==================== XỬ LÝ CHỌN FILE VÀ UPLOAD ====================
function handleFileSelect(file) {
    if (!file) return;

    const validExtensions = ['.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'];
    const fileName = file.name.toLowerCase();
    const isValid = validExtensions.some(ext => fileName.endsWith(ext));

    if (!isValid) {
        showStatus('Định dạng file không hỗ trợ! Vui lòng chọn MP3, WAV, M4A, AAC, FLAC.', 'error');
        return;
    }

    currentSelectedFile = file;
    selectedFileName.textContent = `Đã chọn: ${file.name} (${(file.size / (1024 * 1024)).toFixed(2)} MB)`;

    const blobUrl = URL.createObjectURL(file);
    audioPlayer.src = blobUrl;
    audioPreviewSection.style.display = 'block';

    uploadBtn.disabled = false;
    hideStatus();
    resultBox.style.display = 'none';
    aiActionBox.style.display = 'none';
    transcriptSection.style.display = 'none';
    actionItemsSection.style.display = 'none';
}

audioInput.addEventListener('change', (e) => {
    handleFileSelect(e.target.files[0]);
});

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('dragover');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        handleFileSelect(e.dataTransfer.files[0]);
    }
});

// Nút Gửi lên Server FastAPI
uploadBtn.addEventListener('click', async () => {
    if (!currentSelectedFile) {
        showStatus('Vui lòng chọn một file âm thanh trước!', 'error');
        return;
    }

    uploadBtn.disabled = true;
    showStatus('Đang tải file lên máy chủ FastAPI và lưu vào MySQL...', 'info');

    const formData = new FormData();
    formData.append('file', currentSelectedFile);
    
    if (currentUser && currentUser.id) {
        formData.append('user_id', currentUser.id);
    }

    try {
        const response = await fetch(`${API_BASE}/api/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(formatApiError(data, 'Có lỗi xảy ra khi tải file lên.'));
        }

        currentMeetingId = data.data.meeting_id;
        sessionStorage.setItem('last_upload_result', JSON.stringify(data));
        showStatus(`✓ Tải lên thành công! Cuộc họp #${data.data.meeting_id} đã được lưu an toàn trong MySQL.`, 'success');

        renderMeetingCard(data.data);

        // Kích hoạt hộp sẵn sàng chạy AI Giai đoạn 2
        aiActionBox.style.display = 'block';
        startAiBtn.textContent = '🎙️ Bắt đầu bóc băng & Nhận diện người nói';
        transcriptSection.style.display = 'none';
        actionItemsSection.style.display = 'none';

        if (currentUser && currentUser.id) {
            loadUserMeetings(currentUser.id);
        }

    } catch (error) {
        showStatus(`Thất bại: ${error.message}`, 'error');
    } finally {
        uploadBtn.disabled = false;
    }
});

function renderMeetingCard(meeting) {
    resultBox.style.display = 'block';
    const storageDisplayPath = meeting.relative_path || (meeting.username ? `storage/${meeting.username}/${meeting.filename}` : meeting.filename);
    resultBox.innerHTML = `
        <div class="meeting-success-card">
            <h3>🎉 Cuộc họp #${meeting.meeting_id} đã sẵn sàng!</h3>
            <div class="meeting-details-grid">
                <div class="detail-item"><strong>Mã cuộc họp:</strong> <span class="badge">#${meeting.meeting_id}</span></div>
                <div class="detail-item"><strong>Tên file:</strong> ${meeting.filename}</div>
                <div class="detail-item"><strong>Dung lượng:</strong> ${meeting.size_mb || '-'} MB</div>
                <div class="detail-item"><strong>Trạng thái MySQL:</strong> <span class="badge badge-success">${meeting.db_status}</span></div>
                <div class="detail-item" style="grid-column: 1 / -1; margin-top: 4px;">
                    <strong>Vị trí lưu trữ:</strong> <code style="background: #e2e8f0; padding: 3px 8px; border-radius: 4px; color: #1e293b;">backend/${storageDisplayPath}</code>
                </div>
            </div>
            <p class="next-step-hint">👉 <em>Bấm nút <strong>"Bắt đầu bóc băng & Nhận diện người nói"</strong> bên dưới để chạy mô hình AI!</em></p>
        </div>
    `;
}

// ==================== GIAI ĐOẠN 2: BÓC BĂNG AI & ĐỒNG BỘ ÂM THANH ====================

// 1. Lắng nghe nút Bắt đầu bóc băng & Nhận diện người nói
startAiBtn.addEventListener('click', async () => {
    if (!currentMeetingId) {
        showStatus('Vui lòng chọn hoặc tải lên một cuộc họp trước!', 'error');
        return;
    }

    startAiBtn.disabled = true;
    aiLoadingIndicator.style.display = 'flex';
    showStatus(`Đang thực thi bóc băng & tách người nói cho cuộc họp #${currentMeetingId}...`, 'info');

    try {
        const response = await fetch(`${API_BASE}/api/meetings/${currentMeetingId}/transcribe?model_size=small&device=cpu`, {
            method: 'POST'
        });

        const resJson = await response.json();
        if (!response.ok) {
            throw new Error(formatApiError(resJson, 'Lỗi trong quá trình bóc băng AI.'));
        }

        showStatus(`✓ Bóc băng & nhận diện người nói thành công cho cuộc họp #${currentMeetingId}!`, 'success');

        // Hiển thị kịch bản đối thoại lên giao diện
        renderTranscript(resJson.data);

        // Hiển thị khung Action Items
        actionItemsSection.style.display = 'block';
        renderActionItems(resJson.data.actions || []);

        // Cuộn màn hình tới phần kịch bản
        transcriptSection.scrollIntoView({ behavior: 'smooth' });

        // Làm mới danh sách cuộc họp của user
        if (currentUser && currentUser.id) {
            loadUserMeetings(currentUser.id);
        }

    } catch (err) {
        showStatus(`Xử lý AI thất bại: ${err.message}`, 'error');
    } finally {
        startAiBtn.disabled = false;
        aiLoadingIndicator.style.display = 'none';
    }
});

// 2. Hiển thị danh sách câu thoại kèm Badge đổi màu sinh động
function renderTranscript(meetingData) {
    transcriptSection.style.display = 'block';

    const segments = meetingData.segments || [];
    const numSpeakers = meetingData.num_speakers || (new Set(segments.map(s => s.speaker))).size || 1;
    const duration = meetingData.duration_seconds || 0;

    // Badges thống kê tổng quan
    transcriptBadges.innerHTML = `
        <span class="badge" style="background: #e0e7ff; color: #3730a3; padding: 5px 10px;">⏱️ Thời lượng: ${formatTime(duration)}</span>
        <span class="badge" style="background: #fdf2f8; color: #9d174d; padding: 5px 10px;">👥 Số người nói: ${numSpeakers}</span>
        <span class="badge" style="background: #ecfdf5; color: #065f46; padding: 5px 10px;">💬 Tổng số câu: ${segments.length}</span>
    `;

    dialogueList.innerHTML = '';

    if (segments.length === 0) {
        dialogueList.innerHTML = `<p class="empty-hint" style="padding: 20px; text-align: center;">Chưa phát hiện được giọng nói trong file này.</p>`;
        return;
    }

    segments.forEach((seg, index) => {
        const colorClass = getSpeakerColorClass(seg.speaker);
        const bubble = document.createElement('div');
        bubble.className = 'dialogue-bubble';
        bubble.dataset.start = seg.start;
        bubble.dataset.end = seg.end;
        bubble.dataset.index = index;

        bubble.innerHTML = `
            <div class="dialogue-header">
                <span class="speaker-badge ${colorClass}">👤 ${seg.speaker}</span>
                <span class="time-range">⏱️ [${formatTime(seg.start)} - ${formatTime(seg.end)}]</span>
            </div>
            <div class="dialogue-text">${seg.text}</div>
        `;

        // ==================== ĐỒNG BỘ CHIỀU 2 (Text -> Audio) ====================
        // Click vào bất kỳ câu thoại nào -> audio nhảy tới đúng giây bắt đầu câu đó và phát
        bubble.addEventListener('click', () => {
            const startTime = parseFloat(seg.start);
            if (!isNaN(startTime)) {
                audioPlayer.currentTime = startTime;
                audioPlayer.play();
                highlightBubble(bubble);
            }
        });

        dialogueList.appendChild(bubble);
    });
}

// ==================== ĐỒNG BỘ CHIỀU 1 (Audio -> Text) ====================
// Audio phát đến đâu, câu thoại sáng viền vàng (Highlight) và tự động cuộn màn hình tới đó
audioPlayer.addEventListener('timeupdate', () => {
    const currentTime = audioPlayer.currentTime;
    const bubbles = dialogueList.querySelectorAll('.dialogue-bubble');
    if (!bubbles || bubbles.length === 0) return;

    let activeFound = null;

    bubbles.forEach(b => {
        const start = parseFloat(b.dataset.start);
        const end = parseFloat(b.dataset.end);
        // Kiểm tra thời gian hiện tại có nằm trong khoảng câu thoại
        if (currentTime >= start && currentTime <= end) {
            activeFound = b;
        }
    });

    if (activeFound) {
        if (activeFound !== lastActiveBubble) {
            highlightBubble(activeFound);
            activeFound.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            lastActiveBubble = activeFound;
        }
    }
});

function highlightBubble(targetBubble) {
    dialogueList.querySelectorAll('.dialogue-bubble').forEach(b => {
        b.classList.remove('active-dialogue');
    });
    if (targetBubble) {
        targetBubble.classList.add('active-dialogue');
    }
}

function showStatus(message, type) {
    statusMessage.textContent = message;
    statusMessage.className = `status-box ${type}`;
    statusMessage.style.display = 'block';
}

function hideStatus() {
    statusMessage.style.display = 'none';
}

// ==================== GIAI ĐOẠN 3: BÓC TÁCH VIỆC CẦN LÀM & DEADLINE (NER HYBRID) ====================

function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

// 1. Hiển thị danh sách Action Items lên bảng trực quan
function renderActionItems(actions = []) {
    if (!actionItemsTableBody) return;

    if (actionItemsCountBadge) {
        actionItemsCountBadge.textContent = `${actions.length} việc`;
    }
    actionItemsTableBody.innerHTML = '';

    if (actions.length === 0) {
        if (actionItemsEmptyHint) actionItemsEmptyHint.style.display = 'block';
        return;
    }

    if (actionItemsEmptyHint) actionItemsEmptyHint.style.display = 'none';

    actions.forEach(item => {
        const tr = document.createElement('tr');
        tr.id = `actionRow_${item.id}`;

        const statusVal = item.status || 'TODO';
        const statusClass = statusVal === 'DONE' 
            ? 'status-done' 
            : (statusVal === 'IN_PROGRESS' ? 'status-in-progress' : 'status-todo');

        tr.innerHTML = `
            <td>
                <input type="text" class="action-inline-input" id="actionAssignee_${item.id}" value="${escapeHtml(item.assignee || '')}" placeholder="Tên người">
            </td>
            <td>
                <textarea class="action-task-textarea" id="actionTask_${item.id}" rows="2" placeholder="Nội dung công việc" title="${escapeHtml(item.task || '')}">${escapeHtml(item.task || '')}</textarea>
            </td>
            <td>
                <div>
                    ${item.deadline_date ? `
                        <div style="margin-bottom: 4px;">
                            <span class="badge-deadline">🏷️ ${item.deadline_date}${item.deadline_raw ? ` (${escapeHtml(item.deadline_raw)})` : ''}</span>
                        </div>
                    ` : ''}
                    <input type="date" class="action-inline-input" id="actionDate_${item.id}" value="${item.deadline_date || ''}">
                </div>
            </td>
            <td>
                <select class="action-inline-select ${statusClass}" id="actionStatus_${item.id}" onchange="this.className='action-inline-select status-' + this.value.toLowerCase().replace('_', '-')">
                    <option value="TODO" ${statusVal === 'TODO' ? 'selected' : ''}>TODO (Chưa làm)</option>
                    <option value="IN_PROGRESS" ${statusVal === 'IN_PROGRESS' ? 'selected' : ''}>IN PROGRESS (Đang làm)</option>
                    <option value="DONE" ${statusVal === 'DONE' ? 'selected' : ''}>DONE (Đã xong)</option>
                </select>
            </td>
            <td style="text-align: center;">
                <div class="action-btns-cell">
                    <button class="btn btn-sm btn-primary" onclick="saveActionItem(${item.id})" title="Lưu thay đổi">💾 Lưu</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteActionItem(${item.id})" title="Xóa công việc này">🗑️</button>
                </div>
            </td>
        `;

        actionItemsTableBody.appendChild(tr);
    });
}

// 2. Kích hoạt bóc tách Action Items tự động bằng mô hình AI NER
async function triggerExtractActions() {
    if (!currentMeetingId) {
        showStatus('Vui lòng chọn hoặc hoàn thành bóc băng một cuộc họp trước!', 'error');
        return;
    }

    if (extractActionsBtn) extractActionsBtn.disabled = true;
    if (quickExtractActionsBtn) quickExtractActionsBtn.disabled = true;
    if (nerLoadingIndicator) nerLoadingIndicator.style.display = 'flex';
    if (actionItemsSection) actionItemsSection.style.display = 'block';

    showStatus(`Đang dùng NLP bóc tách người phụ trách & deadline cho cuộc họp #${currentMeetingId}...`, 'info');

    try {
        const response = await fetch(`${API_BASE}/api/meetings/${currentMeetingId}/extract-actions?device=cpu`, {
            method: 'POST'
        });

        const resJson = await response.json();
        if (!response.ok) {
            throw new Error(formatApiError(resJson, 'Lỗi trong quá trình bóc tách Action Items.'));
        }

        const actions = resJson.data?.actions || [];
        renderActionItems(actions);

        showStatus(`✓ Bóc tách thành công ${actions.length} việc cần làm cho cuộc họp #${currentMeetingId}!`, 'success');
        actionItemsSection.scrollIntoView({ behavior: 'smooth' });

    } catch (err) {
        showStatus(`Bóc tách việc thất bại: ${err.message}`, 'error');
    } finally {
        if (extractActionsBtn) extractActionsBtn.disabled = false;
        if (quickExtractActionsBtn) quickExtractActionsBtn.disabled = false;
        if (nerLoadingIndicator) nerLoadingIndicator.style.display = 'none';
    }
}

if (extractActionsBtn) {
    extractActionsBtn.addEventListener('click', triggerExtractActions);
}
if (quickExtractActionsBtn) {
    quickExtractActionsBtn.addEventListener('click', triggerExtractActions);
}

// 3. Lưu cập nhật một Action Item trực tiếp từ bảng (inline edit)
window.saveActionItem = async function(actionId) {
    const assigneeInput = document.getElementById(`actionAssignee_${actionId}`);
    const taskInput = document.getElementById(`actionTask_${actionId}`);
    const dateInput = document.getElementById(`actionDate_${actionId}`);
    const statusSelect = document.getElementById(`actionStatus_${actionId}`);

    if (!taskInput || !taskInput.value.trim()) {
        alert('Nội dung công việc không được để trống!');
        if (taskInput) taskInput.focus();
        return;
    }

    const payload = {
        assignee: assigneeInput ? assigneeInput.value.trim() : 'Chưa phân công',
        task: taskInput.value.trim(),
        deadline_date: dateInput && dateInput.value ? dateInput.value : null,
        status: statusSelect ? statusSelect.value : 'TODO'
    };

    try {
        const response = await fetch(`${API_BASE}/api/action-items/${actionId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const resJson = await response.json();
        if (!response.ok) {
            throw new Error(formatApiError(resJson, 'Không thể cập nhật công việc.'));
        }

        // Đổi màu nền xanh nhạt báo hiệu đã lưu thành công
        const row = document.getElementById(`actionRow_${actionId}`);
        if (row) {
            row.style.transition = 'background 0.3s';
            row.style.background = '#dcfce7';
            setTimeout(() => {
                row.style.background = '';
            }, 1000);
        }

        showStatus(`✓ Đã lưu thay đổi cho công việc #${actionId}!`, 'success');
    } catch (err) {
        alert(`Lỗi khi lưu: ${err.message}`);
    }
};

// 4. Xóa một Action Item
window.deleteActionItem = async function(actionId) {
    if (!confirm(`Bạn có chắc chắn muốn xóa việc cần làm #${actionId}?`)) return;

    try {
        const response = await fetch(`${API_BASE}/api/action-items/${actionId}`, {
            method: 'DELETE'
        });

        const resJson = await response.json();
        if (!response.ok) {
            throw new Error(formatApiError(resJson, 'Không thể xóa công việc.'));
        }

        const row = document.getElementById(`actionRow_${actionId}`);
        if (row) row.remove();

        // Cập nhật lại số lượng
        const remainingRows = actionItemsTableBody.querySelectorAll('tr').length;
        if (actionItemsCountBadge) {
            actionItemsCountBadge.textContent = `${remainingRows} việc`;
        }
        if (remainingRows === 0 && actionItemsEmptyHint) {
            actionItemsEmptyHint.style.display = 'block';
        }

        showStatus(`✓ Đã xóa việc cần làm #${actionId} thành công.`, 'success');
    } catch (err) {
        alert(`Lỗi khi xóa: ${err.message}`);
    }
};

// 5. Thêm việc cần làm thủ công
if (addManualActionBtn) {
    addManualActionBtn.addEventListener('click', () => {
        if (!currentMeetingId) {
            showStatus('Vui lòng chọn hoặc tải lên một cuộc họp trước!', 'error');
            return;
        }
        manualActionBox.style.display = manualActionBox.style.display === 'none' ? 'block' : 'none';
        if (manualActionBox.style.display === 'block') {
            manualAssignee.focus();
        }
    });
}

if (cancelManualActionBtn) {
    cancelManualActionBtn.addEventListener('click', () => {
        manualActionBox.style.display = 'none';
        manualActionForm.reset();
    });
}

if (manualActionForm) {
    manualActionForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!currentMeetingId) {
            showStatus('Vui lòng chọn một cuộc họp trước!', 'error');
            return;
        }

        const payload = {
            assignee: manualAssignee.value.trim() || 'Chưa phân công',
            task: manualTask.value.trim(),
            deadline_date: manualDeadlineDate.value || null,
            status: manualStatus.value || 'TODO'
        };

        if (!payload.task) {
            alert('Vui lòng nhập nội dung công việc!');
            manualTask.focus();
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/api/meetings/${currentMeetingId}/action-items`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const resJson = await response.json();
            if (!response.ok) {
                throw new Error(formatApiError(resJson, 'Không thể thêm công việc.'));
            }

            manualActionForm.reset();
            manualActionBox.style.display = 'none';

            // Tải lại chi tiết cuộc họp để cập nhật bảng đầy đủ
            loadMeetingDetails(currentMeetingId);
            showStatus(`✓ Đã thêm việc cần làm mới thành công!`, 'success');
        } catch (err) {
            alert(`Lỗi khi thêm: ${err.message}`);
        }
    });
}
