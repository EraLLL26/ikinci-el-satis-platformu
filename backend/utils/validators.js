// Doğrulama kuralları (sınır değer testleri bu kurallara göre yazılacak)
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const PHONE_RE = /^[0-9+\s()-]{10,20}$/;

const RULES = {
  fullName: { min: 2, max: 100 },
  email: { max: 150 },
  password: { min: 8, max: 64 },
  phone: { min: 10, max: 20 },
  city: { max: 60 },
  bio: { max: 500 },
};

const str = (v) => (typeof v === 'string' ? v.trim() : '');

function checkFullName(v, errors) {
  const s = str(v);
  if (s.length < RULES.fullName.min || s.length > RULES.fullName.max) {
    errors.fullName = `Ad soyad ${RULES.fullName.min}-${RULES.fullName.max} karakter olmalıdır.`;
  }
}

function checkPassword(v, errors, field = 'password') {
  if (typeof v !== 'string' || v.length < RULES.password.min || v.length > RULES.password.max) {
    errors[field] = `Şifre ${RULES.password.min}-${RULES.password.max} karakter olmalıdır.`;
  } else if (!/[A-Za-z]/.test(v) || !/[0-9]/.test(v)) {
    errors[field] = 'Şifre en az bir harf ve bir rakam içermelidir.';
  } else if (Buffer.byteLength(v, 'utf8') > 72) {
    errors[field] = 'Şifre çok uzun (bcrypt sınırı).';
  }
}

function validateRegister({ fullName, email, password }) {
  const errors = {};
  checkFullName(fullName, errors);
  const e = str(email).toLowerCase();
  if (!e) errors.email = 'E-posta zorunludur.';
  else if (e.length > RULES.email.max || !EMAIL_RE.test(e)) errors.email = 'Geçerli bir e-posta giriniz.';
  checkPassword(password, errors);
  return errors;
}

function validateProfile({ fullName, phone, city, bio }) {
  const errors = {};
  checkFullName(fullName, errors);
  const p = str(phone);
  if (p && !PHONE_RE.test(p)) errors.phone = 'Telefon 10-20 karakter olmalı ve yalnızca rakam, +, (, ), - içerebilir.';
  if (str(city).length > RULES.city.max) errors.city = `Şehir en fazla ${RULES.city.max} karakter olabilir.`;
  if (str(bio).length > RULES.bio.max) errors.bio = `Hakkımda en fazla ${RULES.bio.max} karakter olabilir.`;
  return errors;
}

function validatePasswordChange({ currentPassword, newPassword }) {
  const errors = {};
  if (typeof currentPassword !== 'string' || !currentPassword) errors.currentPassword = 'Mevcut şifre zorunludur.';
  checkPassword(newPassword, errors, 'newPassword');
  return errors;
}

module.exports = { validateRegister, validateProfile, validatePasswordChange, str };
