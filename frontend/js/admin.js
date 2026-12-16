const adminState = {
  me: null,
  activeTab: 'users',
  users: [],
};

const adminAlert = document.getElementById('admin-alert');
const kpiGrid = document.getElementById('kpi-grid');
const usersTbody = document.getElementById('users-tbody');
const userSearchInput = document.getElementById('user-search');
const salesTbody = document.getElementById('sales-tbody');
const recentSalesTbody = document.getElementById('recent-sales-tbody');
const salesTotalPill = document.getElementById('sales-total-pill');
const bannedWordsList = document.getElementById('banned-words-list');
const bannedWordForm = document.getElementById('banned-word-form');
const newBannedWordInput = document.getElementById('new-banned-word');
const conversationsList = document.getElementById('conversations-list');
const complaintsTbody = document.getElementById('complaints-tbody');
const popularTbody = document.getElementById('popular-tbody');

const REPORT_LABELS = {
  Open: { text: 'Açık', cls: 'status-warn' },
  Reviewed: { text: 'İncelendi', cls: 'status-ok' },
  Dismissed: { text: 'Reddedildi', cls: 'status-muted' },
};

const LISTING_STATUS_LABELS = {
  Active: { text: 'Aktif', cls: 'status-ok' },
  Sold: { text: 'Satıldı', cls: 'status-warn' },
  Deleted: { text: 'Silindi', cls: 'status-err' },
};

function switchTab(tabName) {
  adminState.activeTab = tabName;
  document.querySelectorAll('.admin-tab').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.tab === tabName);
  });
  document.querySelectorAll('.admin-pane').forEach((pane) => {
    pane.hidden = pane.id !== 'pane-' + tabName;
  });
}

async function loadOverview() {
  const data = await api('/admin/overview');
  kpiGrid.textContent = '';
  const cards = [
    { label: 'Toplam Kullanıcı', value: String(data.totalUsers), sub: `${data.bannedUsers} engelli` },
    { label: 'Aktif / Satılan İlan', value: `${data.activeListings} / ${data.soldListings}`, sub: `${data.paidOrders} tamamlanan sipariş` },
    { label: 'Toplam Ciro', value: formatPrice(data.totalRevenue), sub: 'Simüle ödenen siparişler' },
    { label: 'Açık Şikayet', value: String(data.openReports), sub: 'İnceleme bekleyen' },
    { label: 'İhlalli Mesaj', value: String(data.flaggedMessages), sub: `${data.bannedWordsCount} yasaklı kelime` },
  ];
  cards.forEach((c) => {
    const el = createEl('div', 'kpi-card');
    el.appendChild(createEl('span', 'kpi-label', c.label));
    el.appendChild(createEl('strong', 'kpi-value', c.value));
    el.appendChild(createEl('small', 'kpi-sub', c.sub));
    kpiGrid.appendChild(el);
  });
}

async function loadUsers(q = '') {
  const qs = q ? '?q=' + encodeURIComponent(q) : '';
  const data = await api('/admin/users' + qs);
  adminState.users = data.users || [];
  usersTbody.textContent = '';

  adminState.users.forEach((u) => {
    const tr = document.createElement('tr');
    tr.appendChild(createEl('td', '', '#' + u.id));
    tr.appendChild(createEl('td', 'td-strong', u.fullName));
    tr.appendChild(createEl('td', '', u.email));
    tr.appendChild(createEl('td', '', u.city || '-'));

    const roleTd = document.createElement('td');
    roleTd.appendChild(createEl('span', 'pill-tag' + (u.role === 'Admin' ? '' : ' pill-muted'), u.role));
    tr.appendChild(roleTd);

    tr.appendChild(createEl('td', '', `${u.listingCount} / ${u.orderCount}`));

    const statusTd = document.createElement('td');
    statusTd.appendChild(
      createEl(
        'span',
        'status-pill ' + (u.isBanned ? 'status-err' : 'status-ok'),
        u.isBanned ? 'Engelli' : 'Aktif'
      )
    );
    if (u.isBanned && u.banReason) {
      statusTd.appendChild(createEl('div', 'hint', u.banReason));
    }
    tr.appendChild(statusTd);

    const actTd = createEl('td', 'td-actions');
    const isSelf = adminState.me && adminState.me.id === u.id;
    const banBtn = createEl(
      'button',
      u.isBanned ? 'btn-sm btn-sm-ok' : 'btn-sm btn-sm-danger',
      u.isBanned ? 'Engeli Kaldır' : 'Engelle'
    );
    banBtn.type = 'button';
    banBtn.disabled = Boolean(isSelf);
    banBtn.addEventListener('click', () => toggleUserBan(u));
    actTd.appendChild(banBtn);
    tr.appendChild(actTd);

    usersTbody.appendChild(tr);
  });
}

async function toggleUserBan(user, explicitReason) {
  hideAlert(adminAlert);
  const nextBanned = !user.isBanned;
  const banReason = nextBanned
    ? (explicitReason || 'Platform kurallarına aykırı davranış (Admin engeli)')
    : '';
  try {
    await api('/admin/users/' + user.id, {
      method: 'PUT',
      body: { isBanned: nextBanned, banReason },
    });
    showToast(
      nextBanned ? `${user.fullName} engellendi.` : `${user.fullName} engeli kaldırıldı.`,
      nextBanned ? 'info' : 'success'
    );
    await refreshAll();
  } catch (err) {
    showAlert(adminAlert, err.message || 'Kullanıcı güncellenemedi.', 'error');
  }
}

async function banUserById(userId, userName, reason) {
  hideAlert(adminAlert);
  try {
    await api('/admin/users/' + userId, {
      method: 'PUT',
      body: { isBanned: true, banReason: reason },
    });
    showToast(`${userName} yasaklı kelime ihlali nedeniyle engellendi.`, 'info');
    await refreshAll();
  } catch (err) {
    showAlert(adminAlert, err.message || 'Engelleme başarısız.', 'error');
  }
}

async function loadCategorySales() {
  const data = await api('/admin/reports/category-sales');
  salesTotalPill.textContent = `${data.totalSold} satış · ${formatPrice(data.totalRevenue)}`;
  salesTbody.textContent = '';

  const maxRev = Math.max(1, ...data.categories.map((c) => c.totalRevenue));
  data.categories.forEach((c) => {
    const tr = document.createElement('tr');
    tr.appendChild(createEl('td', 'td-strong', c.categoryName));
    tr.appendChild(createEl('td', '', String(c.soldCount)));
    tr.appendChild(createEl('td', '', formatPrice(c.totalRevenue)));
    tr.appendChild(createEl('td', '', c.soldCount ? formatPrice(c.avgPrice) : '-'));

    const barTd = document.createElement('td');
    const barWrap = createEl('div', 'bar-track');
    const barFill = createEl('div', 'bar-fill');
    const pct = data.totalRevenue > 0 ? Math.round((c.totalRevenue / maxRev) * 100) : 0;
    barFill.style.width = pct + '%';
    barWrap.appendChild(barFill);
    barTd.appendChild(barWrap);
    tr.appendChild(barTd);

    salesTbody.appendChild(tr);
  });

  recentSalesTbody.textContent = '';
  (data.recentSales || []).forEach((s) => {
    const tr = document.createElement('tr');
    tr.appendChild(createEl('td', '', '#' + s.orderId));
    tr.appendChild(createEl('td', 'td-strong', s.title));
    tr.appendChild(createEl('td', '', s.categoryName));
    tr.appendChild(createEl('td', '', s.sellerName));
    tr.appendChild(createEl('td', '', s.buyerName));
    tr.appendChild(createEl('td', '', formatPrice(s.priceAtSale)));
    recentSalesTbody.appendChild(tr);
  });
}

async function loadBannedWords() {
  const data = await api('/admin/banned-words');
  bannedWordsList.textContent = '';
  (data.words || []).forEach((w) => {
    const chip = createEl('span', 'filter-chip');
    chip.appendChild(document.createTextNode(w.word + ' '));
    const del = createEl('button', 'chip-x', '×');
    del.type = 'button';
    del.setAttribute('aria-label', w.word + ' kelimesini sil');
    del.addEventListener('click', async () => {
      try {
        await api('/admin/banned-words/' + w.id, { method: 'DELETE' });
        showToast(`"${w.word}" yasaklı kelimelerden kaldırıldı.`, 'info');
        await Promise.all([loadOverview(), loadBannedWords(), loadConversations()]);
      } catch (err) {
        showAlert(adminAlert, err.message, 'error');
      }
    });
    chip.appendChild(del);
    bannedWordsList.appendChild(chip);
  });
}

async function loadConversations() {
  const data = await api('/admin/conversations');
  conversationsList.textContent = '';

  (data.conversations || []).forEach((conv) => {
    const card = createEl('article', 'chat-card' + (conv.flaggedCount > 0 ? ' chat-has-flag' : ''));
    const head = createEl('div', 'chat-card-head');
    head.appendChild(createEl('strong', '', `${conv.listingTitle} — ${conv.buyerName} ↔ ${conv.sellerName}`));
    if (conv.flaggedCount > 0) {
      head.appendChild(createEl('span', 'status-pill status-err', `⚠ ${conv.flaggedCount} ihlal`));
    } else {
      head.appendChild(createEl('span', 'status-pill status-ok', 'Temiz'));
    }
    card.appendChild(head);

    const list = createEl('div', 'chat-messages');
    conv.messages.forEach((m) => {
      const item = createEl('div', 'chat-msg' + (m.isFlagged ? ' msg-flagged' : ''));
      const meta = createEl('div', 'chat-msg-head');
      meta.appendChild(createEl('strong', '', m.senderName));
      if (m.matchedWords && m.matchedWords.length) {
        meta.appendChild(createEl('span', 'flag-words', 'Yasaklı: ' + m.matchedWords.join(', ')));
      }
      if (m.isFlagged) {
        if (m.senderBanned) {
          meta.appendChild(createEl('span', 'status-pill status-err', 'Engellendi'));
        } else {
          const banBtn = createEl('button', 'btn-sm btn-sm-danger', 'İhlal Edeni Engelle');
          banBtn.type = 'button';
          banBtn.addEventListener('click', () =>
            banUserById(
              m.senderId,
              m.senderName,
              'Sohbette yasaklı kelime kullanımı: ' + (m.matchedWords || []).join(', ')
            )
          );
          meta.appendChild(banBtn);
        }
      }
      item.appendChild(meta);
      item.appendChild(createEl('p', 'chat-msg-body', m.body));
      list.appendChild(item);
    });
    card.appendChild(list);
    conversationsList.appendChild(card);
  });
}

async function loadComplaints() {
  const data = await api('/admin/complaints');
  complaintsTbody.textContent = '';

  (data.complaints || []).forEach((c) => {
    const tr = document.createElement('tr');
    tr.appendChild(createEl('td', '', '#' + c.reportId));
    tr.appendChild(createEl('td', '', c.reporterName));
    tr.appendChild(createEl('td', '', c.reportedUserName || '-'));
    tr.appendChild(createEl('td', '', c.reportedListingTitle || '-'));
    tr.appendChild(createEl('td', '', c.reason));

    const stTd = document.createElement('td');
    const st = REPORT_LABELS[c.status] || { text: c.status, cls: 'status-muted' };
    stTd.appendChild(createEl('span', 'status-pill ' + st.cls, st.text));
    tr.appendChild(stTd);

    const actTd = createEl('td', 'td-actions');
    const revBtn = createEl('button', 'btn-sm btn-sm-ok', 'İncelendi');
    revBtn.type = 'button';
    revBtn.disabled = c.status === 'Reviewed';
    revBtn.addEventListener('click', () => updateComplaint(c.reportId, 'Reviewed'));

    const disBtn = createEl('button', 'btn-sm', 'Reddet');
    disBtn.type = 'button';
    disBtn.disabled = c.status === 'Dismissed';
    disBtn.addEventListener('click', () => updateComplaint(c.reportId, 'Dismissed'));

    actTd.append(revBtn, disBtn);
    tr.appendChild(actTd);
    complaintsTbody.appendChild(tr);
  });
}

async function updateComplaint(reportId, status) {
  hideAlert(adminAlert);
  try {
    await api('/admin/complaints/' + reportId, { method: 'PUT', body: { status } });
    showToast('Şikayet durumu güncellendi.', 'success');
    await Promise.all([loadOverview(), loadComplaints()]);
  } catch (err) {
    showAlert(adminAlert, err.message, 'error');
  }
}

async function loadPopularListings() {
  const data = await api('/admin/popular-listings');
  popularTbody.textContent = '';

  (data.listings || []).forEach((p, idx) => {
    const tr = document.createElement('tr');
    tr.appendChild(createEl('td', 'td-strong', '#' + (idx + 1)));
    tr.appendChild(createEl('td', 'td-strong', p.title));
    tr.appendChild(createEl('td', '', p.categoryName));
    tr.appendChild(createEl('td', '', p.sellerName));
    tr.appendChild(createEl('td', '', formatPrice(p.price)));

    const stTd = document.createElement('td');
    const st = LISTING_STATUS_LABELS[p.status] || { text: p.status, cls: 'status-muted' };
    stTd.appendChild(createEl('span', 'status-pill ' + st.cls, st.text));
    tr.appendChild(stTd);

    tr.appendChild(createEl('td', '', String(p.viewCount)));
    tr.appendChild(createEl('td', 'td-fav', '♥ ' + p.favoriteCount));
    popularTbody.appendChild(tr);
  });
}

async function refreshAll() {
  await Promise.all([
    loadOverview(),
    loadUsers(userSearchInput.value.trim()),
    loadCategorySales(),
    loadBannedWords(),
    loadConversations(),
    loadComplaints(),
    loadPopularListings(),
  ]);
}

document.querySelectorAll('.admin-tab').forEach((btn) => {
  btn.addEventListener('click', () => switchTab(btn.dataset.tab));
});

userSearchInput.addEventListener('input', () => {
  loadUsers(userSearchInput.value.trim());
});

document.getElementById('admin-refresh-btn').addEventListener('click', refreshAll);

bannedWordForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(adminAlert);
  const word = newBannedWordInput.value.trim();
  if (!word) return;
  try {
    const res = await api('/admin/banned-words', { method: 'POST', body: { word } });
    newBannedWordInput.value = '';
    showToast(res.message, 'success');
    await Promise.all([loadOverview(), loadBannedWords(), loadConversations()]);
  } catch (err) {
    showAlert(adminAlert, err.message, 'error');
  }
});

document.getElementById('scan-chats-btn').addEventListener('click', async () => {
  hideAlert(adminAlert);
  try {
    const res = await api('/admin/conversations/scan', { method: 'POST' });
    showAlert(adminAlert, res.message, 'success');
    await Promise.all([loadOverview(), loadConversations()]);
  } catch (err) {
    showAlert(adminAlert, err.message, 'error');
  }
});

(async function init() {
  const me = await renderNav();
  if (!me) {
    location.href = 'login.html';
    return;
  }
  adminState.me = me;
  if (me.role !== 'Admin') {
    document.getElementById('admin-forbidden').hidden = false;
    return;
  }
  document.getElementById('admin-shell').hidden = false;
  await refreshAll();
})();
