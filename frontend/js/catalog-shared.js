// Arama, filtreleme ve favoriler için ortak sabitler, biçimleyiciler ve çevrimdışı demo verisi
const CATEGORY_META = {
  'Elektronik': { icon: '📱', bg: '#e3f2fd' },
  'Giyim': { icon: '👕', bg: '#f3e5f5' },
  'Ev & Yaşam': { icon: '🛋️', bg: '#fff3e0' },
  'Araç & Yedek Parça': { icon: '🚗', bg: '#e0e7ff' },
  'Kitap & Hobi': { icon: '📚', bg: '#fffde7' },
  'Spor': { icon: '🚲', bg: '#e8f5e9' },
  'Bebek & Çocuk': { icon: '🧸', bg: '#e0f7fa' },
};

const CONDITION_LABELS = {
  New: 'Sıfır',
  LikeNew: 'Sıfır Gibi',
  Good: 'İyi',
  Fair: 'İdare Eder',
};

const DEMO_CATEGORIES = [
  { id: 1, name: 'Elektronik', listingCount: 3 },
  { id: 2, name: 'Giyim', listingCount: 1 },
  { id: 3, name: 'Ev & Yaşam', listingCount: 2 },
  { id: 4, name: 'Araç & Yedek Parça', listingCount: 2 },
  { id: 5, name: 'Kitap & Hobi', listingCount: 2 },
  { id: 6, name: 'Spor', listingCount: 1 },
  { id: 7, name: 'Bebek & Çocuk', listingCount: 1 },
];

const DEMO_LISTINGS = [
  {
    id: 1, categoryId: 1, categoryName: 'Elektronik', icon: '📱', bg: '#e3f2fd',
    price: 12500, title: 'iPhone 12 128GB, temiz',
    description: 'Pil sağlığı %88, orijinal kutu ve faturası mevcut. Ekran koruyucu ile çiziksiz kullanıldı.',
    condition: 'LikeNew', city: 'Ankara', sellerName: 'Ayşe Yılmaz',
    when: 'Bugün', createdAt: '2026-12-10T08:00:00Z', viewCount: 142, favoriteCount: 48,
  },
  {
    id: 2, categoryId: 6, categoryName: 'Spor', icon: '🚲', bg: '#e8f5e9',
    price: 2750, title: 'Dağ bisikleti 26 jant',
    description: '21 vites, ön amortisörlü, lastik ve fren bakımları yeni yapıldı. Şehir içi ve patika sürüşüne uygun.',
    condition: 'Good', city: 'İzmir', sellerName: 'Zeynep Demir',
    when: 'Bugün', createdAt: '2026-12-10T07:30:00Z', viewCount: 89, favoriteCount: 31,
  },
  {
    id: 3, categoryId: 1, categoryName: 'Elektronik', icon: '💻', bg: '#fce4ec',
    price: 18900, title: 'Laptop i7 16GB RAM 512GB SSD',
    description: 'Üniversite, yazılım geliştirme ve ofis işleri için ideal. Pil ömrü 6 saat, şarj aleti orijinal.',
    condition: 'LikeNew', city: 'Ankara', sellerName: 'Ayşe Yılmaz',
    when: 'Bugün', createdAt: '2026-12-10T06:00:00Z', viewCount: 210, favoriteCount: 76,
  },
  {
    id: 4, categoryId: 3, categoryName: 'Ev & Yaşam', icon: '🛋️', bg: '#fff3e0',
    price: 3200, title: "3'lü koltuk takımı, gri kumaş",
    description: 'Leke tutmayan keten kumaş, açılıp yatak olabilir. Taşınma sebebiyle uygun fiyata veriyorum.',
    condition: 'Good', city: 'İstanbul', sellerName: 'Mehmet Kaya',
    when: 'Dün', createdAt: '2026-12-09T14:20:00Z', viewCount: 75, favoriteCount: 22,
  },
  {
    id: 5, categoryId: 1, categoryName: 'Elektronik', icon: '🎮', bg: '#ede9fe',
    price: 19750, title: 'PlayStation 5 + 2 DualSense kol',
    description: 'Avrupa garantili, kutulu ve çok az kullanıldı. 2 adet orijinal DualSense kol dahildir.',
    condition: 'LikeNew', city: 'Bursa', sellerName: 'Mehmet Kaya',
    when: 'Bugün', createdAt: '2026-12-10T05:15:00Z', viewCount: 196, favoriteCount: 64,
  },
  {
    id: 6, categoryId: 2, categoryName: 'Giyim', icon: '👟', bg: '#f3e5f5',
    price: 850, title: 'Spor ayakkabı 42 numara',
    description: 'Sadece iki kez denendi, numara küçük geldiği için satıyorum. Orijinal kutusundadır.',
    condition: 'New', city: 'Bursa', sellerName: 'Mehmet Kaya',
    when: '2 gün önce', createdAt: '2026-12-08T12:00:00Z', viewCount: 41, favoriteCount: 9,
  },
  {
    id: 7, categoryId: 4, categoryName: 'Araç & Yedek Parça', icon: '🏍️', bg: '#dbeafe',
    price: 95000, title: '125cc scooter, düşük km',
    description: '8.500 km, tüm periyodik bakımları yetkili serviste yapıldı. Muayenesi yeni, hasarsız.',
    condition: 'Good', city: 'Antalya', sellerName: 'Zeynep Demir',
    when: 'Dün', createdAt: '2026-12-09T11:00:00Z', viewCount: 164, favoriteCount: 53,
  },
  {
    id: 8, categoryId: 3, categoryName: 'Ev & Yaşam', icon: '☕', bg: '#fef3c7',
    price: 1900, title: 'Filtre kahve makinesi, az kullanılmış',
    description: 'Zamanlayıcılı cam karaf, sıcak tutma plakası çalışır durumda. Kutusuyla teslim edilir.',
    condition: 'LikeNew', city: 'Ankara', sellerName: 'Ayşe Yılmaz',
    when: 'Bugün', createdAt: '2026-12-10T04:00:00Z', viewCount: 63, favoriteCount: 17,
  },
  {
    id: 9, categoryId: 7, categoryName: 'Bebek & Çocuk', icon: '🧸', bg: '#e0f7fa',
    price: 1450, title: 'Katlanabilir bebek arabası',
    description: 'Hafif alüminyum gövde, tek elle katlanabilir. Yağmurluk ve sineklik hediyelidir.',
    condition: 'Good', city: 'Antalya', sellerName: 'Zeynep Demir',
    when: '3 gün önce', createdAt: '2026-12-07T16:00:00Z', viewCount: 38, favoriteCount: 6,
  },
  {
    id: 10, categoryId: 5, categoryName: 'Kitap & Hobi', icon: '🎸', bg: '#efebe9',
    price: 4100, title: 'Akustik gitar + taşıma kılıfı',
    description: 'Başlangıç ve orta seviye için dengeli ton, yeni teller yeni takıldı. Su geçirmez kılıf dahil.',
    condition: 'Good', city: 'İstanbul', sellerName: 'Mehmet Kaya',
    when: 'Bugün', createdAt: '2026-12-10T03:00:00Z', viewCount: 92, favoriteCount: 27,
  },
  {
    id: 11, categoryId: 4, categoryName: 'Araç & Yedek Parça', icon: '🚗', bg: '#e0e7ff',
    price: 685000, title: 'Audi A6 2.0 TDI, hasarsız',
    description: 'Tramer kayıtsız, düzenli servis bakımlı, temiz aile aracı. Ekspertize açıktır.',
    condition: 'Good', city: 'Ankara', sellerName: 'Ayşe Yılmaz',
    when: 'Bugün', createdAt: '2026-12-10T09:00:00Z', viewCount: 315, favoriteCount: 88,
  },
  {
    id: 12, categoryId: 5, categoryName: 'Kitap & Hobi', icon: '📚', bg: '#fffde7',
    price: 300, title: 'Üniversite ders kitapları seti',
    description: 'Yazılım mühendisliği, test teknikleri ve veri yapıları kaynak kitapları. Notlar temizdir.',
    condition: 'Fair', city: 'Konya', sellerName: 'Zeynep Demir',
    when: 'Dün', createdAt: '2026-12-09T09:30:00Z', viewCount: 29, favoriteCount: 4,
  },
];

const DEMO_FAV_KEY = 'ikinciel_demo_fav_order_v1';

function getDemoFavIds() {
  try {
    const raw = localStorage.getItem(DEMO_FAV_KEY);
    if (!raw) return [11, 3, 5, 1];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [11, 3, 5, 1];
  } catch {
    return [11, 3, 5, 1];
  }
}

function setDemoFavIds(ids) {
  try {
    localStorage.setItem(DEMO_FAV_KEY, JSON.stringify(ids));
  } catch { /* depolama kapalıysa sessizce geç */ }
}

function formatPrice(value) {
  return Number(value || 0).toLocaleString('tr-TR', { maximumFractionDigits: 2 }) + ' ₺';
}

function formatRelativeDate(item) {
  if (item.when) return item.when;
  if (!item.createdAt) return 'Yeni';
  const diffMs = Date.now() - new Date(item.createdAt).getTime();
  const days = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  if (days <= 0) return 'Bugün';
  if (days === 1) return 'Dün';
  if (days < 30) return days + ' gün önce';
  return new Date(item.createdAt).toLocaleDateString('tr-TR');
}

function getCategoryVisual(item) {
  if (item.icon && item.bg) return { icon: item.icon, bg: item.bg };
  const meta = CATEGORY_META[item.categoryName] || { icon: '📦', bg: '#f5f5f5' };
  return meta;
}

function createEl(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

let toastTimer = null;
function showToast(message, type = 'info') {
  let toast = document.getElementById('toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'toast';
    toast.className = 'toast';
    toast.setAttribute('role', 'status');
    toast.setAttribute('aria-live', 'polite');
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.className = 'toast show toast-' + type;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toast.className = 'toast';
  }, 2800);
}
