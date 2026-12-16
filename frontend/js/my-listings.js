const myListingsState = {
  me: null,
  categories: [],
  items: [],
  editingId: null,
};

const listingForm = document.getElementById('listing-form');
const formTitleEl = document.getElementById('listing-form-title');
const formAlert = document.getElementById('listing-form-alert');
const listAlert = document.getElementById('my-listings-alert');
const submitBtn = document.getElementById('listing-submit-btn');
const cancelEditBtn = document.getElementById('cancel-edit-btn');
const newListingBtn = document.getElementById('new-listing-btn');
const listEl = document.getElementById('my-listings-list');
const emptyEl = document.getElementById('my-listings-empty');
const countEl = document.getElementById('my-listings-count');
const categorySelect = document.getElementById('listing-category');

function populateCategories(categories) {
  const prev = categorySelect.value;
  categorySelect.textContent = '';
  const def = document.createElement('option');
  def.value = '';
  def.textContent = 'Kategori seçin';
  categorySelect.appendChild(def);

  categories.forEach((c) => {
    const opt = document.createElement('option');
    opt.value = String(c.id);
    opt.textContent = c.name;
    categorySelect.appendChild(opt);
  });
  if (prev) categorySelect.value = prev;
}

function resetFormMode() {
  myListingsState.editingId = null;
  listingForm.reset();
  if (myListingsState.me && myListingsState.me.city) {
    listingForm.city.value = myListingsState.me.city;
  }
  listingForm.condition.value = 'Good';
  formTitleEl.textContent = 'Yeni İlan Ver';
  submitBtn.textContent = 'İlanı Yayınla';
  cancelEditBtn.hidden = true;
  clearFieldErrors(listingForm);
  hideAlert(formAlert);
}

function startEdit(item) {
  myListingsState.editingId = item.id;
  clearFieldErrors(listingForm);
  hideAlert(formAlert);

  listingForm.title.value = item.title || '';
  listingForm.categoryId.value = String(item.categoryId || '');
  listingForm.price.value = String(item.price || '');
  listingForm.condition.value = item.condition || 'Good';
  listingForm.city.value = item.city || '';
  listingForm.imageUrl.value = item.imageUrl || '';
  listingForm.description.value = item.description || '';

  formTitleEl.textContent = 'İlanı Düzenle (#' + item.id + ')';
  submitBtn.textContent = 'Değişiklikleri Kaydet';
  cancelEditBtn.hidden = false;
  document.getElementById('listing-form-section').scrollIntoView({ behavior: 'smooth' });
  listingForm.title.focus();
}

function validateListingClient(payload) {
  const errors = {};
  if (payload.title.length < 5 || payload.title.length > 100) {
    errors.title = 'İlan başlığı 5-100 karakter olmalıdır.';
  }
  if (payload.description.length < 10 || payload.description.length > 2000) {
    errors.description = 'İlan açıklaması 10-2000 karakter olmalıdır.';
  }
  if (!payload.categoryId) {
    errors.categoryId = 'Geçerli bir kategori seçiniz.';
  }
  const priceNum = Number(payload.price);
  if (!payload.price || !Number.isFinite(priceNum) || priceNum <= 0 || priceNum > 10000000) {
    errors.price = "Fiyat 0'dan büyük ve en fazla 10.000.000 ₺ olmalıdır.";
  }
  if (payload.city.length > 60) {
    errors.city = 'Şehir en fazla 60 karakter olabilir.';
  }
  if (payload.imageUrl) {
    const low = payload.imageUrl.toLowerCase();
    if (!(low.startsWith('https://') || low.startsWith('http://') || low.startsWith('img/'))) {
      errors.imageUrl = 'Görsel adresi http://, https:// veya img/ ile başlamalıdır.';
    }
  }
  return errors;
}

async function deleteListing(item) {
  hideAlert(listAlert);
  try {
    const res = await api('/listings/' + item.id, { method: 'DELETE' });
    if (myListingsState.editingId === item.id) resetFormMode();
    showToast(res.message || 'İlan silindi.', 'info');
    await loadMyListings();
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(listAlert, err.message || 'İlan silinemedi.', 'error');
  }
}

function renderMyListings() {
  countEl.textContent = String(myListingsState.items.length);
  listEl.textContent = '';

  if (!myListingsState.items.length) {
    emptyEl.hidden = false;
    return;
  }
  emptyEl.hidden = true;

  myListingsState.items.forEach((item) => {
    const row = createEl('article', 'fav-row');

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
    const isSold = item.status === 'Sold';
    meta.appendChild(createEl('span', 'status-pill ' + (isSold ? 'status-warn' : 'status-ok'), isSold ? 'Satıldı' : 'Aktif'));
    meta.appendChild(createEl('span', 'pill-tag', item.categoryName));
    if (item.condition && CONDITION_LABELS[item.condition]) {
      meta.appendChild(createEl('span', 'pill-tag pill-muted', CONDITION_LABELS[item.condition]));
    }
    meta.appendChild(
      createEl(
        'span',
        'fav-meta-text',
        `${item.city || 'Belirtilmemiş'} · ♥ ${item.favoriteCount || 0} favori`
      )
    );
    main.appendChild(meta);

    const actions = createEl('div', 'fav-row-actions');
    const editBtn = createEl('button', 'btn-sm', 'Düzenle');
    editBtn.type = 'button';
    editBtn.disabled = isSold;
    editBtn.addEventListener('click', () => startEdit(item));
    actions.appendChild(editBtn);

    const delBtn = createEl('button', 'btn-remove-fav', 'Sil');
    delBtn.type = 'button';
    delBtn.addEventListener('click', () => deleteListing(item));
    actions.appendChild(delBtn);

    row.append(thumb, main, actions);
    listEl.appendChild(row);
  });
}

async function loadMyListings() {
  hideAlert(listAlert);
  try {
    const data = await api('/listings/mine');
    myListingsState.items = data.items || [];
    renderMyListings();
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showAlert(listAlert, err.message || 'İlanlar yüklenemedi.', 'error');
  }
}

listingForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(formAlert);
  clearFieldErrors(listingForm);

  const payload = {
    title: listingForm.title.value.trim(),
    categoryId: listingForm.categoryId.value,
    price: listingForm.price.value.trim(),
    condition: listingForm.condition.value,
    city: listingForm.city.value.trim(),
    imageUrl: listingForm.imageUrl.value.trim(),
    description: listingForm.description.value.trim(),
  };

  const clientErrors = validateListingClient(payload);
  if (Object.keys(clientErrors).length) {
    showFieldErrors(listingForm, clientErrors);
    return;
  }

  submitBtn.disabled = true;
  try {
    const isEdit = Boolean(myListingsState.editingId);
    const path = isEdit ? '/listings/' + myListingsState.editingId : '/listings';
    const method = isEdit ? 'PUT' : 'POST';
    const res = await api(path, { method, body: payload });
    resetFormMode();
    showAlert(formAlert, res.message || (isEdit ? 'İlan güncellendi.' : 'İlanınız yayınlandı.'), 'success');
    showToast(res.message || 'İşlem tamamlandı.', 'success');
    await loadMyListings();
  } catch (err) {
    if (err.status === 401) {
      location.href = 'login.html';
      return;
    }
    showFieldErrors(listingForm, err.errors);
    showAlert(formAlert, err.message || 'İlan kaydedilemedi.', 'error');
  } finally {
    submitBtn.disabled = false;
  }
});

cancelEditBtn.addEventListener('click', resetFormMode);
newListingBtn.addEventListener('click', () => {
  resetFormMode();
  listingForm.title.focus();
});

(async function init() {
  const me = await renderNav();
  if (!me) {
    location.href = 'login.html';
    return;
  }
  myListingsState.me = me;
  if (me.city) listingForm.city.value = me.city;

  try {
    const catRes = await api('/categories');
    myListingsState.categories = (catRes && catRes.categories) || [];
  } catch {
    myListingsState.categories = DEMO_CATEGORIES;
  }
  populateCategories(myListingsState.categories);
  await loadMyListings();
})();
