import pytest

from db import (
    get_connection,
    load_profile,
    load_watchlist,
    load_users,
    register_user,
    set_watchlisted,
    update_profile,
)
from project import CryptoExchange

# Point db.get_connection() to the separate crypto2 test database
@pytest.fixture
def test_db(monkeypatch):
    monkeypatch.setenv("MYSQL_DATABASE", "crypto2")
    conn = get_connection()
    try:
        assert conn.database == "crypto2"
    finally:
        conn.close()


# Insert a test user into crypto2, check it was saved, and clean up afterwards
def test_register_user(test_db):
    conn = get_connection()
    cursor = conn.cursor()
    user_id = None
    wallet_id = None
    try:
        user_id, wallet_id = register_user("TestUser", "testpass", initial_balance=100.0)
        cursor.execute(
            "SELECT Username, UserType FROM Users WHERE Username = %s",
            ("TestUser",),
        )
        result = cursor.fetchone()
        assert result == ("TestUser", "Standard")
    finally:
        try:
            if wallet_id is not None:
                cursor.execute("DELETE FROM WalletBalances WHERE WalletID = %s", (wallet_id,))
                cursor.execute("DELETE FROM Wallets WHERE WalletID = %s", (wallet_id,))
            if user_id is not None:
                cursor.execute("DELETE FROM Users WHERE UserID = %s", (user_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()


# Deposit cash as a user, verify the wallet balance, and clean up afterwards
def test_update_cash_balance(test_db):
    conn = get_connection()
    cursor = conn.cursor()
    user_id = None
    wallet_id = None
    try:
        user_id, wallet_id = register_user(
            "TestBalanceUser",
            "testpass",
            initial_balance=100.0,
        )
        user = load_users()["TestBalanceUser"]

        user.deposit(50.0)
        assert user.balance == 150.0

        cursor.execute(
            """
            SELECT wb.Balance
            FROM WalletBalances wb
            JOIN Currencies c ON c.CurrencyID = wb.CurrencyID
            WHERE wb.WalletID = %s AND c.Symbol = 'USD'
            """,
            (wallet_id,),
        )
        result = cursor.fetchone()
        assert float(result[0]) == 150.0
    finally:
        try:
            if wallet_id is not None:
                cursor.execute(
                    "DELETE FROM WalletBalances WHERE WalletID = %s",
                    (wallet_id,),
                )
                cursor.execute("DELETE FROM Wallets WHERE WalletID = %s", (wallet_id,))
            if user_id is not None:
                cursor.execute("DELETE FROM Users WHERE UserID = %s", (user_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()


# Buy Bitcoin as a user, verify balances and trade rows, and clean up afterwards
def test_record_buy_trade(test_db):
    conn = get_connection()
    cursor = conn.cursor()
    user_id = None
    wallet_id = None
    try:
        user_id, wallet_id = register_user(
            "TestTradeUser",
            "testpass",
            initial_balance=1000.0,
        )
        user = load_users()["TestTradeUser"]
        exchange = CryptoExchange()
        amount = 0.01
        price = exchange.get_market_price("BTC")
        total_usd = amount * price * (1 + user.get_fee_rate())

        exchange.buy_coin(user, "BTC", amount)
        assert user.balance == pytest.approx(1000.0 - total_usd)
        assert user.holdings["BTC"] == amount

        cursor.execute(
            """
            SELECT c.Symbol, wb.Balance
            FROM WalletBalances wb
            JOIN Currencies c ON c.CurrencyID = wb.CurrencyID
            WHERE wb.WalletID = %s
            ORDER BY c.Symbol
            """,
            (wallet_id,),
        )
        balances = {
            symbol: float(balance)
            for symbol, balance in cursor.fetchall()
        }
        assert balances["USD"] == pytest.approx(1000.0 - total_usd)
        assert balances["BTC"] == pytest.approx(amount)

        cursor.execute(
            """
            SELECT t.Amount, t.Price, t.TotalUSD
            FROM Trades t
            WHERE t.UserID = %s
            """,
            (user_id,),
        )
        trade = cursor.fetchone()
        assert float(trade[0]) == pytest.approx(amount)
        assert float(trade[1]) == pytest.approx(price)
        assert float(trade[2]) == pytest.approx(total_usd)
        
    finally:
        try:
            if user_id is not None:
                cursor.execute("DELETE FROM Trades WHERE UserID = %s", (user_id,))
                cursor.execute("DELETE FROM Orders WHERE UserID = %s", (user_id,))
            if wallet_id is not None:
                cursor.execute(
                    "DELETE FROM WalletBalances WHERE WalletID = %s",
                    (wallet_id,),
                )
                cursor.execute("DELETE FROM Wallets WHERE WalletID = %s", (wallet_id,))
            if user_id is not None:
                cursor.execute("DELETE FROM Users WHERE UserID = %s", (user_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()


def test_watchlist_can_be_added_and_removed(test_db):
    conn = get_connection()
    cursor = conn.cursor()
    user_id = None
    wallet_id = None
    try:
        user_id, wallet_id = register_user(
            "TestWatchlistUser",
            "testpass",
            initial_balance=100.0,
        )

        set_watchlisted(user_id, "BTC", True)
        assert load_watchlist(user_id) == {"BTC"}

        set_watchlisted(user_id, "BTC", False)
        assert load_watchlist(user_id) == set()
    finally:
        try:
            if user_id is not None:
                cursor.execute("DELETE FROM Watchlist WHERE UserID = %s", (user_id,))
            if wallet_id is not None:
                cursor.execute("DELETE FROM WalletBalances WHERE WalletID = %s", (wallet_id,))
                cursor.execute("DELETE FROM Wallets WHERE WalletID = %s", (wallet_id,))
            if user_id is not None:
                cursor.execute("DELETE FROM Users WHERE UserID = %s", (user_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()


def test_profile_can_be_updated_and_loaded(test_db):
    conn = get_connection()
    cursor = conn.cursor()
    user_id = None
    wallet_id = None
    try:
        user_id, wallet_id = register_user(
            "TestProfileUser",
            "testpass",
            initial_balance=100.0,
        )
        avatar = b"profile image bytes"

        update_profile(user_id, "Test Profile", "testprofile@example.com", avatar)
        profile = load_profile(user_id)

        assert profile["username"] == "TestProfileUser"
        assert profile["full_name"] == "Test Profile"
        assert profile["email"] == "testprofile@example.com"
        assert profile["avatar"] == avatar
    finally:
        try:
            if user_id is not None:
                cursor.execute("DELETE FROM UserProfiles WHERE UserID = %s", (user_id,))
            if wallet_id is not None:
                cursor.execute("DELETE FROM WalletBalances WHERE WalletID = %s", (wallet_id,))
                cursor.execute("DELETE FROM Wallets WHERE WalletID = %s", (wallet_id,))
            if user_id is not None:
                cursor.execute("DELETE FROM Users WHERE UserID = %s", (user_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()