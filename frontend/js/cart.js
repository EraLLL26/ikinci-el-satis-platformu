const cartState = {
  items: [],
  totalAmount: 0,
  availableCount: 0,
};

const cartListEl = document.getElementById('cart-list');
const cartEmptyEl = document.getElementById('cart-empty');
const cartCountPill = document.getElementById('cart-count-pill');
const summaryCount = document.getElementById('summary-count');
const summaryTotal = document.getElementById('summary-total');
const clearCartBtn = document.getElementById('clear-cart-btn');
const checkoutBtn = document.getElementById('checkout-btn');
const checkoutForm = document.getElementById('checkout-form');
const cartAlert = document.getElementById('cart-alert');
const checkoutAlert = document.getElementById('checkout-alert');
const ordersListEl = document.getElementById('orders-list');
const ordersCountEl = document.getElementById('orders-count');

const ORDER_STATUS_LABELS = {
  Paid: { text: 'Ödendi', cls: 'status-ok' },
  Failed: { text: 'Reddedildi', cls: 'status-err' },
  Refunded: { text: 'İade Edildi', cls: 'status-warn' },
};

function renderCart() {
  cartCountPill.textContent = String(cartState.items.length);
  summaryCount.textContent = String(cartState.availableCount);
  summaryTotal.textContent = formatPrice(cartState.totalAmount);
  clearCartBtn.disabled = cartState.items.length === 0;
  checkoutBtn.disabled = cartState.availableCount === 0;
  cartListEl.textContent = '';

  if (!cartState.items.length) {
    cartEmptyEl.hidden = false;
    return;
  }
  cartEmptyEl.hidden = true;

  cartState.items.forEach((item) => {
    const row = createEl('article', 'fav-row' + (item.isAvailable ? '' : ' cart-unavailable'));

    const visual = getCategoryVisual(item);
    const thumb = createEl('div', 'fav-thumb');
    thumb.style.background = visual.bg;
    if (item.imageUrl) {
      const img = document.createElement('img');
      img.src = item.imageUrl;
      img.alt = item.title;
      thumb.appendChild(img);
    } else {
      thumb.textContent = visual.icon;
    }

    const main = createEl('div', 'fav-main');
    const titleRow = createEl('div', 'fav-title-row');
    titleRow.appendChild(createEl('h3', 'fav-title', item.title));
    titleRow.appendChild(createEl('span', 'fav-price', formatPrice(item.price)));
    main.appendChild(titleRow);

    const meta = createEl('div', 'fav-meta');
    meta.appendChild(createEl('span', 'pill-tag', item.categoryName));
    if (item.condition && CONDITION_LABELS[item.condition]) {
      meta.appendChild(createEl('span', 'pill-tag pill-muted', CONDITION_LABELS[item.condition]));
    }
    if (!item.isAvailable) {
      meta.appendChild(createEl('span', 'status-pill status-err', 'Satışta Değil'));
    }
    meta.appendChild(createEl('span', 'fav-meta-text', (item.city || 'Türkiye') + ' · Satıcı: ' + item.sellerName));
    main.appendChild(meta);

    const actions = createEl('div', 'fav-row-actions');
    const rmBtn = createEl('button', 'btn-remove-fav', 'Çıkar');
    rmBtn.type = 'button';
    rmBtn.addEventListener('click', () => removeCartItem(item.id));
    actions.appendChild(rmBtn);

    row.append(thumb, main, actions);
    cartListEl.appendChild(row);
  });
}

function renderOrders(orders) {
  ordersCountEl.textContent = orders.length + ' sipariş';
  ordersListEl.textContent = '';

  if (!orders.length) {
    const p = createEl('p', 'demo-note', 'Henüz tamamlanmış bir siparişiniz bulunmuyor.');
    ordersListEl.appendChild(p);
    return;
  }

  orders.forEach((o) => {
    const card = createEl('article', 'order-card');
    const head = createEl('div', 'order-head');
    head.appendChild(createEl('strong', '', 'Sipariş #' + o.orderId));
    const st = ORDER_STATUS_LABELS[o.paymentStatus] || { text: o.paymentStatus, cls: 'status-warn' };
    head.appendChild(createEl('span', 'status-pill ' + st.cls, st.text));
    head.appendChild(createEl('span', 'order-total', formatPrice(o.totalAmount)));
    card.appendChild(head);

    if (o.items && o.items.length) {
      const ul = createEl('ul', 'order-items-list');
      o.items.forEach((it) => {
        const li = createEl('li', '', `${it.title} (${it.categoryName}) — ${formatPrice(it.priceAtSale)}`);
        ul.appendChild(li);
      });
      card.appendChild(ul);
    } else {
      card.appendChild(createEl('p', 'hint', 'Ödeme reddedildiği için ürün çıkışı yapılmadı.'));
    }

    ordersListEl.appendChild(card);
  });
}

async function loadCart() {
  hideAlert(cartAlert);
  try {
    const data = await api('/cart');
    cartState.items = data.items || [];
    cartState.totalAmount = data.totalAmount || 0;
    cartState.availableCount = data.availableCount || 0;
    renderCart();
  } catch (err) {
    if (err.status === 401) { location.href = 'login.html'; return; }
    showAlert(cartAlert, err.message || 'Sepet yüklenemedi.', 'error');
  }
}

async function loadOrders() {
  try {
    const data = await api('/orders');
    renderOrders(data.orders || []);
  } catch (err) {
    if (err.status === 401) { location.href = 'login.html'; return; }
  }
}

async function removeCartItem(listingId) {
  hideAlert(cartAlert);
  try {
    await api('/cart/' + listingId, { method: 'DELETE' });
    showToast('İlan sepetten çıkarıldı.', 'info');
    await loadCart();
  } catch (err) {
    showAlert(cartAlert, err.message || 'Çıkarma başarısız.', 'error');
  }
}

clearCartBtn.addEventListener('click', async () => {
  hideAlert(cartAlert);
  try {
    await api('/cart', { method: 'DELETE' });
    showToast('Sepet temizlendi.', 'info');
    await loadCart();
  } catch (err) {
    showAlert(cartAlert, err.message || 'Sepet temizlenemedi.', 'error');
  }
});

checkoutForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(checkoutAlert);
  clearFieldErrors(checkoutForm);

  const body = {
    cardHolder: checkoutForm.cardHolder.value,
    cardNumber: checkoutForm.cardNumber.value,
    expiry: checkoutForm.expiry.value,
    cvv: checkoutForm.cvv.value,
    shippingAddress: checkoutForm.shippingAddress.value,
    simulateResult: checkoutForm.simulateResult.value,
  };

  checkoutBtn.disabled = true;
  try {
    const res = await api('/cart/checkout', { method: 'POST', body });
    showAlert(
      checkoutAlert,
      `${res.message} Sipariş No: #${res.orderId} · Tutar: ${formatPrice(res.totalAmount)}`,
      'success'
    );
    checkoutForm.reset();
    await loadCart();
    await loadOrders();
  } catch (err) {
    if (err.status === 401) { location.href = 'login.html'; return; }
    showFieldErrors(checkoutForm, err.errors);
    showAlert(checkoutAlert, err.message || 'Ödeme tamamlanamadı.', 'error');
    if (err.status === 402) {
      await loadOrders();
    }
  } finally {
    checkoutBtn.disabled = cartState.availableCount === 0;
  }
});

(async function init() {
  const me = await renderNav();
  if (!me) {
    location.href = 'login.html';
    return;
  }
  if (me.fullName) {
    checkoutForm.cardHolder.value = me.fullName;
  }
  await Promise.all([loadCart(), loadOrders()]);
})();
