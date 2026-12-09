const express = require('express');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const { sql, getPool } = require('../config/db');
const { validateRegister, str } = require('../utils/validators');

const router = express.Router();
const BCRYPT_ROUNDS = 12;
// Kullanıcı bulunamasa da aynı sürede cevap vermek için (zamanlama saldırısı önlemi)
const DUMMY_HASH = bcrypt.hashSync('dummy-password-1', BCRYPT_ROUNDS);

function setAuthCookie(res, user) {
  const token = jwt.sign({ id: user.UserId, role: user.Role }, process.env.JWT_SECRET, { expiresIn: '2h' });
  res.cookie('token', token, {
    httpOnly: true,                                   // JS erişemez (XSS'e karşı)
    sameSite: 'strict',                               // CSRF'e karşı
    secure: process.env.NODE_ENV === 'production',
    maxAge: 2 * 60 * 60 * 1000,
  });
}

// POST /api/auth/register
router.post('/register', async (req, res, next) => {
  try {
    const errors = validateRegister(req.body || {});
    if (Object.keys(errors).length) return res.status(400).json({ message: 'Girdiler geçersiz.', errors });

    const fullName = str(req.body.fullName);
    const email = str(req.body.email).toLowerCase();
    const pool = await getPool();

    const exists = await pool.request()
      .input('email', sql.NVarChar(150), email)
      .query('SELECT 1 FROM Users WHERE Email = @email');
    if (exists.recordset.length) {
      return res.status(409).json({ message: 'Bu e-posta ile zaten bir hesap var.', errors: { email: 'Bu e-posta kayıtlı.' } });
    }

    const hash = await bcrypt.hash(req.body.password, BCRYPT_ROUNDS);
    try {
      await pool.request()
        .input('fullName', sql.NVarChar(100), fullName)
        .input('email', sql.NVarChar(150), email)
        .input('hash', sql.NVarChar(255), hash)
        .query('INSERT INTO Users (FullName, Email, PasswordHash) VALUES (@fullName, @email, @hash)');
    } catch (err) {
      // Aynı anda iki kayıt yarışırsa UNIQUE kısıtı yakalar
      if (err.number === 2627 || err.number === 2601) {
        return res.status(409).json({ message: 'Bu e-posta ile zaten bir hesap var.', errors: { email: 'Bu e-posta kayıtlı.' } });
      }
      throw err;
    }
    res.status(201).json({ message: 'Kayıt başarılı. Giriş yapabilirsiniz.' });
  } catch (err) { next(err); }
});

// POST /api/auth/login
router.post('/login', async (req, res, next) => {
  try {
    const email = str(req.body && req.body.email).toLowerCase();
    const password = req.body && req.body.password;
    if (!email || typeof password !== 'string' || !password) {
      return res.status(400).json({ message: 'E-posta ve şifre zorunludur.' });
    }

    const pool = await getPool();
    const result = await pool.request()
      .input('email', sql.NVarChar(150), email)
      .query('SELECT UserId, FullName, Email, PasswordHash, Role, IsBanned FROM Users WHERE Email = @email');
    const user = result.recordset[0];

    const ok = await bcrypt.compare(password, user ? user.PasswordHash : DUMMY_HASH);
    if (!user || !ok) return res.status(401).json({ message: 'E-posta veya şifre hatalı.' });
    if (user.IsBanned) return res.status(403).json({ message: 'Hesabınız engellenmiştir.' });

    setAuthCookie(res, user);
    res.json({ message: 'Giriş başarılı.', user: { id: user.UserId, fullName: user.FullName, role: user.Role } });
  } catch (err) { next(err); }
});

// POST /api/auth/logout
router.post('/logout', (req, res) => {
  res.clearCookie('token');
  res.json({ message: 'Çıkış yapıldı.' });
});

module.exports = router;
