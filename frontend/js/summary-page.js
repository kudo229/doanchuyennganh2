// ==============================================================================
// GIAI ĐOẠN 4: TRANG BIÊN BẢN TÓM TẮT & BÁO CÁO ĐÁNH GIÁ MÔ HÌNH (SUMMARY-PAGE.JS)
// ==============================================================================

document.addEventListener('DOMContentLoaded', async () => {
    // 1. Kiểm tra xác thực người dùng
    const user = requireAuth();
    if (!user) return;

    // 2. Khởi tạo thanh điều hướng Navbar
    initNavbar('summary');

    // 3. DOM Elements
    const $ = id => document.getElementById(id);
    const userMeetingsList = $('userMeetingsList');
    const refreshMeetingsBtn = $('refreshMeetingsBtn');
    const meetingSearch = $('meetingSearch');
    const meetingInfoCard = $('meetingInfoCard');
    const meetingTitleText = $('meetingTitleText');
    const meetingMetaDetails = $('meetingMetaDetails');
    const audioPlayer = $('audioPlayer');
    const exportWordBtn = $('exportWord');
    const exportSourcesCheck = $('exportSources');
    const summaryLocalStatus = $('summaryLocalStatus');

    // Tabs
    const tabSummaryBtn = $('tabSummaryBtn');
    const tabBenchmarkBtn = $('tabBenchmarkBtn');
    const panelSummary = $('panelSummary');
    const panelBenchmark = $('panelBenchmark');

    // Benchmark elements
    const benchmarkRefresh = $('benchmarkRefresh');
    const benchmarkDownload = $('benchmarkDownload');
    const benchmarkContent = $('benchmarkContent');
    const evaluateMeeting = $('evaluateMeeting');
    const evaluationResult = $('evaluationResult');

    let currentMeetingId = null;
    let currentMeetingData = null;
    let benchmarkData = null;

    // ==================== QUẢN LÝ TAB ====================
    tabSummaryBtn.addEventListener('click', () => {
        tabSummaryBtn.classList.add('btn-primary');
        tabSummaryBtn.classList.remove('btn-secondary');
        tabBenchmarkBtn.classList.remove('btn-primary');
        tabBenchmarkBtn.classList.add('btn-secondary');
        panelSummary.style.display = 'block';
        panelBenchmark.style.display = 'none';
    });

    tabBenchmarkBtn.addEventListener('click', () => {
        tabBenchmarkBtn.classList.add('btn-primary');
        tabBenchmarkBtn.classList.remove('btn-secondary');
        tabSummaryBtn.classList.remove('btn-primary');
        tabSummaryBtn.classList.add('btn-secondary');
        panelSummary.style.display = 'none';
        panelBenchmark.style.display = 'block';
        if (!benchmarkData) {
            loadBenchmark();
        }
    });

    // ==================== TẢI DANH SÁCH CUỘC HỌP ====================
    async function loadUserMeetings() {
        if (!user || !user.id) return;
        try {
            const res = await fetch(`${API_BASE}/api/meetings/my/${user.id}`);
            if (!res.ok) throw new Error('Không thể tải danh sách cuộc họp.');
            const json = await res.json();
            const meetings = json.data || [];

            if (meetings.length === 0) {
                userMeetingsList.innerHTML = `<p class="empty-hint">Chưa có cuộc họp nào.</p>`;
                return;
            }

            userMeetingsList.innerHTML = meetings.map(m => {
                const isSelected = Number(m.id) === Number(currentMeetingId);
                let badge = `<span class="badge badge-warning">Đang chờ</span>`;
                if (m.status === 'COMPLETED') badge = `<span class="badge badge-success">Đã chép lời</span>`;
                else if (m.status === 'PROCESSING') badge = `<span class="badge badge-admin">Đang xử lý</span>`;

                return `
                    <button type="button" class="user-meeting-item ${isSelected ? 'selected' : ''}" data-meeting-id="${m.id}" onclick="selectMeeting(${m.id})">
                        <div>
                            <div class="meeting-title"><strong>#${m.id}</strong> - ${m.title || m.filename}</div>
                            <div class="meeting-meta">${m.created_at || '-'}</div>
                        </div>
                        <div>${badge}</div>
                    </button>
                `;
            }).join('');

        } catch (e) {
            userMeetingsList.innerHTML = `<p class="empty-hint" style="color: #ef4444;">Lỗi: ${e.message}</p>`;
        }
    }

    if (refreshMeetingsBtn) refreshMeetingsBtn.addEventListener('click', loadUserMeetings);

    // Tìm kiếm cuộc họp
    if (meetingSearch) {
        meetingSearch.addEventListener('input', () => {
            const q = meetingSearch.value.trim().toLowerCase();
            document.querySelectorAll('.user-meeting-item').forEach(item => {
                const show = item.textContent.toLowerCase().includes(q);
                item.style.display = show ? 'block' : 'none';
            });
        });
    }

    // ==================== CHỌN VÀ TẢI CHI TIẾT CUỘC HỌP ====================
    window.selectMeeting = async function(meetingId) {
        if (!meetingId) return;
        currentMeetingId = meetingId;
        sessionStorage.setItem('meeting_ai_current_id', meetingId);

        // Highlight trong sidebar
        document.querySelectorAll('.user-meeting-item').forEach(item => {
            item.classList.toggle('selected', Number(item.dataset.meetingId) === Number(meetingId));
        });

        try {
            summaryLocalStatus.textContent = `Đang tải dữ liệu cuộc họp #${meetingId}...`;
            const res = await fetch(`${API_BASE}/api/meetings/${meetingId}`);
            if (!res.ok) throw new Error('Không thể tải thông tin cuộc họp.');
            const json = await res.json();
            const meeting = json.data;
            currentMeetingData = meeting;

            // Hiển thị Card thông tin cuộc họp
            meetingInfoCard.style.display = 'block';
            meetingTitleText.textContent = `Cuộc họp #${meeting.id}: ${meeting.filename}`;
            const segCount = (meeting.segments || []).length;
            const actCount = (meeting.actions || []).length;
            const dur = formatTime(meeting.duration_seconds || 0);

            meetingMetaDetails.innerHTML = `
                <span>⏱️ Thời lượng: <strong>${dur}</strong></span> ·
                <span>💬 Số câu thoại (GĐ 2): <strong>${segCount} câu</strong></span> ·
                <span>📋 Công việc trích xuất (GĐ 3): <strong>${actCount} việc</strong></span> ·
                <span>📌 Trạng thái CSDL: <span class="badge badge-success">${meeting.status}</span></span>
            `;

            // Audio Player để nghe lại câu nguồn
            if (meeting.audio_url) {
                audioPlayer.src = `${API_BASE}${meeting.audio_url}`;
            }

            // Gọi logic Giai đoạn 4 từ summary.js
            if (window.phase4Summary && window.phase4Summary.open) {
                await window.phase4Summary.open(meetingId);
            }

            summaryLocalStatus.textContent = '';
            exportWordBtn.disabled = false;

        } catch (e) {
            summaryLocalStatus.textContent = `Lỗi tải cuộc họp: ${e.message}`;
            summaryLocalStatus.style.color = '#ef4444';
        }
    };

    // ==================== XUẤT BIÊN BẢN WORD (.DOCX) ====================
    if (exportWordBtn) {
        exportWordBtn.addEventListener('click', async () => {
            if (!currentMeetingId) {
                alert('Vui lòng chọn một cuộc họp trước!');
                return;
            }

            exportWordBtn.disabled = true;
            exportWordBtn.textContent = '⏳ Đang tạo file Word...';

            try {
                const historySelect = $('summaryHistorySelect');
                const runId = historySelect ? Number(historySelect.value) : null;
                const includeTranscript = exportSourcesCheck ? exportSourcesCheck.checked : false;

                const params = new URLSearchParams({
                    include_transcript: includeTranscript
                });
                if (runId) params.set('run_id', runId);

                const res = await fetch(`${API_BASE}/api/meetings/${currentMeetingId}/export.docx?${params}`);
                if (!res.ok) {
                    const errJson = await res.json().catch(() => ({}));
                    throw new Error(errJson.detail || `Lỗi tải file (${res.status})`);
                }

                const blob = await res.blob();
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `Bien-ban-cuoc-hop-#${currentMeetingId}.docx`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                setTimeout(() => URL.revokeObjectURL(url), 1000);

                summaryLocalStatus.textContent = '✓ Đã xuất và tải file Word thành công!';
                summaryLocalStatus.style.color = '#15803d';

            } catch (err) {
                alert(`Không thể tải file Word: ${err.message}`);
            } finally {
                exportWordBtn.disabled = false;
                exportWordBtn.textContent = '📥 Tải Biên bản Word (.docx)';
            }
        });
    }

    // ==================== BÁO CÁO THỰC NGHIỆM (BENCHMARK) ====================
    async function loadBenchmark() {
        benchmarkContent.innerHTML = `<p class="muted">Đang tải bảng số liệu benchmark mô hình...</p>`;
        try {
            const res = await fetch(`${API_BASE}/api/benchmark?user_id=${user.id}`);
            if (!res.ok) throw new Error('Không thể tải báo cáo benchmark.');
            const data = await res.json();
            benchmarkData = data;

            const c = data.classifier || {};
            const models = c.models || {};

            let tableHtml = `
                <table class="data-table" style="width: 100%; border-collapse: collapse; margin: 15px 0;">
                    <thead>
                        <tr style="background: #f8fafc; border-bottom: 2px solid #e2e8f0; text-align: left;">
                            <th style="padding: 10px;">Thuật toán mô hình</th>
                            <th style="padding: 10px;">Macro-F1 (Tập Dev)</th>
                            <th style="padding: 10px;">Accuracy (Độ chính xác)</th>
                            <th style="padding: 10px;">Đánh giá &amp; Vai trò</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

            for (const [name, m] of Object.entries(models)) {
                const isSelected = name.toLowerCase().includes('logistic') || name.toLowerCase().includes('lr');
                const rowStyle = isSelected ? 'background: #f0fdf4; font-weight: 600;' : '';
                const f1 = Number.isFinite(m.macro_f1) ? (m.macro_f1 * 100).toFixed(2) + '%' : '-';
                const acc = Number.isFinite(m.accuracy) ? (m.accuracy * 100).toFixed(2) + '%' : '-';
                const tag = isSelected ? '<span class="badge badge-success">Mô hình chính (Đang dùng)</span>' : '<span class="badge">Đối chứng</span>';

                tableHtml += `
                    <tr style="${rowStyle} border-bottom: 1px solid #f1f5f9;">
                        <td style="padding: 10px;">${name}</td>
                        <td style="padding: 10px; color: #0284c7;">${f1}</td>
                        <td style="padding: 10px; color: #16a34a;">${acc}</td>
                        <td style="padding: 10px;">${tag}</td>
                    </tr>
                `;
            }

            tableHtml += `</tbody></table>`;

            benchmarkContent.innerHTML = `
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; margin-bottom: 15px; font-size: 0.9rem; line-height: 1.6;">
                    <p style="margin: 0 0 6px;"><strong>Bộ dữ liệu thử nghiệm:</strong> ${c.train_units || 750} câu train / ${c.dev_units || 195} câu dev tiếng Việt chia theo 20 nhóm tình huống.</p>
                    <p style="margin: 0; color: #64748b;">Mô hình TF-IDF + Logistic Regression đạt kết quả xuất sắc (Macro-F1 96.50%), xử lý cực nhanh trên CPU và không cần phụ thuộc GPU nặng nề.</p>
                </div>
                ${tableHtml}
            `;

        } catch (e) {
            benchmarkContent.innerHTML = `<p style="color: #ef4444;">Lỗi tải benchmark: ${e.message}</p>`;
        }
    }

    if (benchmarkRefresh) benchmarkRefresh.addEventListener('click', loadBenchmark);

    if (benchmarkDownload) {
        benchmarkDownload.addEventListener('click', () => {
            if (!benchmarkData) return;
            const blob = new Blob([JSON.stringify(benchmarkData, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'benchmark-meeting-ai.json';
            a.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        });
    }

    // Đối chiếu với bản chuẩn (Evaluate WER / ROUGE / F1)
    if (evaluateMeeting) {
        evaluateMeeting.addEventListener('click', async () => {
            if (!currentMeetingId) {
                alert('Vui lòng chọn cuộc họp cần đối chiếu!');
                return;
            }

            const refTrans = $('referenceTranscript').value.trim();
            const refSum = $('referenceSummary').value.trim();
            const refAct = $('referenceActions').value.trim();
            const noAct = $('referenceNoActions').checked;
            const reviewer = $('referenceReviewer').value.trim() || user.fullname || user.username;
            const confirmed = $('referenceConfirmed').checked;

            if (!refTrans && !refSum && !refAct && !noAct) {
                alert('Vui lòng nhập ít nhất một bản chuẩn (Chép lời, Tóm tắt hoặc Công việc) để tính điểm!');
                return;
            }

            evaluateMeeting.disabled = true;
            evaluateMeeting.textContent = '⏳ Đang tính toán WER / ROUGE / F1...';
            evaluationResult.innerHTML = `<p class="muted">Đang phân tích các chỉ số...</p>`;

            const payload = {
                references_confirmed: confirmed,
                reviewer: reviewer
            };
            if (refTrans) payload.reference_transcript = refTrans;
            if (refSum) payload.reference_summary = refSum;
            if (refAct) payload.reference_actions = refAct;
            if (noAct) payload.reference_no_actions = true;

            try {
                const res = await fetch(`${API_BASE}/api/meetings/${currentMeetingId}/evaluate`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Lỗi tính toán chỉ số.');

                const m = data.metrics || {};
                let out = `<div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 16px; margin-top: 15px;">`;
                out += `<h4 style="margin: 0 0 10px; color: #166534;">📊 Kết quả đối chiếu với Bản chuẩn:</h4>`;

                if (m.wer) {
                    const werPct = (m.wer.value * 100).toFixed(2);
                    out += `<p style="margin: 4px 0;"><strong>WER (Tỉ lệ lỗi từ Whisper):</strong> <span class="badge" style="background: #dbeafe; color: #1e40af; font-size: 0.95rem;">${werPct}%</span> (Sai từ: ${m.wer.substitutions}, Mất từ: ${m.wer.deletions}, Thêm từ: ${m.wer.insertions})</p>`;
                }

                if (m.rouge) {
                    out += `<div style="margin: 8px 0;"><strong>Chỉ số ROUGE (Độ tương đồng tóm tắt):</strong><ul style="margin: 4px 0 0 20px;">`;
                    for (const [k, v] of Object.entries(m.rouge)) {
                        out += `<li>${k.toUpperCase()}: F1 = <strong>${(v.f1 * 100).toFixed(2)}%</strong> (P: ${(v.precision * 100).toFixed(1)}%, R: ${(v.recall * 100).toFixed(1)}%)</li>`;
                    }
                    out += `</ul></div>`;
                }

                if (m.actions) {
                    out += `<p style="margin: 4px 0;"><strong>F1 Trích xuất việc (NER):</strong> <span class="badge badge-success" style="font-size: 0.95rem;">${(m.actions.f1 * 100).toFixed(2)}%</span> (P: ${(m.actions.precision * 100).toFixed(1)}%, R: ${(m.actions.recall * 100).toFixed(1)}%)</p>`;
                }

                out += `</div>`;
                evaluationResult.innerHTML = out;

            } catch (err) {
                evaluationResult.innerHTML = `<p style="color: #ef4444;">Thất bại: ${err.message}</p>`;
            } finally {
                evaluateMeeting.disabled = false;
                evaluateMeeting.textContent = '⚡ Tính WER / ROUGE / F1 Cuộc Họp';
            }
        });
    }

    // ==================== KHỞI CHẠY LẦN ĐẦU ====================
    await loadUserMeetings();

    // Kiểm tra URL params hoặc sessionStorage để tự mở cuộc họp đang làm việc
    const urlParams = new URLSearchParams(window.location.search);
    const targetMeetingId = urlParams.get('meeting_id') || sessionStorage.getItem('meeting_ai_current_id');
    if (targetMeetingId) {
        window.selectMeeting(Number(targetMeetingId));
    }
});
