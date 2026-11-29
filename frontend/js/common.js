// ==================== CẤU HÌNH DÙNG CHUNG TOÀN HỆ THỐNG ====================
const API_BASE = /^https?:$/.test(window.location.protocol) ? window.location.origin : 'http://127.0.0.1:8000';

// ==================== QUẢN LÝ PHIÊN ĐĂNG NHẬP (SESSION) ====================
function getCurrentUser() {
    const raw = sessionStorage.getItem('meeting_ai_user');
    if (!raw) return null;
    try {
        return JSON.parse(raw);
    } catch (e) {
        sessionStorage.removeItem('meeting_ai_user');
        return null;
    }
}

function setCurrentUser(user) {
    if (user) {
        sessionStorage.setItem('meeting_ai_user', JSON.stringify(user));
    } else {
        sessionStorage.removeItem('meeting_ai_user');
    }
}

function clearSession() {
    sessionStorage.removeItem('meeting_ai_user');
    sessionStorage.removeItem('last_upload_result');
}

// ==================== KIỂM TRA PHÂN QUYỀN (AUTH GUARD) ====================
function requireAuth(allowedRoles = null) {
    const user = getCurrentUser();
    if (!user) {
        window.location.href = 'login.html';
        return null;
    }

    if (allowedRoles && allowedRoles.length > 0) {
        if (!allowedRoles.includes(user.role)) {
            // Nếu không đủ quyền, điều hướng về trang phù hợp
            if (user.role === 'admin') {
                window.location.href = 'admin.html';
            } else {
                window.location.href = 'workspace.html';
            }
            return null;
        }
    }

    return user;
}

// ==================== KHỞI TẠO THANH ĐIỀU HƯỚNG NAVBAR ====================
function initNavbar(activePage = 'workspace') {
    const user = getCurrentUser();
    const navUserSection = document.getElementById('navUserSection');
    const navUserGreeting = document.getElementById('navUserGreeting');
    const navRoleBadge = document.getElementById('navRoleBadge');
    const navAdminSwitchBtn = document.getElementById('navAdminSwitchBtn');
    const navWorkspaceSwitchBtn = document.getElementById('navWorkspaceSwitchBtn');
    const logoutBtn = document.getElementById('logoutBtn');

    if (!user) {
        if (navUserSection) navUserSection.style.display = 'none';
        return;
    }

    if (navUserSection) navUserSection.style.display = 'flex';

    if (navUserGreeting) {
        navUserGreeting.textContent = `Xin chào, ${user.fullname || user.username}`;
    }

    if (navRoleBadge) {
        if (user.role === 'admin') {
            navRoleBadge.textContent = 'Quản Trị Viên (Admin)';
            navRoleBadge.className = 'badge badge-admin';
        } else {
            navRoleBadge.textContent = 'Thành Viên (User)';
            navRoleBadge.className = 'badge badge-user';
        }
    }

    const navPhase123Btn = document.getElementById('navPhase123Btn');
    const navPhase4Btn = document.getElementById('navPhase4Btn');

    if (navPhase123Btn) {
        navPhase123Btn.style.display = 'inline-flex';
        if (activePage === 'workspace' || activePage === 'phase123') {
            navPhase123Btn.classList.add('btn-primary');
        } else {
            navPhase123Btn.classList.remove('btn-primary');
        }
        navPhase123Btn.onclick = () => {
            window.location.href = 'workspace.html';
        };
    }

    if (navPhase4Btn) {
        navPhase4Btn.style.display = 'inline-flex';
        if (activePage === 'summary' || activePage === 'phase4') {
            navPhase4Btn.classList.add('btn-primary');
        } else {
            navPhase4Btn.classList.remove('btn-primary');
        }
        navPhase4Btn.onclick = () => {
            const mid = sessionStorage.getItem('meeting_ai_current_id');
            window.location.href = mid ? `summary.html?meeting_id=${mid}` : 'summary.html';
        };
    }

    // Nút chuyển hướng giữa Workspace và Admin
    if (user.role === 'admin') {
        if (navAdminSwitchBtn) {
            navAdminSwitchBtn.style.display = 'inline-block';
            if (activePage === 'admin') {
                navAdminSwitchBtn.classList.add('btn-primary');
            } else {
                navAdminSwitchBtn.classList.remove('btn-primary');
            }
            navAdminSwitchBtn.onclick = () => {
                window.location.href = 'admin.html';
            };
        }

        if (navWorkspaceSwitchBtn) {
            navWorkspaceSwitchBtn.style.display = 'inline-block';
            if (activePage === 'workspace') {
                navWorkspaceSwitchBtn.classList.add('btn-primary');
            } else {
                navWorkspaceSwitchBtn.classList.remove('btn-primary');
            }
            navWorkspaceSwitchBtn.onclick = () => {
                window.location.href = 'workspace.html';
            };
        }
    } else {
        if (navAdminSwitchBtn) navAdminSwitchBtn.style.display = 'none';
        if (navWorkspaceSwitchBtn) navWorkspaceSwitchBtn.style.display = 'none';
    }

    // Nút đăng xuất
    if (logoutBtn) {
        logoutBtn.onclick = () => {
            clearSession();
            window.location.href = 'login.html';
        };
    }
}

// ==================== CÁC HÀM TIỆN ÍCH DÙNG CHUNG ====================
function formatTime(seconds) {
    if (isNaN(seconds) || seconds === null) return "00:00";
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

function formatApiError(resData, fallback = 'Đã có lỗi xảy ra.') {
    if (!resData) return fallback;
    if (typeof resData.detail === 'string') return resData.detail;
    if (Array.isArray(resData.detail)) {
        return resData.detail.map(d => `${d.loc ? d.loc.slice(-1) : ''}: ${d.msg}`).join(', ');
    }
    return resData.message || fallback;
}


// Single agreed summary model for all main workspace actions.
window.MEETING_SUMMARY_CONFIG=Object.freeze({method:'method_c_guided',classifier_type:'trained',
    device:'cpu',use_vit5:false,allow_fallback:false,allow_draft_classifier:true});
