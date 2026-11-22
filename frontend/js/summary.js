// Phase 4 only. Earlier upload/transcription/action UI stays in workspace.js.
(() => {
    const byId = id => document.getElementById(id);
    const api = window.PHASE4_API_BASE || API_BASE;
    let meetingId = null, detail = null, newestRunId = null, generationBusy = false, serial = 0;
    const methodNames = {
        method_a_textrank: 'A · TextRank trích xuất', method_b_vit5: 'B · ViT5 toàn văn',
        method_c_guided: 'Phân loại câu', method_c_guided_vit5: 'C · Chọn nội dung + ViT5',
        method_c_extractive_guided: 'Biên bản trích nguồn', pending: 'Đang xử lý'
    };
    const show = (id, visible) => { if (byId(id)) byId(id).style.display = visible ? 'block' : 'none'; };
    const text = (id, value) => { if (byId(id)) byId(id).textContent = value || ''; };
    function status(message, error = false) { text('summaryLocalStatus', message); byId('summaryLocalStatus').style.color = error ? '#b42318' : '#475569'; }
    async function request(url, options) {
        const response = await fetch(api + url, options);
        const data = await response.json();
        if (!response.ok) throw new Error(formatApiError(data, 'Không thực hiện được thao tác tóm tắt.'));
        return data;
    }
    function sourceLine(source) {
        const li = document.createElement('li'); li.style.marginBottom = '12px';
        const label = document.createElement('strong'); label.textContent = (source.speaker || 'Người nói') + ': ';
        const content = document.createElement('span'); content.textContent = source.text;
        li.append(label, content);
        if (Number.isFinite(source.start) && source.start >= 0) {
            const button = document.createElement('button'); button.type = 'button'; button.className = 'btn btn-sm btn-secondary';
            button.textContent = `▶ ${Math.floor(source.start / 60)}:${String(Math.floor(source.start % 60)).padStart(2, '0')}`;
            button.title = 'Nghe lại mốc của đoạn âm thanh nguồn'; button.style.marginLeft = '10px';
            button.addEventListener('click', () => { const audio = byId('audioPlayer'); if (audio && audio.src) { audio.currentTime = source.start; audio.play().catch(() => status('Bấm phát trên trình nghe để tiếp tục.')); } });
            li.append(button);
        }
        return li;
    }
    function render(data) {
        detail = data; window.dispatchEvent(new CustomEvent('summary:state',{detail:{meetingId,data}})); show('summaryContentBox', true); show('summaryEmptyHint', false);
        text('summaryDisplayText', data.effective_summary); byId('summaryEditTextarea').value = data.effective_summary;
        show('summaryDisplayText', true); show('summaryEditTextarea', false);
        show('saveSummaryEditBtn', false); show('cancelSummaryEditBtn', false); show('editSummaryToggleBtn', true);
        byId('editSummaryToggleBtn').disabled = newestRunId !== null && data.run_id !== newestRunId;
        byId('editSummaryToggleBtn').title = byId('editSummaryToggleBtn').disabled ? 'Chỉ sửa bản hoàn thành mới nhất' : '';
        text('summaryMetaMethod', `Yêu cầu: ${methodNames[data.requested_method] || data.requested_method} · Thực tế: ${methodNames[data.effective_method] || data.effective_method}`);
        text('summaryMetaTime', `Lần #${data.run_id} · ${data.created_at || ''}`);
        text('summaryStatusBadge',data.edited_summary?'Đã chỉnh sửa':'Cần kiểm tra');
        show('summaryStaleBadge', data.is_stale); show('summaryStaleAlert', data.is_stale);
        text('summaryStaleAlert', data.is_stale ? `Cần cập nhật: ${data.stale_reason} Bản này giữ dữ liệu tại thời điểm tạo.` : '');
        show('summaryFallbackAlert', data.is_fallback); text('summaryFallbackAlert', data.fallback_reason);
        const decisions = byId('summaryDecisionsList'); decisions.replaceChildren();
        (data.decisions || []).forEach(item => decisions.append(sourceLine(item)));
        show('summaryNoDecisionsHint', !(data.decisions || []).length);
        const actions = byId('summaryActionItemsDisplay'); actions.replaceChildren();
        if (!(data.action_items || []).length) actions.textContent = 'Chưa có công việc từ phần 3 tại thời điểm tạo.';
        for (const action of data.action_items || []) { const item = document.createElement('p'); item.textContent = `${action.assignee || 'Chưa phân công'}: ${action.task} · Hạn: ${action.deadline_date || action.deadline_raw || 'Chưa xác định'} · ${action.status}`; actions.append(item); }
        show('summaryLegacyGenerated', Boolean(data.generated_summary));
        text('summaryGeneratedText', data.generated_summary || 'Lần này không chạy mô hình sinh văn bản.');
        text('summaryGroundingInfo', data.grounding_check?.surface_flags_detected ? 'Có tín hiệu thông tin cần đối chiếu thêm. Bộ kiểm tra này không xác minh đúng/sai toàn bộ bản sinh.' : 'Bản sinh chưa được xác minh. Không có cảnh báo tự động không đồng nghĩa nội dung đúng.');
        const sources = byId('summarySourceList'); sources.replaceChildren();
        (data.source_units || []).forEach(source => sources.append(sourceLine(source)));
        const stateNames = {not_used:'không dùng',rules_unvalidated:'bộ luật thử nghiệm, chưa nghiệm thu',experimental_draft:'mô hình học từ nhãn nháp',human_reviewed_training_not_quality_certified:'mô hình học từ nhãn đã duyệt, chưa chứng nhận chất lượng'};
        const classifierNames = {tfidf_multinomial_lr:'TF-IDF + Logistic Regression',tfidf_linear_svm:'TF-IDF + Linear SVM',tfidf_multinomial_nb:'TF-IDF + Naive Bayes'};
        const classifier = data.metrics?.classifier;
        const modelLabel = classifier ? `${classifierNames[classifier.kind] || classifier.kind} (${classifier.candidate || ''}, train ${classifier.train_units} câu)` : 'Bộ phân loại';
        text('summaryClassifierInfo', `${modelLabel}: ${stateNames[data.classifier_state] || 'chưa xác định'}. Bản trích có nguồn vẫn có thể chứa quyết định đã bị thay/hủy.`);
        if (byId('summaryHistorySelect')) byId('summaryHistorySelect').value = String(data.run_id);
    }
    async function history(id, ticket) {
        const response = await request(`/api/meetings/${id}/summary-runs`);
        if (ticket !== serial) return;
        const rows = response.data || [], completed = rows.filter(row => row.status === 'COMPLETED');
        newestRunId = completed[0]?.run_id || null;
        const select = byId('summaryHistorySelect'); select.replaceChildren();
        for (const row of completed) { const option = document.createElement('option'); option.value = row.run_id; option.textContent = `#${row.run_id} · ${methodNames[row.effective_method] || row.effective_method} · ${row.created_at || ''}${row.has_edits ? ' · Đã sửa' : ''}`; select.append(option); }
        text('summaryAttemptInfo', rows[0]?.status === 'FAILED' ? `Lần chạy gần nhất #${rows[0].run_id} thất bại: ${rows[0].error_message}. Bản hoàn thành trước đó được giữ.` : rows[0]?.status === 'RUNNING' ? 'Có lần chạy đang xử lý.' : '');
    }
    async function open(id, runId = null) {
        meetingId = id; detail = null; const ticket = ++serial; status('Đang tải bản tóm tắt...');
        try {
            await history(id, ticket);
            const data = await request(`/api/meetings/${id}/summary${runId ? '?run_id=' + runId : ''}`);
            if (ticket !== serial) return; render(data); status('');
        } catch (error) { if (ticket !== serial) return; detail=null;window.dispatchEvent(new CustomEvent('summary:state',{detail:{meetingId:id,data:null}})); show('summaryContentBox', false); show('summaryEmptyHint', true); status(error.message, true); }
    }
    byId('generateSummaryBtn')?.addEventListener('click', async () => {
        if (!meetingId || generationBusy) return;
        generationBusy = true; const id = meetingId, ticket = serial;
        byId('generateSummaryBtn').disabled = true; show('summaryLoadingIndicator', true); status('Đang tạo tóm tắt...');
        try {
            const data = await request(`/api/meetings/${id}/summarize`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(window.MEETING_SUMMARY_CONFIG)});
            if (ticket !== serial) return;
            await history(id, ticket); if (ticket !== serial) return; render(data); status(data.is_fallback ? 'Đã tạo bản trích xuất dự phòng; lần này không sinh bằng ViT5.' : 'Đã lưu tóm tắt. Hãy đối chiếu nội dung và câu nguồn.');
        } catch (error) { if (ticket === serial) { status(error.message, true); await history(id, ticket).catch(() => {}); } }
        finally { generationBusy = false; byId('generateSummaryBtn').disabled = false; show('summaryLoadingIndicator', false); }
    });
    byId('summaryHistorySelect')?.addEventListener('change', event => open(meetingId, Number(event.target.value)));
    byId('editSummaryToggleBtn')?.addEventListener('click', () => { if (!detail) return; show('summaryDisplayText', false); show('summaryEditTextarea', true); show('editSummaryToggleBtn', false); show('saveSummaryEditBtn', true); show('cancelSummaryEditBtn', true); byId('summaryEditTextarea').focus(); });
    byId('cancelSummaryEditBtn')?.addEventListener('click', () => { if (detail) render(detail); });
    byId('saveSummaryEditBtn')?.addEventListener('click', async () => {
        if (!detail) return; const id = meetingId, runId = detail.run_id, ticket = serial;
        const value = byId('summaryEditTextarea').value.trim(); if (!value) { status('Nội dung sửa không được để trống.', true); return; }
        byId('saveSummaryEditBtn').disabled = true;
        try {
            await request(`/api/meetings/${id}/summary`, {method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({edited_summary: value, run_id: runId})});
            if (ticket === serial) { await open(id, runId); status('Đã lưu bản sửa và lịch sử; giữ nguyên bản máy sinh.'); }
        } catch (error) { if (ticket === serial) status(error.message, true); }
        finally { byId('saveSummaryEditBtn').disabled = false; }
    });
    window.phase4Summary = {open,getDetail:()=>detail,clear:()=>{serial++;meetingId=null;detail=null;newestRunId=null;byId('summaryHistorySelect').replaceChildren();show('summaryContentBox',false);show('summaryEmptyHint',true);}};
})();
