const jwt = require('jsonwebtoken');

// Giriş yapmış kullanıcı gerekir (yetkisiz erişim testi için kritik)
function requireAuth(req, res, next) {
  const token = req.cookies && req.cookies.token;
  if (!token) return res.status(401).json({ message: 'Giriş yapmalısınız.' });
  try {
    req.user = jwt.verify(token, process.env.JWT_SECRET);
    next();
  } catch {
    res.clearCookie('token');
    return res.status(401).json({ message: 'Oturum geçersiz veya süresi dolmuş.' });
  }
}

// Sadece yönetici (Admin paneli için hazır)
function requireAdmin(req, res, next) {
  if (!req.user || req.user.role !== 'Admin') {
    return res.status(403).json({ message: 'Bu işlem için yetkiniz yok.' });
  }
  next();
}

module.exports = { requireAuth, requireAdmin };
