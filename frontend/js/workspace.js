// ==================== LOGIC PHÒNG LÀM VIỆC CUỘC HỌP (WORKSPACE) ====================
document.addEventListener('DOMContentLoaded', () => {
    // 1. Kiểm tra xác thực (Người dùng hoặc Admin đều có quyền vào Workspace)
    const currentUser = requireAuth();
    if (!currentUser) return;

    // 2. Khởi tạo thanh điều hướng Navbar
    initNavbar('workspace');

    // 3. DOM Elements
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

    // AI Action & Transcript
    const aiActionBox = document.getElementById('aiActionBox');
    const startAiBtn = document.getElementById('startAiBtn');
    const aiLoadingIndicator = document.getElementById('aiLoadingIndicator');
    const transcriptSection = document.getElementById('transcriptSection');
    const transcriptBadges = document.getElementById('transcriptBadges');
    const dialogueList = document.getElementById('dialogueList');

    // Action Items (Giai đoạn 3)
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

    // State nội bộ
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

    // 4. Khôi phục kết quả upload gần nhất nếu có trong Session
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

    // 5. Tải danh sách cuộc họp cá nhân
    loadUserMeetings(currentUser.id);

    if (refreshMeetingsBtn) {
        refreshMeetingsBtn.addEventListener('click', () => {
            loadUserMeetings(currentUser.id);
        });
    }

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
        formData.append('user_id', currentUser.id);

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

            aiActionBox.style.display = 'block';
            startAiBtn.textContent = '🎙️ Bắt đầu bóc băng & Nhận diện người nói';
            transcriptSection.style.display = 'none';
            actionItemsSection.style.display = 'none';

            loadUserMeetings(currentUser.id);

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

            renderTranscript(resJson.data);

            actionItemsSection.style.display = 'block';
            renderActionItems(resJson.data.actions || []);

            transcriptSection.scrollIntoView({ behavior: 'smooth' });
            loadUserMeetings(currentUser.id);

        } catch (err) {
            showStatus(`Xử lý AI thất bại: ${err.message}`, 'error');
        } finally {
            startAiBtn.disabled = false;
            aiLoadingIndicator.style.display = 'none';
        }
    });

    function renderTranscript(meetingData) {
        transcriptSection.style.display = 'block';

        const segments = meetingData.segments || [];
        const numSpeakers = meetingData.num_speakers || (new Set(segments.map(s => s.speaker))).size || 1;
        const duration = meetingData.duration_seconds || 0;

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

            // Click vào câu thoại -> audio nhảy tới đúng giây bắt đầu câu đó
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

    // Đồng bộ phát audio -> highlight câu thoại
    audioPlayer.addEventListener('timeupdate', () => {
        const currentTime = audioPlayer.currentTime;
        const bubbles = dialogueList.querySelectorAll('.dialogue-bubble');
        if (!bubbles || bubbles.length === 0) return;

        let activeFound = null;
        bubbles.forEach(b => {
            const start = parseFloat(b.dataset.start);
            const end = parseFloat(b.dataset.end);
            if (currentTime >= start && currentTime <= end) {
                activeFound = b;
            }
        });

        if (activeFound && activeFound !== lastActiveBubble) {
            highlightBubble(activeFound);
            activeFound.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            lastActiveBubble = activeFound;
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

    // ==================== GIAI ĐOẠN 3: BÓC TÁCH VIỆC CẦN LÀM (ACTION ITEMS) ====================
    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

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

    // Lưu Action Item trực tiếp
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

    // Xóa Action Item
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

    // Thêm việc thủ công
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

                loadMeetingDetails(currentMeetingId);
                showStatus(`✓ Đã thêm việc cần làm mới thành công!`, 'success');
            } catch (err) {
                alert(`Lỗi khi thêm: ${err.message}`);
            }
        });
    }

    // ==================== TẢI CHI TIẾT CUỘC HỌP & DANH SÁCH CUỘC HỌP ====================
    async function loadUserMeetings(userId) {
        if (!userId) return;
        try {
            const response = await fetch(`${API_BASE}/api/meetings/my/${userId}`);
            if (!response.ok) throw new Error('Không thể tải danh sách cuộc họp.');

            const res = await response.json();
            const meetings = res.data || [];

            if (meetings.length === 0) {
                userMeetingsList.innerHTML = `<p class="empty-hint">Chưa có cuộc họp nào được ghi lại.</p>`;
                return;
            }

            userMeetingsList.innerHTML = meetings.map(m => {
                let statusBadge = `<span class="badge badge-warning">Đang chờ</span>`;
                if (m.status === 'COMPLETED') {
                    statusBadge = `<span class="badge badge-success">✓ Đã bóc băng</span>`;
                } else if (m.status === 'PROCESSING') {
                    statusBadge = `<span class="badge badge-admin">⏳ Đang xử lý AI</span>`;
                } else if (m.status === 'FAILED') {
                    statusBadge = `<span class="badge badge-danger">Lỗi</span>`;
                }

                return `
                    <div class="user-meeting-item" onclick="loadMeetingDetails(${m.id})">
                        <div>
                            <div class="meeting-title">
                                <strong>#${m.id}</strong> - ${escapeHtml(m.title || m.filename)}
                            </div>
                            <div class="meeting-meta">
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

    window.loadMeetingDetails = async function(meetingId) {
        try {
            showStatus(`Đang mở thông tin cuộc họp #${meetingId}...`, 'info');
            const response = await fetch(`${API_BASE}/api/meetings/${meetingId}`);
            if (!response.ok) throw new Error('Không thể tải chi tiết cuộc họp.');

            const res = await response.json();
            const meeting = res.data;
            currentMeetingId = meeting.id;

            hideStatus();

            if (meeting.audio_url) {
                audioPlayer.src = `${API_BASE}${meeting.audio_url}`;
                audioPreviewSection.style.display = 'block';
                selectedFileName.textContent = `Đang nghe: ${meeting.filename} (Mã #${meeting.id})`;
            }

            renderMeetingCard({
                meeting_id: meeting.id,
                filename: meeting.filename,
                size_mb: '-',
                db_status: meeting.status,
                relative_path: meeting.audio_url ? meeting.audio_url.replace('/api/', '') : meeting.filename
            });

            if (meeting.segments && meeting.segments.length > 0) {
                renderTranscript(meeting);
                aiActionBox.style.display = 'block';
                startAiBtn.textContent = '🔄 Bóc băng lại bằng AI';

                actionItemsSection.style.display = 'block';
                renderActionItems(meeting.actions || []);

                transcriptSection.scrollIntoView({ behavior: 'smooth' });
            } else {
                aiActionBox.style.display = 'block';
                startAiBtn.textContent = '🎙️ Bắt đầu bóc băng & Nhận diện người nói';
                transcriptSection.style.display = 'none';
                actionItemsSection.style.display = 'none';
            }

        } catch (err) {
            showStatus(`Lỗi khi mở cuộc họp: ${err.message}`, 'error');
        }
    };
});

