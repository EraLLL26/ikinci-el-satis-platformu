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
// Ana kategoriler: 2. topbar'da görünür
const MAIN_CATEGORIES = ['Araba', 'Telefon', 'Ev & Yaşam', 'Motosiklet', 'Giyim & Aksesuar'];
// Tüm kategoriler: "Tüm Kategoriler" butonuna basınca açılır
const ALL_CATEGORIES = [
  ['🚗', 'Araba'], ['📱', 'Telefon'], ['💻', 'Elektronik & Bilgisayar'], ['🛋️', 'Ev & Yaşam'],
  ['🏍️', 'Motosiklet'], ['👕', 'Giyim & Aksesuar'], ['🧸', 'Anne & Bebek & Oyuncak'],
  ['📚', 'Kitap & Hobi'], ['⚽', 'Spor & Outdoor'], ['🏺', 'Antika & Koleksiyon'], ['🐾', 'Pet Shop'],
];
const ICON_SEARCH = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#ff3f55" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
const ICON_CHEV = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#333" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>';
const ICON_GRID = '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>';

function buildHeader() {
  const host = document.getElementById('site-header');
  if (!host) return;
  host.innerHTML = `
  <header class="header">
    <div class="header-top">
      <a class="logo" href="index.html">ikinciel</a>
      <form class="search" id="search-form" role="search">
        ${ICON_SEARCH}
        <input type="search" id="search-input" placeholder="İlan, marka, kategori ara" aria-label="Ara">
      </form>
      <div class="header-actions" id="nav-links">
        <a class="btn-red" id="sell-btn" href="#">+ İlan Ver</a>
      </div>
    </div>
    <div class="header-cats">
      <div class="allcats-wrap">
        <button type="button" class="allcats" id="allcats-btn">${ICON_GRID}<span>Tüm Kategoriler</span>${ICON_CHEV}</button>
        <div class="allcats-panel" id="allcats-panel"></div>
      </div>
      <nav class="cat-links" id="cat-links"></nav>
    </div>
  </header>`;

  const links = host.querySelector('#cat-links');
  MAIN_CATEGORIES.forEach((name) => {
    const a = document.createElement('a'); a.href = '#'; a.textContent = name; links.appendChild(a);
  });
  const panel = host.querySelector('#allcats-panel');
  ALL_CATEGORIES.forEach(([icon, name]) => {
    const a = document.createElement('a'); a.href = '#';
    const i = document.createElement('span'); i.textContent = icon;
    a.appendChild(i); a.appendChild(document.createTextNode(name));
    panel.appendChild(a);
  });
  host.querySelector('#allcats-btn').addEventListener('click', (e) => { e.stopPropagation(); panel.classList.toggle('open'); });
  document.addEventListener('click', (e) => { if (!panel.contains(e.target)) panel.classList.remove('open'); });
  // Arama modülü hazır olunca burası ilan listesine yönlendirecek
  host.querySelector('#search-form').addEventListener('submit', (e) => e.preventDefault());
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
    box.insertBefore(mk('👤 ' + (me.fullName || 'Profilim').split(' ')[0], 'profile.html', 'btn-soft'), sell);
    box.insertBefore(out, sell);
    return me;
  } catch {
    box.insertBefore(mk('Kayıt Ol', 'register.html', 'link-btn'), sell);
    box.insertBefore(mk('Giriş Yap', 'login.html', 'btn-soft'), sell);
    return null;
  }
}
