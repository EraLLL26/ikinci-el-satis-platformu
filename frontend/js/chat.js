const chatState = {
  me: null,
  conversations: [],
  activeId: null,
  messages: [],
};

const chatAlert = document.getElementById('chat-alert');
const chatEmpty = document.getElementById('chat-empty');
const chatShell = document.getElementById('chat-shell');
const convTotalPill = document.getElementById('conv-total-pill');
const convListEl = document.getElementById('conv-list');
const threadTitleEl = document.getElementById('thread-title');
const threadSubtitleEl = document.getElementById('thread-subtitle');
const threadSellerLink = document.getElementById('thread-seller-link');
const chatMessagesEl = document.getElementById('chat-messages');
const chatSendForm = document.getElementById('chat-send-form');
const chatInput = document.getElementById('chat-input');
const chatSendBtn = document.getElementById('chat-send-btn');

function renderConversations() {
  convTotalPill.textContent = String(chatState.conversations.length);
  convListEl.textContent = '';

  if (!chatState.conversations.length) {
    chatEmpty.hidden = false;
    chatShell.hidden = true;
    return;
  }
  chatEmpty.hidden = true;
  chatShell.hidden = false;

  chatState.conversations.forEach((c) => {
    const btn = createEl('button', 'chat-conv-item' + (c.conversationId === chatState.activeId ? ' active' : ''));
    btn.type = 'button';
    btn.appendChild(createEl('span', 'chat-conv-title', c.otherUserName + ' · ' + c.listingTitle));
    btn.appendChild(createEl('span', 'chat-conv-meta', formatPrice(c.listingPrice) + ' · ' + c.messageCount + ' mesaj'));
    btn.appendChild(createEl('span', 'chat-conv-preview', c.lastMessage || 'Henüz mesaj yok — ilk mesajı yazın'));
    btn.addEventListener('click', () => openConversation(c.conversationId));
    convListEl.appendChild(btn);
  });
}

function renderMessages(conv) {
  threadTitleEl.textContent = conv.listingTitle + ' (' + formatPrice(conv.listingPrice) + ')';
  threadSubtitleEl.textContent = 'Karşı Taraf: ' + conv.otherUserName;
  threadSellerLink.href = 'seller.html?id=' + encodeURIComponent(conv.otherUserId);
  threadSellerLink.hidden = false;

  chatMessagesEl.textContent = '';
  if (!chatState.messages.length) {
    chatMessagesEl.appendChild(createEl('p', 'demo-note', 'Henüz mesaj yok. Aşağıdan ilk mesajı gönderebilirsiniz.'));
    return;
  }

  chatState.messages.forEach((m) => {
    const bubble = createEl('div', 'chat-bubble' + (m.isMine ? ' chat-bubble-mine' : ''));
    bubble.appendChild(createEl('div', 'chat-bubble-meta', m.senderName));
    bubble.appendChild(createEl('div', '', m.body));
    chatMessagesEl.appendChild(bubble);
  });
  chatMessagesEl.scrollTop = chatMessagesEl.scrollHeight;
}

async function openConversation(convId) {
  hideAlert(chatAlert);
  chatState.activeId = convId;
  renderConversations();
  try {
    const data = await api('/conversations/' + convId + '/messages');
    chatState.messages = data.messages || [];
    renderMessages(data.conversation);
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(chatAlert, err.message || 'Mesajlar yüklenemedi.', 'error');
  }
}

async function loadConversations(preferredId) {
  hideAlert(chatAlert);
  try {
    const data = await api('/conversations');
    chatState.conversations = data.conversations || [];
    if (!chatState.conversations.length) {
      renderConversations();
      return;
    }
    const targetId = preferredId && chatState.conversations.some((c) => c.conversationId === preferredId)
      ? preferredId
      : (chatState.activeId || chatState.conversations[0].conversationId);
    await openConversation(targetId);
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(chatAlert, err.message || 'Sohbetler yüklenemedi.', 'error');
  }
}

chatSendForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!chatState.activeId) return;
  const text = chatInput.value.trim();
  if (!text) {
    showAlert(chatAlert, 'Boş mesaj gönderilemez.', 'error');
    return;
  }

  chatSendBtn.disabled = true;
  hideAlert(chatAlert);
  try {
    await api('/conversations/' + chatState.activeId + '/messages', {
      method: 'POST',
      body: { body: text },
    });
    chatInput.value = '';
    await loadConversations(chatState.activeId);
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(chatAlert, err.message || 'Mesaj gönderilemedi.', 'error');
  } finally {
    chatSendBtn.disabled = false;
  }
});

(async function init() {
  const me = await renderNav();
  if (!me) {
    location.href = 'login.html';
    return;
  }
  chatState.me = me;
  const rawParam = new URLSearchParams(location.search).get('conversationId');
  const preferredId = rawParam ? parseInt(rawParam, 10) : null;
  await loadConversations(Number.isFinite(preferredId) ? preferredId : null);
})();
