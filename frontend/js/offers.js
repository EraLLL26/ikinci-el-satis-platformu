const offersState = {
  activeTab: 'received',
  received: [],
  sent: [],
};

const offersAlert = document.getElementById('offers-alert');
const receivedListEl = document.getElementById('received-list');
const receivedEmptyEl = document.getElementById('received-empty');
const sentListEl = document.getElementById('sent-list');
const sentEmptyEl = document.getElementById('sent-empty');
const receivedCountPill = document.getElementById('received-count-pill');
const sentCountPill = document.getElementById('sent-count-pill');

const OFFER_STATUS_META = {
  Pending: { text: 'Beklemede', cls: 'status-warn' },
  Accepted: { text: 'Kabul Edildi', cls: 'status-ok' },
  Rejected: { text: 'Reddedildi', cls: 'status-err' },
};

function switchOfferTab(tab) {
  offersState.activeTab = tab;
  document.querySelectorAll('.admin-tab').forEach((b) => {
    b.classList.toggle('active', b.dataset.tab === tab);
  });
  document.getElementById('pane-received').hidden = tab !== 'received';
  document.getElementById('pane-sent').hidden = tab !== 'sent';
}

async function respondOffer(offerId, status) {
  hideAlert(offersAlert);
  try {
    const res = await api('/offers/' + offerId + '/respond', {
      method: 'PUT',
      body: { status },
    });
    showToast(res.message || 'İşlem tamamlandı.', 'success');
    await loadOffers();
    showAlert(offersAlert, res.message || 'Teklif yanıtlandı.', 'success');
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(offersAlert, err.message || 'Teklif yanıtlanamadı.', 'error');
  }
}

function renderOfferList(listEl, emptyEl, items, isReceived) {
  listEl.textContent = '';
  if (!items.length) {
    emptyEl.hidden = false;
    return;
  }
  emptyEl.hidden = true;

  items.forEach((o) => {
    const row = createEl('article', 'fav-row');
    const main = createEl('div', 'fav-main');

    const titleRow = createEl('div', 'fav-title-row');
    titleRow.appendChild(createEl('h3', 'fav-title', o.listingTitle));
    titleRow.appendChild(createEl('span', 'fav-price', 'Teklif: ' + formatPrice(o.offeredPrice)));
    main.appendChild(titleRow);

    const meta = createEl('div', 'fav-meta');
    const st = OFFER_STATUS_META[o.status] || { text: o.status, cls: 'status-muted' };
    meta.appendChild(createEl('span', 'status-pill ' + st.cls, st.text));
    meta.appendChild(createEl('span', 'fav-meta-text', 'İlan Fiyatı: ' + formatPrice(o.listingPrice)));
    meta.appendChild(
      createEl(
        'span',
        'fav-meta-text',
        isReceived ? 'Teklif Veren: ' + o.buyerName : 'Satıcı: ' + o.sellerName
      )
    );
    main.appendChild(meta);

    row.appendChild(main);

    if (isReceived && o.status === 'Pending') {
      const actions = createEl('div', 'fav-row-actions');
      const acceptBtn = createEl('button', 'btn-sm btn-sm-ok', 'Kabul Et');
      acceptBtn.type = 'button';
      acceptBtn.addEventListener('click', () => respondOffer(o.offerId, 'Accepted'));

      const rejectBtn = createEl('button', 'btn-sm btn-sm-danger', 'Reddet');
      rejectBtn.type = 'button';
      rejectBtn.addEventListener('click', () => respondOffer(o.offerId, 'Rejected'));

      actions.append(acceptBtn, rejectBtn);
      row.appendChild(actions);
    }

    listEl.appendChild(row);
  });
}

async function loadOffers() {
  hideAlert(offersAlert);
  try {
    const [rec, sent] = await Promise.all([api('/offers/received'), api('/offers/sent')]);
    offersState.received = rec.offers || [];
    offersState.sent = sent.offers || [];
    receivedCountPill.textContent = '(' + offersState.received.length + ')';
    sentCountPill.textContent = '(' + offersState.sent.length + ')';
    renderOfferList(receivedListEl, receivedEmptyEl, offersState.received, true);
    renderOfferList(sentListEl, sentEmptyEl, offersState.sent, false);
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(offersAlert, err.message || 'Teklifler yüklenemedi.', 'error');
  }
}

document.querySelectorAll('.admin-tab').forEach((btn) => {
  btn.addEventListener('click', () => switchOfferTab(btn.dataset.tab));
});

(async function init() {
  const me = await renderNav();
  if (!me) {
    location.href = 'login.html';
    return;
  }
  await loadOffers();
})();
