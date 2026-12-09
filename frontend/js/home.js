renderNav();

// Örnek ilanlar. İlan modülü bitince bu liste API'den (GET /api/listings) gelecek.
// favs = favori sayısı (popülerlik ölçütü)
const PRODUCTS = [
  { icon: '📱', bg: '#e3f2fd', price: 12500, title: 'iPhone 12 128GB, temiz', city: 'Ankara', when: 'Bugün', favs: 48 },
  { icon: '🚲', bg: '#e8f5e9', price: 2750, title: 'Dağ bisikleti 26 jant', city: 'İzmir', when: 'Bugün', favs: 31 },
  { icon: '💻', bg: '#fce4ec', price: 18900, title: 'Laptop i7 16GB RAM', city: 'Ankara', when: 'Bugün', favs: 76 },
  { icon: '🛋️', bg: '#fff3e0', price: 3200, title: "3'lü koltuk takımı", city: 'İstanbul', when: 'Dün', favs: 22 },
  { icon: '🎮', bg: '#ede9fe', price: 19750, title: 'PlayStation 5 + 2 kol', city: 'Bursa', when: 'Bugün', favs: 64 },
  { icon: '👟', bg: '#f3e5f5', price: 850, title: 'Spor ayakkabı 42 numara', city: 'Bursa', when: '2 gün önce', favs: 9 },
  { icon: '🏍️', bg: '#dbeafe', price: 95000, title: '125cc scooter, düşük km', city: 'Antalya', when: 'Dün', favs: 53 },
  { icon: '☕', bg: '#fef3c7', price: 1900, title: 'Kahve makinesi, az kullanılmış', city: 'Ankara', when: 'Bugün', favs: 17 },
  { icon: '🧸', bg: '#e0f7fa', price: 450, title: 'Bebek arabası', city: 'Antalya', when: '3 gün önce', favs: 6 },
  { icon: '🎸', bg: '#efebe9', price: 4100, title: 'Akustik gitar + kılıf', city: 'İstanbul', when: 'Bugün', favs: 27 },
  { icon: '🚗', bg: '#e0e7ff', price: 685000, title: 'Audi A6 2.0 TDI, hasarsız', city: 'Ankara', when: 'Bugün', favs: 88 },
  { icon: '📚', bg: '#fffde7', price: 300, title: 'Üniversite ders kitapları seti', city: 'Konya', when: 'Dün', favs: 4 },
];

const grid = document.getElementById('product-grid');
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

// Popülerlik sırası: favori sayısı çoktan aza
[...PRODUCTS].sort((a, b) => b.favs - a.favs).forEach((p, i) => {
  const card = el('article', 'item');
  const img = el('div', 'item-img', p.icon);
  img.style.background = p.bg;
  if (i < 3) img.appendChild(el('span', 'badge', '🔥 Popüler'));
  img.appendChild(el('div', 'item-fav', '♥ ' + p.favs));
  const body = el('div', 'item-body');
  body.appendChild(el('div', 'item-price', p.price.toLocaleString('tr-TR') + ' ₺'));
  body.appendChild(el('div', 'item-title', p.title));
  body.appendChild(el('div', 'item-meta', p.city + ' · ' + p.when));
  card.append(img, body);
  grid.appendChild(card);
});
