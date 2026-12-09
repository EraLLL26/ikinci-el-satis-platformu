const express = require('express');
const bcrypt = require('bcrypt');
const { sql, getPool } = require('../config/db');
const { requireAuth } = require('../middleware/auth');
const { validateProfile, validatePasswordChange, str } = require('../utils/validators');

const router = express.Router();
router.use(requireAuth); // bu dosyadaki tüm uçlar giriş gerektirir

// GET /api/users/me
router.get('/me', async (req, res, next) => {
  try {
    const pool = await getPool();
    const r = await pool.request()
      .input('id', sql.Int, req.user.id)
      .query('SELECT UserId, FullName, Email, Phone, City, Bio, Role, IsBanned, CreatedAt FROM Users WHERE UserId = @id');
    const u = r.recordset[0];
    if (!u || u.IsBanned) {
      res.clearCookie('token');
      return res.status(401).json({ message: 'Oturum geçersiz.' });
    }
    res.json({
      id: u.UserId, fullName: u.FullName, email: u.Email,
      phone: u.Phone, city: u.City, bio: u.Bio, role: u.Role, createdAt: u.CreatedAt,
    });
  } catch (err) { next(err); }
});

// PUT /api/users/me  (e-posta ve rol buradan değiştirilemez)
router.put('/me', async (req, res, next) => {
  try {
    const body = req.body || {};
    const errors = validateProfile(body);
    if (Object.keys(errors).length) return res.status(400).json({ message: 'Girdiler geçersiz.', errors });

    const pool = await getPool();
    await pool.request()
      .input('id', sql.Int, req.user.id)
      .input('fullName', sql.NVarChar(100), str(body.fullName))
      .input('phone', sql.NVarChar(20), str(body.phone) || null)
      .input('city', sql.NVarChar(60), str(body.city) || null)
      .input('bio', sql.NVarChar(500), str(body.bio) || null)
      .query('UPDATE Users SET FullName=@fullName, Phone=@phone, City=@city, Bio=@bio WHERE UserId=@id');
    res.json({ message: 'Profil güncellendi.' });
  } catch (err) { next(err); }
});

// PUT /api/users/me/password
router.put('/me/password', async (req, res, next) => {
  try {
    const body = req.body || {};
    const errors = validatePasswordChange(body);
    if (Object.keys(errors).length) return res.status(400).json({ message: 'Girdiler geçersiz.', errors });

    const pool = await getPool();
    const r = await pool.request()
      .input('id', sql.Int, req.user.id)
      .query('SELECT PasswordHash FROM Users WHERE UserId = @id');
    const row = r.recordset[0];
    if (!row) return res.status(401).json({ message: 'Oturum geçersiz.' });

    const ok = await bcrypt.compare(body.currentPassword, row.PasswordHash);
    if (!ok) return res.status(400).json({ message: 'Girdiler geçersiz.', errors: { currentPassword: 'Mevcut şifre hatalı.' } });

    const hash = await bcrypt.hash(body.newPassword, 12);
    await pool.request()
      .input('id', sql.Int, req.user.id)
      .input('hash', sql.NVarChar(255), hash)
      .query('UPDATE Users SET PasswordHash=@hash WHERE UserId=@id');
    res.json({ message: 'Şifre değiştirildi.' });
  } catch (err) { next(err); }
});

module.exports = router;
