const state = {
  q: '',
  categoryId: '',
  minPrice: '',
  maxPrice: '',
  city: '',
  condition: '',
  sort: 'popular',
  page: 1,
  limit: 12,
  me: null,
  demoMode: false,
  categories: [...DEMO_CATEGORIES],
  items: [],
  activeModalItem: null,
};

const SORT_LABELS = {
  popular: 'Popülerlik sırasına göre',
  newest: 'En yeni ilanlar önce',
  price_asc: 'Fiyat: düşükten yükseğe',
  price_desc: 'Fiyat: yüksekten düşüğe',
};

const grid = document.getElementById('product-grid');
const filterForm = document.getElementById('filter-form');
const filterError = document.getElementById('filter-error');
const activeFiltersBox = document.getElementById('active-filters');
const resultCountEl = document.getElementById('result-count');
const resultsHeading = document.getElementById('results-heading');
const resultsSubtitle = document.getElementById('results-subtitle');
const emptyState = document.getElementById('empty-state');
const paginationEl = document.getElementById('pagination');
const modeNote = document.getElementById('mode-note');

const catSelect = document.getElementById('filter-category');
const minInput = document.getElementById('filter-min-price');
const maxInput = document.getElementById('filter-max-price');
const cityInput = document.getElementById('filter-city');
const condSelect = document.getElementById('filter-condition');
const sortSelect = document.getElementById('filter-sort');

// Modal elemanları
const modalEl = document.getElementById('listing-modal');
const modalCloseBtn = document.getElementById('modal-close-btn');
const modalMedia = document.getElementById('modal-media');
const modalBadges = document.getElementById('modal-badges');
const modalPrice = document.getElementById('modal-price');
const modalTitle = document.getElementById('modal-title');
const modalDesc = document.getElementById('modal-desc');
const modalSeller = document.getElementById('modal-seller');
const modalCity = document.getElementById('modal-city');
const modalDate = document.getElementById('modal-date');
const modalFavText = document.getElementById('modal-fav-text');
const modalFavBtn = document.getElementById('modal-fav-btn');
const modalCartBtn = document.getElementById('modal-cart-btn');
const modalOfferBox = document.getElementById('modal-offer-box');
const modalOfferPrice = document.getElementById('modal-offer-price');
const modalOfferBtn = document.getElementById('modal-offer-btn');
const modalExtraActions = document.getElementById('modal-extra-actions');
const modalChatBtn = document.getElementById('modal-chat-btn');
const modalReportToggle = document.getElementById('modal-report-toggle');
const modalReportBox = document.getElementById('modal-report-box');
const modalReportReason = document.getElementById('modal-report-reason');
const modalReportSubmit = document.getElementById('modal-report-submit');

function readUrlIntoState() {
  const params = new URLSearchParams(location.search);
  state.q = (params.get('q') || '').trim();
  state.categoryId = params.get('categoryId') || '';
  state.minPrice = params.get('minPrice') || '';
  state.maxPrice = params.get('maxPrice') || '';
  state.city = (params.get('city') || '').trim();
  state.condition = params.get('condition') || '';
  state.sort = params.get('sort') || 'popular';
  state.page = Math.max(1, parseInt(params.get('page') || '1', 10) || 1);
}

function syncControlsFromState() {
  const searchInput = document.getElementById('search-input');
  if (searchInput) searchInput.value = state.q;
  catSelect.value = state.categoryId;
  minInput.value = state.minPrice;
  maxInput.value = state.maxPrice;
  cityInput.value = state.city;
  condSelect.value = state.condition;
  sortSelect.value = state.sort;
  setActiveHeaderCategory(state.categoryId);
}

function syncUrlFromState() {
  const params = new URLSearchParams();
  if (state.q) params.set('q', state.q);
  if (state.categoryId) params.set('categoryId', state.categoryId);
  if (state.minPrice !== '') params.set('minPrice', state.minPrice);
  if (state.maxPrice !== '') params.set('maxPrice', state.maxPrice);
  if (state.city) params.set('city', state.city);
  if (state.condition) params.set('condition', state.condition);
  if (state.sort && state.sort !== 'popular') params.set('sort', state.sort);
  if (state.page > 1) params.set('page', String(state.page));
  const qs = params.toString();
  history.replaceState(null, '', qs ? '?' + qs : location.pathname);
}

function validateClientFilters() {
  hideAlert(filterError);
  const minRaw = state.minPrice;
  const maxRaw = state.maxPrice;
  const minVal = minRaw !== '' ? Number(minRaw) : null;
  const maxVal = maxRaw !== '' ? Number(maxRaw) : null;

  if (state.q.length > 100) {
    showAlert(filterError, 'Arama metni en fazla 100 karakter olabilir.', 'error');
    return false;
  }
  if (minVal !== null && (!Number.isFinite(minVal) || minVal < 0 || minVal > 10000000)) {
    showAlert(filterError, 'Minimum fiyat 0 ile 10.000.000 ₺ arasında olmalıdır.', 'error');
    return false;
  }
  if (maxVal !== null && (!Number.isFinite(maxVal) || maxVal < 0 || maxVal > 10000000)) {
    showAlert(filterError, 'Maksimum fiyat 0 ile 10.000.000 ₺ arasında olmalıdır.', 'error');
    return false;
  }
  if (minVal !== null && maxVal !== null && minVal > maxVal) {
    showAlert(filterError, 'Minimum fiyat, maksimum fiyattan büyük olamaz.', 'error');
    return false;
  }
  return true;
}

function populateCategorySelect(categories) {
  const current = state.categoryId;
  catSelect.textContent = '';
  const allOpt = document.createElement('option');
  allOpt.value = '';
  allOpt.textContent = 'Tüm Kategoriler';
  catSelect.appendChild(allOpt);

  categories.forEach((c) => {
    const opt = document.createElement('option');
    opt.value = String(c.id);
    opt.textContent = typeof c.listingCount === 'number' ? `${c.name} (${c.listingCount})` : c.name;
    catSelect.appendChild(opt);
  });
  catSelect.value = current;
}

function filterDemoListings() {
  const isLoggedIn = Boolean(state.me);
  const favIds = isLoggedIn ? new Set(getDemoFavIds()) : new Set();
  const qLower = state.q.toLocaleLowerCase('tr-TR');
  const cityLower = state.city.toLocaleLowerCase('tr-TR');
  const minVal = state.minPrice !== '' ? Number(state.minPrice) : null;
  const maxVal = state.maxPrice !== '' ? Number(state.maxPrice) : null;

  let list = DEMO_LISTINGS.map((item) => {
    const isFav = isLoggedIn && favIds.has(item.id);
    const defaultFav = [11, 3, 5, 1].includes(item.id);
    const delta = isLoggedIn ? ((isFav ? 1 : 0) - (defaultFav ? 1 : 0)) : 0;
    return {
      ...item,
      favoriteCount: Math.max(0, item.favoriteCount + delta),
      isFavorited: isFav,
    };
  });

  if (qLower) {
    list = list.filter((p) =>
      p.title.toLocaleLowerCase('tr-TR').includes(qLower) ||
      p.description.toLocaleLowerCase('tr-TR').includes(qLower) ||
      p.categoryName.toLocaleLowerCase('tr-TR').includes(qLower)
    );
  }
  if (state.categoryId) {
    list = list.filter((p) => String(p.categoryId) === String(state.categoryId));
  }
  if (minVal !== null) list = list.filter((p) => p.price >= minVal);
  if (maxVal !== null) list = list.filter((p) => p.price <= maxVal);
  if (cityLower) list = list.filter((p) => p.city.toLocaleLowerCase('tr-TR').includes(cityLower));
  if (state.condition) list = list.filter((p) => p.condition === state.condition);

  if (state.sort === 'price_asc') list.sort((a, b) => a.price - b.price);
  else if (state.sort === 'price_desc') list.sort((a, b) => b.price - a.price);
  else if (state.sort === 'newest') list.sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
  else list.sort((a, b) => b.favoriteCount - a.favoriteCount);

  const total = list.length;
  const totalPages = Math.max(1, Math.ceil(total / state.limit));
  const safePage = Math.min(state.page, totalPages);
  const start = (safePage - 1) * state.limit;
  return {
    items: list.slice(start, start + state.limit),
    total,
    page: safePage,
    totalPages,
  };
}

function renderActiveFilterChips() {
  activeFiltersBox.textContent = '';
  const chips = [];

  if (state.q) chips.push({ label: 'Arama: "' + state.q + '"', clear: () => { state.q = ''; } });
  if (state.categoryId) {
    const cat = state.categories.find((c) => String(c.id) === String(state.categoryId));
    chips.push({ label: 'Kategori: ' + (cat ? cat.name : '#' + state.categoryId), clear: () => { state.categoryId = ''; } });
  }
  if (state.minPrice !== '') chips.push({ label: 'Min: ' + formatPrice(state.minPrice), clear: () => { state.minPrice = ''; } });
  if (state.maxPrice !== '') chips.push({ label: 'Max: ' + formatPrice(state.maxPrice), clear: () => { state.maxPrice = ''; } });
  if (state.city) chips.push({ label: 'Şehir: ' + state.city, clear: () => { state.city = ''; } });
  if (state.condition) {
    chips.push({ label: 'Durum: ' + (CONDITION_LABELS[state.condition] || state.condition), clear: () => { state.condition = ''; } });
  }

  chips.forEach((chip) => {
    const pill = createEl('span', 'filter-chip');
    pill.appendChild(document.createTextNode(chip.label + ' '));
    const btn = createEl('button', 'chip-x', '×');
    btn.type = 'button';
    btn.setAttribute('aria-label', chip.label + ' filtresini kaldır');
    btn.addEventListener('click', () => {
      chip.clear();
      state.page = 1;
      syncControlsFromState();
      loadListings();
    });
    pill.appendChild(btn);
    activeFiltersBox.appendChild(pill);
  });
}

function renderProducts(items, total, page, totalPages) {
  state.items = items;
  grid.textContent = '';

  const selectedCat = state.categories.find((c) => String(c.id) === String(state.categoryId));
  resultsHeading.textContent = selectedCat ? selectedCat.name + ' İlanları' : (state.q ? `"${state.q}" için sonuçlar` : 'Öne Çıkan İlanlar');
  resultsSubtitle.textContent = SORT_LABELS[state.sort] || SORT_LABELS.popular;
  resultCountEl.textContent = total + ' ilan bulundu';

  if (!items.length) {
    emptyState.hidden = false;
    paginationEl.hidden = true;
    return;
  }
  emptyState.hidden = true;

  items.forEach((p, idx) => {
    const card = createEl('article', 'item');
    card.tabIndex = 0;
    card.setAttribute('role', 'button');
    card.setAttribute('aria-label', p.title + ' ilan detayını aç');

    const visual = getCategoryVisual(p);
    const imgWrap = createEl('div', 'item-img');
    imgWrap.style.background = visual.bg;
    if (p.imageUrl) {
      const img = document.createElement('img');
      img.src = p.imageUrl;
      img.alt = p.title;
      imgWrap.appendChild(img);
    } else {
      imgWrap.appendChild(createEl('span', 'item-emoji', visual.icon));
    }

    if (state.sort === 'popular' && page === 1 && idx < 3 && p.favoriteCount > 0) {
      imgWrap.appendChild(createEl('span', 'badge', '🔥 Popüler'));
    }

    if (p.condition && CONDITION_LABELS[p.condition]) {
      imgWrap.appendChild(createEl('span', 'cond-badge', CONDITION_LABELS[p.condition]));
    }

    const favBtn = createEl('button', 'item-fav-btn' + (p.isFavorited ? ' active' : ''));
    favBtn.type = 'button';
    favBtn.setAttribute('aria-pressed', String(Boolean(p.isFavorited)));
    favBtn.setAttribute('aria-label', p.isFavorited ? 'Favorilerden çıkar' : 'Favorilere ekle');
    favBtn.textContent = (p.isFavorited ? '♥ ' : '♡ ') + p.favoriteCount;
    favBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      toggleFavorite(p);
    });
    imgWrap.appendChild(favBtn);

    const body = createEl('div', 'item-body');
    body.appendChild(createEl('div', 'item-price', formatPrice(p.price)));
    body.appendChild(createEl('div', 'item-title', p.title));

    const meta = createEl('div', 'item-meta');
    meta.appendChild(createEl('span', 'item-cat-tag', p.categoryName));
    meta.appendChild(document.createTextNode(' · ' + (p.city || 'Türkiye') + ' · ' + formatRelativeDate(p)));
    body.appendChild(meta);

    const isOwn = state.me && p.sellerId === state.me.id;
    const cartBtn = createEl('button', 'item-cart-btn' + (p.inCart ? ' active' : ''));
    cartBtn.type = 'button';
    if (isOwn) {
      cartBtn.textContent = 'Kendi İlanınız';
      cartBtn.disabled = true;
    } else {
      cartBtn.textContent = p.inCart ? '✓ Sepette' : '🛒 Sepete Ekle';
    }
    cartBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      handleCartAction(p);
    });
    body.appendChild(cartBtn);

    card.append(imgWrap, body);
    card.addEventListener('click', () => openDetailModal(p));
    card.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        openDetailModal(p);
      }
    });
    grid.appendChild(card);
  });

  renderPagination(page, totalPages);
}

function renderPagination(page, totalPages) {
  paginationEl.textContent = '';
  if (totalPages <= 1) {
    paginationEl.hidden = true;
    return;
  }
  paginationEl.hidden = false;

  const mkBtn = (label, targetPage, disabled, active) => {
    const b = createEl('button', 'page-btn' + (active ? ' active' : ''), label);
    b.type = 'button';
    b.disabled = disabled;
    b.addEventListener('click', () => {
      state.page = targetPage;
      loadListings();
      document.getElementById('catalog-section').scrollIntoView({ behavior: 'smooth' });
    });
    return b;
  };

  paginationEl.appendChild(mkBtn('← Önceki', page - 1, page <= 1, false));
  for (let i = 1; i <= totalPages; i += 1) {
    paginationEl.appendChild(mkBtn(String(i), i, false, i === page));
  }
  paginationEl.appendChild(mkBtn('Sonraki →', page + 1, page >= totalPages, false));
}

async function toggleFavorite(item) {
  if (!state.me) {
    showToast('Favorilere eklemek için giriş yapmalısınız. Giriş sayfasına yönlendiriliyorsunuz...', 'error');
    setTimeout(() => { location.href = 'login.html'; }, 1000);
    return;
  }

  if (state.demoMode) {
    const ids = getDemoFavIds();
    const exists = ids.includes(item.id);
    const nextIds = exists ? ids.filter((id) => id !== item.id) : [...ids, item.id];
    setDemoFavIds(nextIds);
    item.isFavorited = !exists;
    item.favoriteCount = Math.max(0, item.favoriteCount + (exists ? -1 : 1));
    showToast(exists ? 'İlan favorilerden çıkarıldı.' : 'İlan favorilere eklendi ♥', exists ? 'info' : 'success');
    if (state.activeModalItem && state.activeModalItem.id === item.id) {
      updateModalFavUi(item);
    }
    loadListings();
    return;
  }

  try {
    const method = item.isFavorited ? 'DELETE' : 'POST';
    const res = await api('/favorites/' + item.id, { method });
    item.isFavorited = res.isFavorited;
    item.favoriteCount = res.favoriteCount;
    showToast(res.message, res.isFavorited ? 'success' : 'info');
    if (state.activeModalItem && state.activeModalItem.id === item.id) {
      updateModalFavUi(item);
    }
    loadListings();
  } catch (err) {
    if (err.status === 401) {
      showToast('Favorilere eklemek için giriş yapmalısınız. Yönlendiriliyorsunuz...', 'error');
      setTimeout(() => { location.href = 'login.html'; }, 1000);
      return;
    }
    showToast(err.message || 'Favori işlemi başarısız.', 'error');
  }
}

function updateModalFavUi(item) {
  modalFavText.textContent = item.favoriteCount + ' kişi favoriledi';
  const modalFavLink = document.querySelector('.modal-fav-link');
  const isOwn = state.me && item.sellerId === state.me.id;

  if (modalCartBtn) {
    modalCartBtn.disabled = Boolean(isOwn);
    if (!state.me) {
      modalCartBtn.textContent = '🛒 Giriş Yap ve Sepete Ekle';
      modalCartBtn.classList.remove('btn-secondary');
    } else if (isOwn) {
      modalCartBtn.textContent = 'Kendi İlanınız';
      modalCartBtn.classList.add('btn-secondary');
    } else if (item.inCart) {
      modalCartBtn.textContent = '✓ Sepette — Sepete Git';
      modalCartBtn.classList.add('btn-secondary');
    } else {
      modalCartBtn.textContent = '🛒 Sepete Ekle';
      modalCartBtn.classList.remove('btn-secondary');
    }
  }

  if (!state.me) {
    modalFavBtn.textContent = 'Giriş Yap ve Favorile';
    modalFavBtn.classList.remove('btn-secondary');
    if (modalFavLink) modalFavLink.hidden = true;
    return;
  }
  if (modalFavLink) modalFavLink.hidden = false;
  modalFavBtn.textContent = item.isFavorited ? '♥ Favoriden Çıkar' : '♡ Favorile';
  modalFavBtn.classList.toggle('btn-secondary', Boolean(item.isFavorited));
}

async function handleCartAction(item) {
  if (!state.me) {
    showToast('Sepete eklemek için giriş yapmalısınız. Giriş sayfasına yönlendiriliyorsunuz...', 'error');
    setTimeout(() => { location.href = 'login.html'; }, 1000);
    return;
  }
  if (item.inCart) {
    location.href = 'cart.html';
    return;
  }
  try {
    const res = await api('/cart/' + item.id, { method: 'POST' });
    item.inCart = true;
    showToast(res.message || 'İlan sepete eklendi.', 'success');
    if (state.activeModalItem && state.activeModalItem.id === item.id) {
      updateModalFavUi(item);
    }
    loadListings();
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showToast(err.message || 'Sepete eklenemedi.', 'error');
  }
}

async function openDetailModal(summaryItem) {
  let item = summaryItem;
  if (!state.demoMode) {
    try {
      item = await api('/listings/' + summaryItem.id);
    } catch { /* özet veri ile devam */ }
  }
  state.activeModalItem = item;

  const visual = getCategoryVisual(item);
  modalMedia.textContent = '';
  modalMedia.style.background = visual.bg;
  if (item.imageUrl) {
    const img = document.createElement('img');
    img.src = item.imageUrl;
    img.alt = item.title;
    modalMedia.appendChild(img);
  } else {
    modalMedia.appendChild(createEl('span', 'modal-emoji', visual.icon));
  }

  modalBadges.textContent = '';
  modalBadges.appendChild(createEl('span', 'pill-tag', item.categoryName));
  if (item.condition && CONDITION_LABELS[item.condition]) {
    modalBadges.appendChild(createEl('span', 'pill-tag pill-muted', CONDITION_LABELS[item.condition]));
  }

  modalPrice.textContent = formatPrice(item.price);
  modalTitle.textContent = item.title;
  modalDesc.textContent = item.description || 'Satıcı ek açıklama girmemiş.';
  modalSeller.textContent = '';
  if (item.sellerId) {
    const sellerLink = document.createElement('a');
    sellerLink.href = 'seller.html?id=' + encodeURIComponent(item.sellerId);
    sellerLink.className = 'seller-inline-link';
    sellerLink.textContent = (item.sellerName || 'Kayıtlı Satıcı') + ' →';
    modalSeller.appendChild(sellerLink);
  } else {
    modalSeller.textContent = item.sellerName || 'Kayıtlı Satıcı';
  }
  modalCity.textContent = item.city || 'Belirtilmemiş';
  modalDate.textContent = formatRelativeDate(item);
  updateModalFavUi(item);

  const isOwn = state.me && item.sellerId === state.me.id;
  if (modalOfferBox) {
    modalOfferBox.hidden = Boolean(isOwn);
    if (modalOfferPrice) modalOfferPrice.value = '';
  }
  if (modalExtraActions) modalExtraActions.hidden = Boolean(isOwn);
  if (modalReportBox) modalReportBox.hidden = true;
  if (modalReportReason) modalReportReason.value = '';

  modalEl.hidden = false;
  document.body.style.overflow = 'hidden';
}

function closeDetailModal() {
  modalEl.hidden = true;
  state.activeModalItem = null;
  document.body.style.overflow = '';
}

async function loadListings() {
  if (!validateClientFilters()) return;
  syncUrlFromState();
  renderActiveFilterChips();

  const qs = new URLSearchParams();
  if (state.q) qs.set('q', state.q);
  if (state.categoryId) qs.set('categoryId', state.categoryId);
  if (state.minPrice !== '') qs.set('minPrice', state.minPrice);
  if (state.maxPrice !== '') qs.set('maxPrice', state.maxPrice);
  if (state.city) qs.set('city', state.city);
  if (state.condition) qs.set('condition', state.condition);
  qs.set('sort', state.sort);
  qs.set('page', String(state.page));
  qs.set('limit', String(state.limit));

  try {
    const data = await api('/listings?' + qs.toString());
    state.demoMode = false;
    modeNote.hidden = true;
    renderProducts(data.items, data.total, data.page, data.totalPages);
  } catch (err) {
    if (err.status === 400) {
      const firstErr = Object.values(err.errors || {})[0] || err.message;
      showAlert(filterError, firstErr, 'error');
      return;
    }
    // Veritabanı / API henüz başlatılmadıysa çevrimdışı demo moduna geç
    state.demoMode = true;
    modeNote.hidden = false;
    modeNote.textContent = 'Önizleme modu: Backend/SQL Server bağlı olmadığı için örnek ilanlar gösteriliyor. Arama, filtreleme, sıralama ve favoriler canlı çalışır.';
    const demo = filterDemoListings();
    renderProducts(demo.items, demo.total, demo.page, demo.totalPages);
  }
}

function resetAllFilters() {
  state.q = '';
  state.categoryId = '';
  state.minPrice = '';
  state.maxPrice = '';
  state.city = '';
  state.condition = '';
  state.sort = 'popular';
  state.page = 1;
  hideAlert(filterError);
  syncControlsFromState();
  loadListings();
}

// Olay dinleyicileri
filterForm.addEventListener('submit', (e) => {
  e.preventDefault();
  const searchInput = document.getElementById('search-input');
  state.q = searchInput ? searchInput.value.trim() : state.q;
  state.categoryId = catSelect.value;
  state.minPrice = minInput.value.trim();
  state.maxPrice = maxInput.value.trim();
  state.city = cityInput.value.trim();
  state.condition = condSelect.value;
  state.sort = sortSelect.value;
  state.page = 1;
  setActiveHeaderCategory(state.categoryId);
  loadListings();
});

sortSelect.addEventListener('change', () => {
  state.sort = sortSelect.value;
  state.page = 1;
  loadListings();
});

catSelect.addEventListener('change', () => {
  state.categoryId = catSelect.value;
  state.page = 1;
  setActiveHeaderCategory(state.categoryId);
  loadListings();
});

condSelect.addEventListener('change', () => {
  state.condition = condSelect.value;
  state.page = 1;
  loadListings();
});

document.getElementById('clear-filter-btn').addEventListener('click', resetAllFilters);
document.getElementById('empty-reset-btn').addEventListener('click', resetAllFilters);

window.addEventListener('ikinciel:search', (e) => {
  state.q = (e.detail && e.detail.q) || '';
  state.page = 1;
  loadListings();
});

window.addEventListener('ikinciel:category', (e) => {
  state.categoryId = (e.detail && e.detail.categoryId) || '';
  state.page = 1;
  syncControlsFromState();
  loadListings();
});

modalCloseBtn.addEventListener('click', closeDetailModal);
modalEl.addEventListener('click', (e) => {
  if (e.target === modalEl) closeDetailModal();
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !modalEl.hidden) closeDetailModal();
});
modalFavBtn.addEventListener('click', () => {
  if (state.activeModalItem) toggleFavorite(state.activeModalItem);
});
if (modalCartBtn) {
  modalCartBtn.addEventListener('click', () => {
    if (state.activeModalItem) handleCartAction(state.activeModalItem);
  });
}
if (modalOfferBtn) {
  modalOfferBtn.addEventListener('click', async () => {
    const item = state.activeModalItem;
    if (!item) return;
    if (!state.me) {
      showToast('Teklif vermek için giriş yapmalısınız.', 'error');
      setTimeout(() => { location.href = 'login.html'; }, 900);
      return;
    }
    const offeredPrice = modalOfferPrice.value.trim();
    if (!offeredPrice || Number(offeredPrice) <= 0) {
      showToast('Geçerli bir teklif tutarı girin.', 'error');
      return;
    }
    modalOfferBtn.disabled = true;
    try {
      const res = await api('/offers', {
        method: 'POST',
        body: { listingId: item.id, offeredPrice: Number(offeredPrice) },
      });
      modalOfferPrice.value = '';
      showToast(res.message || 'Fiyat teklifiniz iletildi.', 'success');
    } catch (err) {
      if (err.status === 401) { location.href = 'login.html'; return; }
      const msg = Object.values(err.errors || {})[0] || err.message;
      showToast(msg || 'Teklif gönderilemedi.', 'error');
    } finally {
      modalOfferBtn.disabled = false;
    }
  });
}
if (modalChatBtn) {
  modalChatBtn.addEventListener('click', async () => {
    const item = state.activeModalItem;
    if (!item) return;
    if (!state.me) {
      showToast('Mesaj göndermek için giriş yapmalısınız.', 'error');
      setTimeout(() => { location.href = 'login.html'; }, 900);
      return;
    }
    modalChatBtn.disabled = true;
    try {
      const res = await api('/conversations', { method: 'POST', body: { listingId: item.id } });
      location.href = 'chat.html?conversationId=' + encodeURIComponent(res.conversation.conversationId);
    } catch (err) {
      if (err.status === 401) { location.href = 'login.html'; return; }
      showToast(err.message || 'Sohbet başlatılamadı.', 'error');
      modalChatBtn.disabled = false;
    }
  });
}
if (modalReportToggle && modalReportBox) {
  modalReportToggle.addEventListener('click', () => {
    if (!state.me) {
      showToast('Şikayet bildirmek için giriş yapmalısınız.', 'error');
      setTimeout(() => { location.href = 'login.html'; }, 900);
      return;
    }
    modalReportBox.hidden = !modalReportBox.hidden;
    if (!modalReportBox.hidden && modalReportReason) modalReportReason.focus();
  });
}
if (modalReportSubmit) {
  modalReportSubmit.addEventListener('click', async () => {
    const item = state.activeModalItem;
    if (!item) return;
    const reason = modalReportReason.value.trim();
    if (reason.length < 10) {
      showToast('Şikayet açıklaması en az 10 karakter olmalıdır.', 'error');
      return;
    }
    modalReportSubmit.disabled = true;
    try {
      const res = await api('/reports', {
        method: 'POST',
        body: { reportedListingId: item.id, reason },
      });
      modalReportReason.value = '';
      modalReportBox.hidden = true;
      showToast(res.message || 'Bildiriminiz alındı.', 'success');
    } catch (err) {
      if (err.status === 401) { location.href = 'login.html'; return; }
      const msg = Object.values(err.errors || {})[0] || err.message;
      showToast(msg || 'Şikayet gönderilemedi.', 'error');
    } finally {
      modalReportSubmit.disabled = false;
    }
  });
}

(async function init() {
  state.me = await renderNav();
  readUrlIntoState();

  try {
    const catRes = await api('/categories');
    if (catRes && Array.isArray(catRes.categories) && catRes.categories.length) {
      state.categories = catRes.categories;
    }
  } catch { /* varsayılan DEMO_CATEGORIES kalır */ }

  populateCategorySelect(state.categories);
  syncControlsFromState();
  await loadListings();
})();
