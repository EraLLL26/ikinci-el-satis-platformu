const sellerState = {
  me: null,
  sellerId: null,
  data: null,
};

const sellerAlert = document.getElementById('seller-alert');
const sellerMissing = document.getElementById('seller-missing');
const sellerShell = document.getElementById('seller-shell');
const shareBtn = document.getElementById('share-profile-btn');
const shareStatus = document.getElementById('share-status');
const reportToggleBtn = document.getElementById('report-seller-toggle');
const reportCard = document.getElementById('report-seller-card');
const reportForm = document.getElementById('report-seller-form');
const reportAlert = document.getElementById('report-seller-alert');
const reviewCard = document.getElementById('review-card');
const reviewForm = document.getElementById('review-form');
const reviewAlert = document.getElementById('review-alert');
const reviewOrderSelect = document.getElementById('review-order-item');

function renderSellerPage(data) {
  const s = data.seller;
  document.title = s.fullName + ' - Satıcı Profili - ikinciel';
  document.getElementById('seller-avatar').textContent = (s.fullName || '?').trim().charAt(0).toUpperCase();
  document.getElementById('seller-name').textContent = s.fullName;
  document.getElementById('seller-meta').textContent = (s.city || 'Türkiye') + ' · Üyelik: ' + String(s.createdAt || '').slice(0, 10);
  document.getElementById('seller-bio').textContent = s.bio || 'Satıcı hakkında bilgisi eklememiş.';
  document.getElementById('seller-rating-pill').textContent =
    s.reviewCount > 0 ? `★ ${s.avgRating.toFixed(1)} / 5 (${s.reviewCount} değerlendirme)` : '★ Henüz puan yok';

  const isSelf = sellerState.me && sellerState.me.id === s.id;
  reportToggleBtn.hidden = Boolean(isSelf);

  const listingsEl = document.getElementById('seller-listings');
  const listings = data.listings || [];
  document.getElementById('seller-listings-count').textContent = listings.length + ' ilan';
  listingsEl.textContent = '';
  if (!listings.length) {
    listingsEl.appendChild(createEl('p', 'demo-note', 'Satıcının şu an aktif ilanı bulunmuyor.'));
  } else {
    listings.forEach((item) => {
      const row = createEl('article', 'fav-row');
      const main = createEl('div', 'fav-main');
      const titleRow = createEl('div', 'fav-title-row');
      titleRow.appendChild(createEl('h3', 'fav-title', item.title));
      titleRow.appendChild(createEl('span', 'fav-price', formatPrice(item.price)));
      main.appendChild(titleRow);

      const meta = createEl('div', 'fav-meta');
      meta.appendChild(createEl('span', 'pill-tag', item.categoryName));
      meta.appendChild(createEl('span', 'fav-meta-text', (item.city || 'Türkiye') + ' · ♥ ' + item.favoriteCount));
      main.appendChild(meta);

      const link = createEl('a', 'btn-sm', 'İlana Git');
      link.href = 'index.html?q=' + encodeURIComponent(item.title);
      row.append(main, link);
      listingsEl.appendChild(row);
    });
  }

  const ratables = data.ratableOrderItems || [];
  if (sellerState.me && ratables.length) {
    reviewCard.hidden = false;
    reviewOrderSelect.textContent = '';
    ratables.forEach((it) => {
      const opt = document.createElement('option');
      opt.value = String(it.orderItemId);
      opt.textContent = `${it.title} (${formatPrice(it.priceAtSale)})`;
      reviewOrderSelect.appendChild(opt);
    });
  } else {
    reviewCard.hidden = true;
  }

  const reviewsEl = document.getElementById('seller-reviews');
  const reviews = data.reviews || [];
  document.getElementById('seller-reviews-count').textContent = reviews.length + ' yorum';
  reviewsEl.textContent = '';
  if (!reviews.length) {
    reviewsEl.appendChild(createEl('p', 'demo-note', 'Bu satıcı için henüz değerlendirme yapılmamış.'));
  } else {
    reviews.forEach((rv) => {
      const card = createEl('article', 'review-card');
      const head = createEl('div', 'review-head');
      head.appendChild(createEl('strong', '', rv.reviewerName));
      head.appendChild(createEl('span', 'review-stars', '★ '.repeat(rv.rating).trim() + ` (${rv.rating}/5)`));
      card.appendChild(head);
      card.appendChild(createEl('div', 'hint', 'Ürün: ' + rv.listingTitle));
      if (rv.comment) card.appendChild(createEl('p', '', rv.comment));
      reviewsEl.appendChild(card);
    });
  }
}

async function loadSellerProfile() {
  hideAlert(sellerAlert);
  try {
    const data = await api('/sellers/' + sellerState.sellerId);
    sellerState.data = data;
    sellerMissing.hidden = true;
    sellerShell.hidden = false;
    renderSellerPage(data);
  } catch {
    sellerShell.hidden = true;
    sellerMissing.hidden = false;
  }
}

shareBtn.addEventListener('click', async () => {
  const url = location.href;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(url);
    }
    shareStatus.textContent = 'Profil bağlantısı kopyalandı: ' + url;
    showToast('Satıcı profili bağlantısı kopyalandı!', 'success');
  } catch {
    shareStatus.textContent = 'Bağlantı: ' + url;
    showToast('Profil bağlantısı hazır.', 'info');
  }
});

reportToggleBtn.addEventListener('click', () => {
  if (!sellerState.me) {
    showToast('Şikayet göndermek için giriş yapmalısınız.', 'error');
    setTimeout(() => { location.href = 'login.html'; }, 900);
    return;
  }
  reportCard.hidden = !reportCard.hidden;
});

reportForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(reportAlert);
  clearFieldErrors(reportForm);
  const reason = document.getElementById('report-seller-reason').value.trim();
  const btn = document.getElementById('report-seller-submit');
  btn.disabled = true;
  try {
    const res = await api('/reports', {
      method: 'POST',
      body: { reportedUserId: sellerState.sellerId, reason },
    });
    document.getElementById('report-seller-reason').value = '';
    showAlert(reportAlert, res.message || 'Şikayetiniz kaydedildi.', 'success');
    showToast(res.message || 'Bildiriminiz alındı.', 'success');
  } catch (err) {
    if (err.status === 401) { location.href = 'login.html'; return; }
    showFieldErrors(reportForm, err.errors);
    showAlert(reportAlert, err.message || 'Şikayet gönderilemedi.', 'error');
  } finally {
    btn.disabled = false;
  }
});

reviewForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(reviewAlert);
  clearFieldErrors(reviewForm);
  const btn = document.getElementById('review-submit-btn');
  btn.disabled = true;
  try {
    const body = {
      orderItemId: reviewForm.orderItemId.value,
      rating: reviewForm.rating.value,
      comment: reviewForm.comment.value.trim(),
    };
    const res = await api('/sellers/' + sellerState.sellerId + '/reviews', {
      method: 'POST',
      body,
    });
    reviewForm.comment.value = '';
    showToast('Puanınız kaydedildi!', 'success');
    await loadSellerProfile();
    showAlert(sellerAlert, res.message || 'Değerlendirmeniz kaydedildi.', 'success');
  } catch (err) {
    if (err.status === 401) { location.href = 'login.html'; return; }
    showFieldErrors(reviewForm, err.errors);
    showAlert(reviewAlert, err.message || 'Değerlendirme kaydedilemedi.', 'error');
  } finally {
    btn.disabled = false;
  }
});

(async function init() {
  sellerState.me = await renderNav();
  const rawId = new URLSearchParams(location.search).get('id');
  const parsed = rawId ? parseInt(rawId, 10) : NaN;
  if (!Number.isFinite(parsed) || parsed <= 0) {
    sellerMissing.hidden = false;
    return;
  }
  sellerState.sellerId = parsed;
  await loadSellerProfile();
})();
