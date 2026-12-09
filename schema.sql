CREATE TABLE crypto.Users (
    UserID int AUTO_INCREMENT PRIMARY KEY,
    Username varchar(255) NOT NULL,
    Email varchar(255) NOT NULL,
    Password varchar(255) NOT NULL,
    UserType varchar(50) DEFAULT 'Standard'
);

CREATE TABLE crypto.UserProfiles (
    UserID int PRIMARY KEY,
    FullName varchar(255) NOT NULL,
    Avatar MEDIUMBLOB,
    FOREIGN KEY (UserID) REFERENCES crypto.Users(UserID)
);

CREATE TABLE crypto.Currencies (
    CurrencyID int AUTO_INCREMENT PRIMARY KEY,
    Symbol varchar(10) NOT NULL,
    Name varchar(255) NOT NULL,
    PriceUSD decimal(18, 4) DEFAULT 1.0000
);

CREATE TABLE crypto.Wallets (
    WalletID int AUTO_INCREMENT PRIMARY KEY,
    UserID int,
    FOREIGN KEY (UserID) REFERENCES crypto.Users(UserID)
);

CREATE TABLE crypto.WalletBalances (
    WalletID int,
    CurrencyID int,
    Balance decimal(18, 8) DEFAULT 0,
    PRIMARY KEY (WalletID, CurrencyID),
    FOREIGN KEY (WalletID) REFERENCES crypto.Wallets(WalletID),
    FOREIGN KEY (CurrencyID) REFERENCES crypto.Currencies(CurrencyID)
);

CREATE TABLE crypto.Orders (
    OrderID int AUTO_INCREMENT PRIMARY KEY,
    UserID int,
    CurrencyID int,
    OrderType varchar(50),
    Status varchar(50),
    Amount decimal(18, 8),
    Price decimal(18, 4),
    FOREIGN KEY (UserID) REFERENCES crypto.Users(UserID),
    FOREIGN KEY (CurrencyID) REFERENCES crypto.Currencies(CurrencyID)
);

CREATE TABLE crypto.Trades (
    TradeID int AUTO_INCREMENT PRIMARY KEY,
    OrderID int,
    UserID int,
    CurrencyID int,
    Amount decimal(18, 8),
    Price decimal(18, 4),
    TotalUSD decimal(18, 2),
    FOREIGN KEY (OrderID) REFERENCES crypto.Orders(OrderID),
    FOREIGN KEY (UserID) REFERENCES crypto.Users(UserID),
    FOREIGN KEY (CurrencyID) REFERENCES crypto.Currencies(CurrencyID)
);

CREATE TABLE crypto.Watchlist (
    UserID int,
    CurrencyID int,
    PRIMARY KEY (UserID, CurrencyID),
    FOREIGN KEY (UserID) REFERENCES crypto.Users(UserID),
    FOREIGN KEY (CurrencyID) REFERENCES crypto.Currencies(CurrencyID)
);

-- Seed basic assets
INSERT INTO crypto.Currencies (Symbol, Name, PriceUSD) VALUES
('USD', 'US Dollar', 1.0000),
('BTC', 'Bitcoin', 90000.0000),
('ETH', 'Ethereum', 3200.0000),
('SOL', 'Solana', 210.0000);
