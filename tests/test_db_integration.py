import pytest

from db import get_connection, register_user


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
            "SELECT Username, UserType FROM users WHERE Username = %s",
            ("TestUser",),
        )
        result = cursor.fetchone()
        assert result == ("TestUser", "Standard")
    finally:
        try:
            if wallet_id is not None:
                cursor.execute("DELETE FROM walletbalances WHERE WalletID = %s", (wallet_id,))
                cursor.execute("DELETE FROM wallets WHERE WalletID = %s", (wallet_id,))
            if user_id is not None:
                cursor.execute("DELETE FROM users WHERE UserID = %s", (user_id,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()
