import pytest

from db import (
    authenticate_user,
    change_cash_balance,
    execute_trade,
    get_connection,
    load_market,
    load_profile,
    load_trades,
    load_user,
    load_watchlist,
    register_user,
    set_watchlisted,
    update_profile,
)
from project import CryptoExchange


@pytest.fixture
def test_db(monkeypatch):
    monkeypatch.setenv("MYSQL_DATABASE", "crypto2")
    conn = get_connection()
    try:
        assert conn.database == "crypto2"
    finally:
        conn.close()


def _cleanup_user(username):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Users WHERE Username = %s;", (username,))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def test_register_and_authenticate_user(test_db):
    _cleanup_user("TestUser")
    try:
        user_id = register_user("TestUser", "testpass", initial_balance=100.0)
        assert user_id > 0

        auth = authenticate_user("TestUser", "testpass")
        assert auth is not None
        assert auth["Username"] == "TestUser"
        assert authenticate_user("TestUser", "wrongpass") is None
    finally:
        _cleanup_user("TestUser")


def test_deposit_and_withdraw_cash_balance(test_db):
    _cleanup_user("TestBalanceUser")
    try:
        user_id = register_user("TestBalanceUser", "testpass", initial_balance=100.0)
        user = load_user(user_id)

        change_cash_balance(user, 50.0, is_deposit=True)
        assert user.balance == 150.0

        change_cash_balance(user, 30.0, is_deposit=False)
        assert user.balance == 120.0
        assert load_user(user_id).balance == 120.0
    finally:
        _cleanup_user("TestBalanceUser")


def test_execute_buy_and_sell_trades(test_db):
    _cleanup_user("TestTradeUser")
    try:
        user_id = register_user("TestTradeUser", "testpass", initial_balance=1000.0)
        user = load_user(user_id)
        exchange = CryptoExchange(load_market())

        execute_trade(exchange, user, "BTC", "BUY", 0.01)
        reloaded = load_user(user_id)
        assert reloaded.holdings["BTC"] == pytest.approx(0.01)

        execute_trade(exchange, reloaded, "BTC", "SELL", 0.01)
        after_sell = load_user(user_id)
        assert "BTC" not in after_sell.holdings

        trades = load_trades(user_id)
        assert len(trades) == 2
        assert [t["Side"] for t in trades] == ["SELL", "BUY"]
    finally:
        _cleanup_user("TestTradeUser")


def test_watchlist_can_be_added_and_removed(test_db):
    _cleanup_user("TestWatchlistUser")
    try:
        user_id = register_user("TestWatchlistUser", "testpass", initial_balance=100.0)
        set_watchlisted(user_id, "BTC", True)
        assert load_watchlist(user_id) == {"BTC"}

        set_watchlisted(user_id, "BTC", False)
        assert load_watchlist(user_id) == set()
    finally:
        _cleanup_user("TestWatchlistUser")


def test_profile_can_be_updated_and_loaded(test_db):
    _cleanup_user("TestProfileUser")
    try:
        user_id = register_user("TestProfileUser", "testpass", initial_balance=100.0)
        update_profile(user_id, "Test Profile", "testprofile@example.com")
        profile = load_profile(user_id)

        assert profile["username"] == "TestProfileUser"
        assert profile["full_name"] == "Test Profile"
        assert profile["email"] == "testprofile@example.com"
    finally:
        _cleanup_user("TestProfileUser")
