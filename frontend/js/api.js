// Ortak yardımcılar. Kullanıcıdan gelen metinler HER ZAMAN textContent ile yazılır (XSS önlemi).
async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch('/api' + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let data = {};
  try { data = await res.json(); } catch { /* boş gövde */ }
  if (!res.ok) {
    const err = new Error(data.message || 'Bir hata oluştu.');
    err.status = res.status;
    err.errors = data.errors || {};
    throw err;
  }
  return data;
}

function showAlert(el, message, type) {
  el.textContent = message;
  el.className = 'alert show ' + (type === 'success' ? 'alert-success' : 'alert-error');
}
function hideAlert(el) { el.className = 'alert'; el.textContent = ''; }
function clearFieldErrors(form) { form.querySelectorAll('.error').forEach((e) => (e.textContent = '')); }
function showFieldErrors(form, errors) {
  Object.entries(errors || {}).forEach(([field, msg]) => {
    const el = form.querySelector(`.error[data-for="${field}"]`);
    if (el) el.textContent = msg;
  });
}

/* ---------- Ortak üst bar (her sayfada <div id="site-header"></div> içine çizilir) ---------- */
// schema.sql ile uyumlu varsayılan kategoriler (API yanıt verirse canlı güncellenir)
const DEFAULT_CATEGORIES = [
  { id: 1, icon: '📱', name: 'Elektronik' },
  { id: 2, icon: '👕', name: 'Giyim' },
  { id: 3, icon: '🛋️', name: 'Ev & Yaşam' },
  { id: 4, icon: '🚗', name: 'Araç & Yedek Parça' },
  { id: 5, icon: '📚', name: 'Kitap & Hobi' },
  { id: 6, icon: '⚽', name: 'Spor' },
  { id: 7, icon: '🧸', name: 'Bebek & Çocuk' },
];

const HEADER_ICONS_BY_NAME = {
  'Elektronik': '📱',
  'Giyim': '👕',
  'Ev & Yaşam': '🛋️',
  'Araç & Yedek Parça': '🚗',
  'Kitap & Hobi': '📚',
  'Spor': '⚽',
  'Bebek & Çocuk': '🧸',
};

const ICON_SEARCH = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#ff3f55" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
const ICON_CHEV = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#333" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>';
const ICON_GRID = '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>';

function isHomePage() {
  const p = location.pathname;
  return p === '/' || p.endsWith('/index.html') || p.endsWith('index.html');
}

function populateHeaderCategories(host, categories) {
  const links = host.querySelector('#cat-links');
  const panel = host.querySelector('#allcats-panel');
  if (!links || !panel) return;
  links.textContent = '';
  panel.textContent = '';

  const activeCatId = new URLSearchParams(location.search).get('categoryId') || '';

  const onCategoryPick = (catId, e) => {
    e.preventDefault();
    panel.classList.remove('open');
    if (isHomePage()) {
      window.dispatchEvent(new CustomEvent('ikinciel:category', { detail: { categoryId: catId ? String(catId) : '' } }));
    } else {
      const qs = catId ? '?categoryId=' + encodeURIComponent(catId) : '';
      location.href = 'index.html' + qs;
    }
  };

  // "Tümü" kısayolu
  const allLink = document.createElement('a');
  allLink.href = 'index.html';
  allLink.textContent = 'Tümü';
  allLink.dataset.catId = '';
  if (!activeCatId && isHomePage()) allLink.classList.add('active');
  allLink.addEventListener('click', (e) => onCategoryPick('', e));
  links.appendChild(allLink);

  categories.forEach((cat) => {
    const icon = cat.icon || HEADER_ICONS_BY_NAME[cat.name] || '📦';

    const aTop = document.createElement('a');
    aTop.href = 'index.html?categoryId=' + encodeURIComponent(cat.id);
    aTop.textContent = cat.name;
    aTop.dataset.catId = String(cat.id);
    if (String(cat.id) === activeCatId) aTop.classList.add('active');
    aTop.addEventListener('click', (e) => onCategoryPick(cat.id, e));
    links.appendChild(aTop);

    const aPanel = document.createElement('a');
    aPanel.href = 'index.html?categoryId=' + encodeURIComponent(cat.id);
    aPanel.dataset.catId = String(cat.id);
    const sp = document.createElement('span');
    sp.textContent = icon;
    aPanel.appendChild(sp);
    aPanel.appendChild(document.createTextNode(cat.name));
    if (typeof cat.listingCount === 'number') {
      const cnt = document.createElement('small');
      cnt.className = 'cat-count';
      cnt.textContent = String(cat.listingCount);
      aPanel.appendChild(cnt);
    }
    aPanel.addEventListener('click', (e) => onCategoryPick(cat.id, e));
    panel.appendChild(aPanel);
  });
}

function setActiveHeaderCategory(categoryId) {
  const idStr = categoryId ? String(categoryId) : '';
  document.querySelectorAll('#cat-links a').forEach((a) => {
    a.classList.toggle('active', a.dataset.catId === idStr);
  });
}

function buildHeader() {
  const host = document.getElementById('site-header');
  if (!host) return;
  host.innerHTML = `
  <header class="header">
    <div class="header-top">
      <a class="logo" href="index.html">ikinciel</a>
      <form class="search" id="search-form" role="search">
        ${ICON_SEARCH}
        <input type="search" id="search-input" maxlength="100" placeholder="İlan, marka, kategori ara" aria-label="İlan ara">
        <button type="submit" class="search-go" aria-label="Ara">Ara</button>
      </form>
      <div class="header-actions" id="nav-links">
        <a class="btn-red" id="sell-btn" href="my-listings.html#new">+ İlan Ver</a>
      </div>
    </div>
    <div class="header-cats">
      <div class="allcats-wrap">
        <button type="button" class="allcats" id="allcats-btn" aria-expanded="false">${ICON_GRID}<span>Tüm Kategoriler</span>${ICON_CHEV}</button>
        <div class="allcats-panel" id="allcats-panel"></div>
      </div>
      <nav class="cat-links" id="cat-links" aria-label="Kategoriler"></nav>
    </div>
  </header>`;

  populateHeaderCategories(host, DEFAULT_CATEGORIES);

  const panel = host.querySelector('#allcats-panel');
  const allBtn = host.querySelector('#allcats-btn');
  allBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    const open = panel.classList.toggle('open');
    allBtn.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('click', (e) => {
    if (!panel.contains(e.target) && e.target !== allBtn) {
      panel.classList.remove('open');
      allBtn.setAttribute('aria-expanded', 'false');
    }
  });

  const searchInput = host.querySelector('#search-input');
  const initialQ = new URLSearchParams(location.search).get('q');
  if (initialQ) searchInput.value = initialQ;

  host.querySelector('#search-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const q = searchInput.value.trim();
    if (isHomePage()) {
      window.dispatchEvent(new CustomEvent('ikinciel:search', { detail: { q } }));
    } else {
      const qs = q ? '?q=' + encodeURIComponent(q) : '';
      location.href = 'index.html' + qs;
    }
  });

  // Canlı kategorileri arka planda çek (API erişilemezse varsayılanlar kalır)
  api('/categories')
    .then((data) => {
      if (data && Array.isArray(data.categories) && data.categories.length) {
        populateHeaderCategories(host, data.categories);
      }
    })
    .catch(() => {});
}

// Üst barı çizer; giriş durumuna göre kullanıcı alanını ayarlar. Giriş yapmışsa kullanıcıyı döndürür.
async function renderNav() {
  buildHeader();
  const box = document.getElementById('nav-links');
  if (!box) return null;
  const sell = document.getElementById('sell-btn');
  const mk = (text, href, cls) => { const a = document.createElement('a'); a.textContent = text; a.href = href; a.className = cls; return a; };
  try {
    const me = await api('/users/me');
    const out = document.createElement('button');
    out.className = 'link-btn'; out.textContent = 'Çıkış';
    out.addEventListener('click', async () => { await api('/auth/logout', { method: 'POST' }); location.href = 'index.html'; });
    if (me.role === 'Admin') {
      box.insertBefore(mk('🛡 Admin', 'admin.html', 'btn-admin-nav'), sell);
    }
    box.insertBefore(mk('📦 İlanlarım', 'my-listings.html', 'btn-fav-nav'), sell);
    box.insertBefore(mk('🤝 Teklifler', 'offers.html', 'btn-fav-nav'), sell);
    box.insertBefore(mk('💬 Sohbet', 'chat.html', 'btn-fav-nav'), sell);
    box.insertBefore(mk('🛒 Sepet', 'cart.html', 'btn-fav-nav'), sell);
    box.insertBefore(mk('♥ Favorilerim', 'favorites.html', 'btn-fav-nav'), sell);
    box.insertBefore(mk('👤 ' + (me.fullName || 'Profilim').split(' ')[0], 'profile.html', 'btn-soft'), sell);
    box.insertBefore(out, sell);
    return me;
  } catch {
    box.insertBefore(mk('Kayıt Ol', 'register.html', 'link-btn'), sell);
    box.insertBefore(mk('Giriş Yap', 'login.html', 'btn-soft'), sell);
    return null;
  }
}
