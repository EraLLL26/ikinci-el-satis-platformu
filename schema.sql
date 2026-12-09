/* =====================================================
   İkinci El Alım-Satım Platformu - Veritabanı Şeması
   SQL Server (T-SQL) - Taslak v1
   ===================================================== */

IF DB_ID(N'IkinciElDB') IS NULL
    CREATE DATABASE IkinciElDB;
GO
USE IkinciElDB;
GO

/* ---------- 1. Kullanıcılar ---------- */
CREATE TABLE Users (
    UserId        INT IDENTITY(1,1) PRIMARY KEY,
    FullName      NVARCHAR(100)  NOT NULL,
    Email         NVARCHAR(150)  NOT NULL UNIQUE,
    PasswordHash  NVARCHAR(255)  NOT NULL,          -- bcrypt hash, düz şifre ASLA saklanmaz
    Phone         NVARCHAR(20)   NULL,
    City          NVARCHAR(60)   NULL,
    Bio           NVARCHAR(500)  NULL,
    AvatarUrl     NVARCHAR(300)  NULL,
    Role          NVARCHAR(10)   NOT NULL DEFAULT 'User'
                  CONSTRAINT CK_Users_Role CHECK (Role IN ('User','Admin')),
    IsBanned      BIT            NOT NULL DEFAULT 0,
    BanReason     NVARCHAR(300)  NULL,
    CreatedAt     DATETIME2      NOT NULL DEFAULT SYSDATETIME()
);

/* ---------- 2. Kategoriler ---------- */
CREATE TABLE Categories (
    CategoryId        INT IDENTITY(1,1) PRIMARY KEY,
    Name              NVARCHAR(80) NOT NULL UNIQUE,
    ParentCategoryId  INT NULL REFERENCES Categories(CategoryId)  -- alt kategori için (opsiyonel)
);

/* ---------- 3. İlanlar ---------- */
CREATE TABLE Listings (
    ListingId    INT IDENTITY(1,1) PRIMARY KEY,
    SellerId     INT NOT NULL REFERENCES Users(UserId),
    CategoryId   INT NOT NULL REFERENCES Categories(CategoryId),
    Title        NVARCHAR(100)  NOT NULL
                 CONSTRAINT CK_Listings_Title CHECK (LEN(Title) >= 5),
    Description  NVARCHAR(2000) NOT NULL,
    Price        DECIMAL(10,2)  NOT NULL
                 CONSTRAINT CK_Listings_Price CHECK (Price > 0 AND Price <= 10000000),
    Condition    NVARCHAR(20)   NOT NULL DEFAULT 'Good'
                 CONSTRAINT CK_Listings_Condition CHECK (Condition IN ('New','LikeNew','Good','Fair')),
    City         NVARCHAR(60)   NULL,
    Status       NVARCHAR(10)   NOT NULL DEFAULT 'Active'
                 CONSTRAINT CK_Listings_Status CHECK (Status IN ('Active','Sold','Deleted')),  -- soft delete
    ViewCount    INT            NOT NULL DEFAULT 0,
    CreatedAt    DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
    UpdatedAt    DATETIME2      NULL
);
CREATE INDEX IX_Listings_Category_Price ON Listings(CategoryId, Price) WHERE Status = 'Active';
CREATE INDEX IX_Listings_CreatedAt      ON Listings(CreatedAt DESC);

CREATE TABLE ListingImages (
    ImageId    INT IDENTITY(1,1) PRIMARY KEY,
    ListingId  INT NOT NULL REFERENCES Listings(ListingId) ON DELETE CASCADE,
    ImageUrl   NVARCHAR(300) NOT NULL,
    SortOrder  INT NOT NULL DEFAULT 0
);

/* ---------- 4. Favoriler ---------- */
CREATE TABLE Favorites (
    UserId        INT NOT NULL REFERENCES Users(UserId),
    ListingId     INT NOT NULL REFERENCES Listings(ListingId) ON DELETE CASCADE,
    FavoriteOrder INT NOT NULL DEFAULT 0,               -- kullanıcının kendi sıralaması
    CreatedAt     DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT PK_Favorites PRIMARY KEY (UserId, ListingId)
);
-- İlanın favori sayısı: SELECT COUNT(*) FROM Favorites WHERE ListingId = @id

/* ---------- 5. Sepet ---------- */
CREATE TABLE CartItems (
    CartItemId  INT IDENTITY(1,1) PRIMARY KEY,
    UserId      INT NOT NULL REFERENCES Users(UserId),
    ListingId   INT NOT NULL REFERENCES Listings(ListingId) ON DELETE CASCADE,
    AddedAt     DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_Cart_User_Listing UNIQUE (UserId, ListingId)   -- ikinci el: her ilan tek adet
);

/* ---------- 6. Siparişler (simüle ödeme) ---------- */
CREATE TABLE Orders (
    OrderId        INT IDENTITY(1,1) PRIMARY KEY,
    BuyerId        INT NOT NULL REFERENCES Users(UserId),
    TotalAmount    DECIMAL(12,2) NOT NULL CHECK (TotalAmount >= 0),
    PaymentStatus  NVARCHAR(10)  NOT NULL DEFAULT 'Paid'
                   CONSTRAINT CK_Orders_Pay CHECK (PaymentStatus IN ('Paid','Failed','Refunded')),
    CreatedAt      DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);

CREATE TABLE OrderItems (
    OrderItemId  INT IDENTITY(1,1) PRIMARY KEY,
    OrderId      INT NOT NULL REFERENCES Orders(OrderId) ON DELETE CASCADE,
    ListingId    INT NOT NULL REFERENCES Listings(ListingId),
    SellerId     INT NOT NULL REFERENCES Users(UserId),
    CategoryId   INT NOT NULL REFERENCES Categories(CategoryId),  -- "kategoriye göre satış raporu" için
    PriceAtSale  DECIMAL(10,2) NOT NULL                           -- satış anındaki fiyat
);

/* ---------- 7. Fiyat teklifleri ---------- */
CREATE TABLE Offers (
    OfferId       INT IDENTITY(1,1) PRIMARY KEY,
    ListingId     INT NOT NULL REFERENCES Listings(ListingId),
    BuyerId       INT NOT NULL REFERENCES Users(UserId),
    OfferedPrice  DECIMAL(10,2) NOT NULL CHECK (OfferedPrice > 0),
    Status        NVARCHAR(10) NOT NULL DEFAULT 'Pending'
                  CONSTRAINT CK_Offers_Status CHECK (Status IN ('Pending','Accepted','Rejected')),
    CreatedAt     DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    RespondedAt   DATETIME2 NULL
);

/* ---------- 8. Sohbet ---------- */
CREATE TABLE Conversations (
    ConversationId  INT IDENTITY(1,1) PRIMARY KEY,
    ListingId       INT NOT NULL REFERENCES Listings(ListingId),
    BuyerId         INT NOT NULL REFERENCES Users(UserId),
    SellerId        INT NOT NULL REFERENCES Users(UserId),
    CreatedAt       DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_Conv UNIQUE (ListingId, BuyerId),
    CONSTRAINT CK_Conv_Diff CHECK (BuyerId <> SellerId)
);

CREATE TABLE Messages (
    MessageId       INT IDENTITY(1,1) PRIMARY KEY,
    ConversationId  INT NOT NULL REFERENCES Conversations(ConversationId) ON DELETE CASCADE,
    SenderId        INT NOT NULL REFERENCES Users(UserId),
    Body            NVARCHAR(1000) NOT NULL,
    IsFlagged       BIT NOT NULL DEFAULT 0,          -- yasaklı kelime içeriyorsa 1
    SentAt          DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
CREATE INDEX IX_Messages_Conv ON Messages(ConversationId, SentAt);

/* ---------- 9. Satıcı puanlama ---------- */
CREATE TABLE SellerReviews (
    ReviewId     INT IDENTITY(1,1) PRIMARY KEY,
    SellerId     INT NOT NULL REFERENCES Users(UserId),
    ReviewerId   INT NOT NULL REFERENCES Users(UserId),
    OrderItemId  INT NOT NULL REFERENCES OrderItems(OrderItemId),   -- sadece satın alan puanlayabilir
    Rating       TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    Comment      NVARCHAR(500) NULL,
    CreatedAt    DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_Review_OrderItem UNIQUE (OrderItemId),
    CONSTRAINT CK_Review_Diff CHECK (SellerId <> ReviewerId)
);

/* ---------- 10. Raporlama (şikayet) ---------- */
CREATE TABLE Reports (
    ReportId          INT IDENTITY(1,1) PRIMARY KEY,
    ReporterId        INT NOT NULL REFERENCES Users(UserId),
    ReportedUserId    INT NULL REFERENCES Users(UserId),
    ReportedListingId INT NULL REFERENCES Listings(ListingId),
    Reason            NVARCHAR(500) NOT NULL,
    Status            NVARCHAR(10) NOT NULL DEFAULT 'Open'
                      CONSTRAINT CK_Reports_Status CHECK (Status IN ('Open','Reviewed','Dismissed')),
    CreatedAt         DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT CK_Reports_Target CHECK (ReportedUserId IS NOT NULL OR ReportedListingId IS NOT NULL)
);

/* ---------- 11. Yasaklı kelimeler ---------- */
CREATE TABLE BannedWords (
    WordId  INT IDENTITY(1,1) PRIMARY KEY,
    Word    NVARCHAR(50) NOT NULL UNIQUE
);
GO

/* ---------- Örnek başlangıç verisi ---------- */
INSERT INTO Categories (Name) VALUES
 (N'Elektronik'), (N'Giyim'), (N'Ev & Yaşam'), (N'Araç & Yedek Parça'),
 (N'Kitap & Hobi'), (N'Spor'), (N'Bebek & Çocuk');
GO
