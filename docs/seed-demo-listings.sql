/* =====================================================
   İkinci El Alım-Satım Platformu - Örnek Test Verisi (Opsiyonel)
   schema.sql çalıştırıldıktan sonra yerel geliştirme ve
   arama/filtreleme/favori testleri için çalıştırılabilir.
   ===================================================== */

USE IkinciElDB;
GO

/* Örnek satıcılar (Şifre hash'i demo amaçlı yer tutucudur; giriş için /api/auth/register kullanın) */
IF NOT EXISTS (SELECT 1 FROM Users WHERE Email = N'satici1@ikinciel.test')
BEGIN
    INSERT INTO Users (FullName, Email, PasswordHash, Phone, City, Bio, Role)
    VALUES
      (N'Ayşe Yılmaz', N'satici1@ikinciel.test', N'$2b$12$demoHashPlaceholderOnlyForSeedUsers000000000000000000000', N'0532 100 10 10', N'Ankara', N'Temiz ve faturalı ürünler satıyorum.', N'User'),
      (N'Mehmet Kaya', N'satici2@ikinciel.test', N'$2b$12$demoHashPlaceholderOnlyForSeedUsers000000000000000000000', N'0533 200 20 20', N'İstanbul', N'Hızlı kargo ve elden teslim.', N'User'),
      (N'Zeynep Demir', N'satici3@ikinciel.test', N'$2b$12$demoHashPlaceholderOnlyForSeedUsers000000000000000000000', N'0534 300 30 30', N'İzmir', N'Öğrenci eşyaları ve kitaplar.', N'User');
END
GO

DECLARE @s1 INT = (SELECT TOP 1 UserId FROM Users WHERE Email = N'satici1@ikinciel.test');
DECLARE @s2 INT = (SELECT TOP 1 UserId FROM Users WHERE Email = N'satici2@ikinciel.test');
DECLARE @s3 INT = (SELECT TOP 1 UserId FROM Users WHERE Email = N'satici3@ikinciel.test');

DECLARE @cElek  INT = (SELECT CategoryId FROM Categories WHERE Name = N'Elektronik');
DECLARE @cGiyim INT = (SELECT CategoryId FROM Categories WHERE Name = N'Giyim');
DECLARE @cEv    INT = (SELECT CategoryId FROM Categories WHERE Name = N'Ev & Yaşam');
DECLARE @cArac  INT = (SELECT CategoryId FROM Categories WHERE Name = N'Araç & Yedek Parça');
DECLARE @cKitap INT = (SELECT CategoryId FROM Categories WHERE Name = N'Kitap & Hobi');
DECLARE @cSpor  INT = (SELECT CategoryId FROM Categories WHERE Name = N'Spor');
DECLARE @cBebek INT = (SELECT CategoryId FROM Categories WHERE Name = N'Bebek & Çocuk');

IF NOT EXISTS (SELECT 1 FROM Listings)
BEGIN
    INSERT INTO Listings (SellerId, CategoryId, Title, Description, Price, Condition, City, Status, ViewCount)
    VALUES
      (@s1, @cElek,  N'iPhone 12 128GB, temiz', N'Pil sağlığı %88, kutu ve faturası mevcut. Çiziksiz kullanıldı.', 12500.00, N'LikeNew', N'Ankara', N'Active', 142),
      (@s3, @cSpor,  N'Dağ bisikleti 26 jant', N'21 vites, ön amortisörlü, bakımları yeni yapıldı.', 2750.00, N'Good', N'İzmir', N'Active', 89),
      (@s1, @cElek,  N'Laptop i7 16GB RAM 512GB SSD', N'Üniversite ve yazılım geliştirme için ideal, sorunsuz batarya.', 18900.00, N'LikeNew', N'Ankara', N'Active', 210),
      (@s2, @cEv,    N'3''lü koltuk takımı, gri kumaş', N'Leke tutmayan keten kumaş, taşınma sebebiyle satılık.', 3200.00, N'Good', N'İstanbul', N'Active', 75),
      (@s2, @cElek,  N'PlayStation 5 + 2 DualSense kol', N'Avrupa garantili, kutulu, 2 adet orijinal kol dahil.', 19750.00, N'LikeNew', N'Bursa', N'Active', 196),
      (@s2, @cGiyim, N'Spor ayakkabı 42 numara', N'Sadece birkaç kez giyildi, orijinal kutusunda.', 850.00, N'LikeNew', N'Bursa', N'Active', 41),
      (@s3, @cArac,  N'125cc scooter, düşük km', N'8.500 km, tüm bakımları yetkili serviste yapıldı, muayenesi yeni.', 95000.00, N'Good', N'Antalya', N'Active', 164),
      (@s1, @cEv,    N'Filtre kahve makinesi, az kullanılmış', N'Zamanlayıcılı cam karaf, temiz ve çalışır durumda.', 1900.00, N'LikeNew', N'Ankara', N'Active', 63),
      (@s3, @cBebek, N'Katlanabilir bebek arabası', N'Hafif alüminyum gövde, tek elle katlanabilir, yağmurluk hediyeli.', 1450.00, N'Good', N'Antalya', N'Active', 38),
      (@s2, @cKitap, N'Akustik gitar + taşıma kılıfı', N'Başlangıç ve orta seviye için harika ton, yeni teller takılı.', 4100.00, N'Good', N'İstanbul', N'Active', 92),
      (@s1, @cArac,  N'Audi A6 2.0 TDI, hasarsız', N'Tramer kayıtsız, servis bakımlı, temiz aile aracı.', 685000.00, N'Good', N'Ankara', N'Active', 315),
      (@s3, @cKitap, N'Üniversite yazılım ve test kitapları seti', N'Yazılım mühendisliği ve kalite güvence kaynak kitapları, temiz.', 300.00, N'Fair', N'Konya', N'Active', 29);
END
GO
