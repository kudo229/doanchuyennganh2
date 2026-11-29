// ==============================================================================
// RASA CHATBOT FRONTEND CONTROLLER (WIDGET GÓC DƯỚI BÊN PHẢI)
// Tương tác trực tiếp với API /api/chat (NLU & TF-IDF Custom Actions)
// ==============================================================================

(function() {
    // 1. Kiểm tra môi trường API_BASE
    const BASE_URL = typeof API_BASE !== 'undefined' 
        ? API_BASE 
        : (/^https?:$/.test(window.location.protocol) ? window.location.origin : 'http://127.0.0.1:8000');

    // 2. Chèn cấu trúc HTML của Chatbot vào trang nếu chưa có
    function injectRasaChatWidget() {
        if (document.getElementById('rasaChatWidgetRoot')) return;

        const widgetRoot = document.createElement('div');
        widgetRoot.id = 'rasaChatWidgetRoot';
        widgetRoot.innerHTML = `
            <!-- NÚT KÍCH HOẠT NỔI Ở GÓC DƯỚI PHẢI -->
            <button id="rasaFloatingBtn" class="rasa-floating-btn" type="button" aria-label="Mở Trợ lý Cuộc họp Rasa">
                <span>🤖</span>
                <span class="rasa-online-badge" title="Rasa Bot đang sẵn sàng"></span>
                <span class="rasa-btn-tooltip">Trợ lý Cuộc họp Rasa</span>
            </button>

            <!-- CỬA SỔ KHUNG CHAT -->
            <div id="rasaChatBox" class="rasa-chat-box" role="dialog" aria-hidden="true">
                <!-- Header -->
                <div class="rasa-chat-header">
                    <div class="rasa-header-info">
                        <div class="rasa-header-avatar">🤖</div>
                        <div>
                            <h3 class="rasa-header-title">Trợ lý Cuộc họp Rasa</h3>
                            <div class="rasa-header-subtitle">
                                <span>NLU &amp; TF-IDF</span>
                                <span id="rasaMeetingContextBadge" class="context-pill">Dữ liệu mẫu</span>
                            </div>
                        </div>
                    </div>
                    <div class="rasa-header-actions">
                        <button id="rasaRefreshBtn" class="rasa-header-btn" type="button" title="Làm mới cuộc trò chuyện">↻</button>
                        <button id="rasaCloseBtn" class="rasa-header-btn" type="button" title="Đóng cửa sổ">✕</button>
                    </div>
                </div>

                <!-- Suggestions Row -->
                <div class="rasa-quick-suggestions">
                    <button class="rasa-suggestion-chip" type="button" data-query="Thảo làm việc gì?">💬 Thảo làm gì?</button>
                    <button class="rasa-suggestion-chip" type="button" data-query="tìm đoạn nói về cấu hình máy chủ website">🔍 Tìm câu máy chủ</button>
                    <button class="rasa-suggestion-chip" type="button" data-query="tất cả việc cần làm">📋 Danh sách việc</button>
                    <button class="rasa-suggestion-chip" type="button" data-query="tóm tắt cuộc họp">📊 Tóm tắt</button>
                    <button class="rasa-suggestion-chip" type="button" data-query="hướng dẫn">❓ Trợ giúp</button>
                </div>

                <!-- Message Body -->
                <div id="rasaChatMessages" class="rasa-chat-messages">
                    <!-- Tin nhắn khởi tạo sẽ được render bởi JS -->
                </div>

                <!-- Input Footer -->
                <form id="rasaChatForm" class="rasa-chat-footer">
                    <input id="rasaChatInput" class="rasa-chat-input" type="text" placeholder="Hỏi về kịch bản hoặc công việc..." autocomplete="off">
                    <button id="rasaChatSendBtn" class="rasa-chat-send-btn" type="submit" title="Gửi câu hỏi">➤</button>
                </form>
            </div>
        `;
        document.body.appendChild(widgetRoot);
        initChatWidgetLogic();
    }

    // 3. Khởi tạo logic điều khiển Chatbot
    function initChatWidgetLogic() {
        const floatingBtn = document.getElementById('rasaFloatingBtn');
        const chatBox = document.getElementById('rasaChatBox');
        const closeBtn = document.getElementById('rasaCloseBtn');
        const refreshBtn = document.getElementById('rasaRefreshBtn');
        const chatForm = document.getElementById('rasaChatForm');
        const chatInput = document.getElementById('rasaChatInput');
        const chatMessages = document.getElementById('rasaChatMessages');
        const contextBadge = document.getElementById('rasaMeetingContextBadge');
        const suggestionChips = document.querySelectorAll('.rasa-suggestion-chip');

        let isChatOpen = false;

        // Xác định Meeting ID hiện tại
        function getCurrentMeetingId() {
            const fromSession = sessionStorage.getItem('meeting_ai_current_id');
            if (fromSession && !isNaN(parseInt(fromSession))) {
                return parseInt(fromSession);
            }
            if (window.meetingWorkspace && typeof window.meetingWorkspace.getMeetingId === 'function') {
                return window.meetingWorkspace.getMeetingId();
            }
            return null;
        }

        // Cập nhật nhãn ngữ cảnh cuộc họp
        function updateContextBadge() {
            const mid = getCurrentMeetingId();
            if (mid) {
                contextBadge.textContent = `Cuộc họp #${mid}`;
                contextBadge.style.background = '#10b981';
                contextBadge.style.color = '#ffffff';
            } else {
                contextBadge.textContent = 'Dữ liệu mẫu';
                contextBadge.style.background = 'rgba(255, 255, 255, 0.25)';
                contextBadge.style.color = '#e0e7ff';
            }
        }

        // Lắng nghe sự kiện mở cuộc họp từ Workspace
        window.addEventListener('meeting:opened', (e) => {
            updateContextBadge();
        });

        // Bật/tắt cửa sổ chat
        function toggleChat(forceOpen = null) {
            isChatOpen = forceOpen !== null ? forceOpen : !isChatOpen;
            if (isChatOpen) {
                chatBox.classList.add('open');
                chatBox.setAttribute('aria-hidden', 'false');
                updateContextBadge();
                setTimeout(() => chatInput.focus(), 150);
            } else {
                chatBox.classList.remove('open');
                chatBox.setAttribute('aria-hidden', 'true');
            }
        }

        floatingBtn.addEventListener('click', () => toggleChat());
        closeBtn.addEventListener('click', () => toggleChat(false));

        // Format Markdown đơn giản sang HTML an toàn
        function formatMarkdown(text) {
            if (!text) return '';
            let html = text
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;');

            // In đậm **bold**
            html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            // In nghiêng *italic*
            html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
            // Code `code`
            html = html.replace(/`(.*?)`/g, '<code style="background: rgba(0,0,0,0.06); padding: 2px 4px; border-radius: 4px; font-size: 0.82rem;">$1</code>');
            // Xuống dòng
            html = html.replace(/\n/g, '<br>');

            return html;
        }

        // Thêm tin nhắn vào khung chat
        function appendMessage(sender, text) {
            const row = document.createElement('div');
            row.className = `rasa-msg-row ${sender}`;

            const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            row.innerHTML = `
                <div class="rasa-msg-bubble">
                    ${formatMarkdown(text)}
                </div>
                <span class="rasa-msg-time">${timeStr}</span>
            `;

            chatMessages.appendChild(row);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        // Hiển thị hiệu ứng ba chấm đang gõ (Typing Indicator)
        function showTypingIndicator() {
            const typingRow = document.createElement('div');
            typingRow.id = 'rasaTypingIndicator';
            typingRow.className = 'rasa-msg-row bot';
            typingRow.innerHTML = `
                <div class="rasa-typing-indicator">
                    <span class="rasa-typing-dot"></span>
                    <span class="rasa-typing-dot"></span>
                    <span class="rasa-typing-dot"></span>
                </div>
            `;
            chatMessages.appendChild(typingRow);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        function removeTypingIndicator() {
            const el = document.getElementById('rasaTypingIndicator');
            if (el) el.remove();
        }

        // Đặt lại cuộc trò chuyện ban đầu
        function resetChat() {
            chatMessages.innerHTML = '';
            const mid = getCurrentMeetingId();
            const introMeeting = mid ? `cho cuộc họp **#${mid}**` : `cho dữ liệu cuộc họp`;
            appendMessage('bot', 
                `👋 **Xin chào! Tôi là Trợ lý Cuộc họp Rasa.**\n\n` +
                `Tôi sẵn sàng hỗ trợ bạn ${introMeeting}:\n` +
                `• 🔍 **Tìm kiếm kịch bản (TF-IDF & Cosine)**: Hỏi về nội dung thoại theo chủ đề.\n` +
                `• 📋 **Tra cứu công việc**: Hỏi ai làm gì, deadline khi nào.\n\n` +
                `Bạn có thể thử bấm các gợi ý nhanh phía trên hoặc gõ câu hỏi nhé!`
            );
        }

        refreshBtn.addEventListener('click', resetChat);

        // Gửi tin nhắn tới Backend FastAPI
        async function sendMessage(text) {
            const cleanText = (text || '').trim();
            if (!cleanText) return;

            appendMessage('user', cleanText);
            chatInput.value = '';
            showTypingIndicator();

            const meetingId = getCurrentMeetingId();

            try {
                const response = await fetch(`${BASE_URL}/api/chat`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        message: cleanText,
                        meeting_id: meetingId
                    })
                });

                removeTypingIndicator();

                if (!response.ok) {
                    throw new Error(`Mã lỗi máy chủ: ${response.status}`);
                }

                const resData = await response.json();
                appendMessage('bot', resData.reply || 'Xin lỗi, tôi chưa hiểu rõ yêu cầu của bạn.');

            } catch (err) {
                removeTypingIndicator();
                appendMessage('bot', `⚠️ Có lỗi kết nối tới máy chủ Rasa Bot: ${err.message}`);
            }
        }

        // Xử lý gửi Form
        chatForm.addEventListener('submit', (e) => {
            e.preventDefault();
            sendMessage(chatInput.value);
        });

        // Bấm vào chip gợi ý nhanh
        suggestionChips.forEach(chip => {
            chip.addEventListener('click', () => {
                const query = chip.getAttribute('data-query');
                if (query) {
                    if (!isChatOpen) toggleChat(true);
                    sendMessage(query);
                }
            });
        });

        // Khởi tạo tin nhắn chào hỏi
        resetChat();
        updateContextBadge();
    }

    // Tự động chèn khi tài liệu đã sẵn sàng
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', injectRasaChatWidget);
    } else {
        injectRasaChatWidget();
    }
})();
