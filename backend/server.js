require('dotenv').config();
const path = require('path');
const express = require('express');
const helmet = require('helmet');
const cookieParser = require('cookie-parser');
const rateLimit = require('express-rate-limit');

if (!process.env.JWT_SECRET || process.env.JWT_SECRET.length < 32) {
  console.error('HATA: .env içinde en az 32 karakterlik JWT_SECRET tanımlanmalı.');
  process.exit(1);
}

const app = express();
app.use(helmet());
app.use(express.json({ limit: '10kb' }));
app.use(cookieParser());

// Kaba kuvvet (brute-force) denemelerine karşı
const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 100,
  message: { message: 'Çok fazla deneme yaptınız. Lütfen daha sonra tekrar deneyin.' },
});

app.use('/api/auth', authLimiter, require('./routes/auth'));
app.use('/api/users', require('./routes/users'));

// Frontend dosyalarını sun
app.use(express.static(path.join(__dirname, '..', 'frontend')));

// Bilinmeyen API yolları
app.use('/api', (req, res) => res.status(404).json({ message: 'Bulunamadı.' }));

// Merkezi hata yakalayıcı (iç hata detayını kullanıcıya sızdırmaz)
app.use((err, req, res, next) => {
  console.error(err);
  if (err.type === 'entity.parse.failed') return res.status(400).json({ message: 'Geçersiz JSON.' });
  res.status(500).json({ message: 'Sunucu hatası. Lütfen tekrar deneyin.' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`Sunucu çalışıyor: http://localhost:${PORT}`));
