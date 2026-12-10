const favState = {
  items: [],
  sort: 'custom',
  dirty: false,
};

const favListEl = document.getElementById('fav-list');
const favEmptyEl = document.getElementById('fav-empty');
const favTotalEl = document.getElementById('fav-total');
const favSortEl = document.getElementById('fav-sort');
const saveOrderBtn = document.getElementById('save-order-btn');
const favAlert = document.getElementById('fav-alert');

function updateSaveBtn() {
  saveOrderBtn.disabled = !favState.dirty || favState.sort !== 'custom';
}

function moveItem(index, delta) {
  const target = index + delta;
  if (target < 0 || target >= favState.items.length) return;
  const copy = [...favState.items];
  const [moved] = copy.splice(index, 1);
  copy.splice(target, 0, moved);
  favState.items = copy;
  favState.dirty = true;
  renderFavorites();
  updateSaveBtn();
}

async function removeFavorite(item) {
  hideAlert(favAlert);
  try {
    await api('/favorites/' + item.id, { method: 'DELETE' });
    favState.items = favState.items.filter((x) => x.id !== item.id);
    showToast('İlan favorilerden çıkarıldı.', 'info');
    renderFavorites();
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(favAlert, err.message || 'Favoriden çıkarma başarısız.', 'error');
  }
}

async function saveOrder() {
  hideAlert(favAlert);
  const listingIds = favState.items.map((x) => x.id);
  if (!listingIds.length) return;

  saveOrderBtn.disabled = true;
  try {
    const res = await api('/favorites/reorder', { method: 'PUT', body: { listingIds } });
    favState.dirty = false;
    showAlert(favAlert, res.message || 'Favori sıralaması kaydedildi.', 'success');
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(favAlert, err.message || 'Sıralama kaydedilemedi.', 'error');
  } finally {
    updateSaveBtn();
  }
}

function renderFavorites() {
  favTotalEl.textContent = String(favState.items.length);
  favListEl.textContent = '';

  if (!favState.items.length) {
    favEmptyEl.hidden = false;
    saveOrderBtn.disabled = true;
    return;
  }
  favEmptyEl.hidden = true;

  const canReorder = favState.sort === 'custom';

  favState.items.forEach((item, idx) => {
    const row = createEl('article', 'fav-row');

    const rank = createEl('div', 'fav-rank', '#' + (idx + 1));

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
    meta.appendChild(createEl('span', 'fav-meta-text', (item.city || 'Türkiye') + ' · ♥ ' + item.favoriteCount + ' favori'));
    main.appendChild(meta);

    const actions = createEl('div', 'fav-row-actions');
    if (canReorder) {
      const upBtn = createEl('button', 'icon-btn', '↑');
      upBtn.type = 'button';
      upBtn.title = 'Yukarı taşı';
      upBtn.setAttribute('aria-label', item.title + ' ilanını yukarı taşı');
      upBtn.disabled = idx === 0;
      upBtn.addEventListener('click', () => moveItem(idx, -1));

      const downBtn = createEl('button', 'icon-btn', '↓');
      downBtn.type = 'button';
      downBtn.title = 'Aşağı taşı';
      downBtn.setAttribute('aria-label', item.title + ' ilanını aşağı taşı');
      downBtn.disabled = idx === favState.items.length - 1;
      downBtn.addEventListener('click', () => moveItem(idx, 1));

      actions.append(upBtn, downBtn);
    }

    const rmBtn = createEl('button', 'btn-remove-fav', 'Çıkar');
    rmBtn.type = 'button';
    rmBtn.addEventListener('click', () => removeFavorite(item));
    actions.appendChild(rmBtn);

    row.append(rank, thumb, main, actions);
    favListEl.appendChild(row);
  });
}

async function loadFavorites() {
  hideAlert(favAlert);
  try {
    const data = await api('/favorites?sort=' + encodeURIComponent(favState.sort));
    favState.items = data.items || [];
    favState.dirty = false;
    renderFavorites();
    updateSaveBtn();
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(favAlert, err.message || 'Favoriler yüklenemedi.', 'error');
  }
}

favSortEl.addEventListener('change', () => {
  favState.sort = favSortEl.value;
  favState.dirty = false;
  updateSaveBtn();
  loadFavorites();
});

saveOrderBtn.addEventListener('click', saveOrder);

(async function init() {
  const me = await renderNav();
  if (!me) {
    location.href = 'login.html';
    return;
  }
  await loadFavorites();
})();
