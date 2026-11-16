// ==================== LOGIC XỬ LÝ ĐĂNG NHẬP / ĐĂNG KÝ (AUTH) ====================
document.addEventListener('DOMContentLoaded', () => {
    // Nếu người dùng đã đăng nhập, tự động chuyển đến trang tương ứng
    const existingUser = getCurrentUser();
    if (existingUser) {
        if (existingUser.role === 'admin') {
            window.location.href = 'admin.html';
        } else {
            window.location.href = 'workspace.html';
        }
        return;
    }

    const tabLoginBtn = document.getElementById('tabLoginBtn');
    const tabRegisterBtn = document.getElementById('tabRegisterBtn');
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    const authStatusMessage = document.getElementById('authStatusMessage');

    // Chuyển tab Đăng Nhập
    tabLoginBtn.addEventListener('click', () => {
        tabLoginBtn.classList.add('active');
        tabRegisterBtn.classList.remove('active');
        loginForm.style.display = 'flex';
        registerForm.style.display = 'none';
        hideAuthStatus();
    });

    // Chuyển tab Đăng Ký
    tabRegisterBtn.addEventListener('click', () => {
        tabRegisterBtn.classList.add('active');
        tabLoginBtn.classList.remove('active');
        registerForm.style.display = 'flex';
        loginForm.style.display = 'none';
        hideAuthStatus();
    });

    // Xử lý Form Đăng Ký Người Dùng Mới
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

    // Xử lý Form Đăng Nhập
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

            const user = resData.data;
            setCurrentUser(user);

            showAuthStatus(`✓ Đăng nhập thành công! Đang chuyển hướng...`, 'success');

            setTimeout(() => {
                if (user.role === 'admin') {
                    window.location.href = 'admin.html';
                } else {
                    window.location.href = 'workspace.html';
                }
            }, 500);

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
});

