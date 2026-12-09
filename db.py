import os
import mysql.connector
from dotenv import load_dotenv
from project import StandardUser, VipUser

load_dotenv()


def get_connection():
    # Open a MySQL connection using environment settings and fallback defaults.
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "crypto"),
    )


def load_market():
    # Load cryptocurrency symbols and prices into a dictionary.
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Symbol, PriceUSD FROM Currencies WHERE Symbol != 'USD';")
    market = {symbol: float(price) for symbol, price in cursor.fetchall()}
    cursor.close()
    conn.close()
    return market


def load_market_assets():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT Symbol, Name FROM Currencies "
            "WHERE Symbol != 'USD' ORDER BY Symbol;"
        )
        return [
            {
                "symbol": row["Symbol"],
                "name": row["Name"],
            }
            for row in cursor.fetchall()
        ]
    finally:
        cursor.close()
        conn.close()


def load_watchlist(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT c.Symbol
            FROM Watchlist w
            JOIN Currencies c ON c.CurrencyID = w.CurrencyID
            WHERE w.UserID = %s;
            """,
            (user_id,),
        )
        return {row[0] for row in cursor.fetchall()}
    finally:
        cursor.close()
        conn.close()


def set_watchlisted(user_id, symbol, is_added):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT CurrencyID FROM Currencies WHERE Symbol = %s;",
            (symbol,),
        )
        currency = cursor.fetchone()
        if currency is None:
            raise ValueError(f"{symbol} is not available in the market.")

        if is_added:
            cursor.execute(
                "INSERT IGNORE INTO Watchlist (UserID, CurrencyID) VALUES (%s, %s);",
                (user_id, currency[0]),
            )
        else:
            cursor.execute(
                "DELETE FROM Watchlist WHERE UserID = %s AND CurrencyID = %s;",
                (user_id, currency[0]),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def load_profile(user_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT u.Username, u.Email, p.FullName, p.Avatar
            FROM Users u
            LEFT JOIN UserProfiles p ON p.UserID = u.UserID
            WHERE u.UserID = %s;
            """,
            (user_id,),
        )
        profile = cursor.fetchone()
        if profile is None:
            raise ValueError("User profile was not found.")
        return {
            "username": profile["Username"],
            "email": profile["Email"],
            "full_name": profile["FullName"] or "",
            "avatar": profile["Avatar"],
        }
    finally:
        cursor.close()
        conn.close()


def update_profile(user_id, full_name, email, avatar=None):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT UserID FROM Users WHERE UserID = %s FOR UPDATE;", (user_id,))
        if cursor.fetchone() is None:
            raise ValueError("User account was not found.")

        cursor.execute(
            "SELECT UserID FROM Users WHERE Email = %s AND UserID != %s;",
            (email, user_id),
        )
        if cursor.fetchone() is not None:
            raise ValueError("That email address is already in use.")

        cursor.execute("UPDATE Users SET Email = %s WHERE UserID = %s;", (email, user_id))
        if avatar is None:
            cursor.execute(
                """
                INSERT INTO UserProfiles (UserID, FullName) VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE FullName = VALUES(FullName);
                """,
                (user_id, full_name),
            )
        else:
            cursor.execute(
                """
                INSERT INTO UserProfiles (UserID, FullName, Avatar) VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    FullName = VALUES(FullName),
                    Avatar = VALUES(Avatar);
                """,
                (user_id, full_name, avatar),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def load_users():
    # Rebuild user objects and their positive crypto holdings from database rows.
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT u.UserID, u.Username, u.UserType, w.WalletID, COALESCE(wb.Balance, 0) AS Balance
        FROM Users u
        JOIN Wallets w ON u.UserID = w.UserID
        LEFT JOIN Currencies c ON c.Symbol = 'USD'
        LEFT JOIN WalletBalances wb ON w.WalletID = wb.WalletID AND wb.CurrencyID = c.CurrencyID;
    """)
    rows = cursor.fetchall()

    users = {}
    for r in rows:
        # Choose the account type based on the stored user role.
        cls = VipUser if r.get("UserType") == "VIP" else StandardUser
        user = cls(r["Username"], float(r["Balance"]), user_id=r["UserID"], wallet_id=r["WalletID"])

        cursor.execute("""
            SELECT c.Symbol, wb.Balance
            FROM WalletBalances wb
            JOIN Currencies c ON wb.CurrencyID = c.CurrencyID
            WHERE wb.WalletID = %s AND c.Symbol != 'USD' AND wb.Balance > 0;
        """, (r["WalletID"],))
        for h in cursor.fetchall():
            user.holdings[h["Symbol"]] = float(h["Balance"])

        users[r["Username"]] = user

    cursor.close()
    conn.close()
    return users


def update_cash_balance(wallet_id, amount, is_deposit=True):
    # Add or subtract a positive cash amount from a wallet.
    if amount is None or float(amount) <= 0:
        raise ValueError("Cash amount must be greater than zero.")
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT CurrencyID FROM Currencies WHERE Symbol = 'USD';")
        usd_id = cursor.fetchone()[0]
        op = "+" if is_deposit else "-"
        cursor.execute(
            f"UPDATE WalletBalances SET Balance = Balance {op} %s WHERE WalletID = %s AND CurrencyID = %s;",
            (amount, wallet_id, usd_id),
        )
        conn.commit()
    except Exception as e:
        # Undo all balance changes if any database operation fails.
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


def register_user(username, password, email=None, user_type="Standard", initial_balance=0.0):
    # Create a user, wallet, and starting USD balance in one transaction.
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if not email:
            email = f"{username.lower().strip()}@cryptox.com"

        cursor.execute("SELECT UserID FROM Users WHERE Username = %s OR Email = %s;", (username, email))
        if cursor.fetchone():
            raise ValueError(f"Username '{username}' is already registered.")

        cursor.execute(
            "INSERT INTO Users (Username, Email, Password, UserType) VALUES (%s, %s, %s, %s);",
            (username, email, password, user_type),
        )
        user_id = cursor.lastrowid

        cursor.execute("INSERT INTO Wallets (UserID) VALUES (%s);", (user_id,))
        wallet_id = cursor.lastrowid

        cursor.execute("SELECT CurrencyID FROM Currencies WHERE Symbol = 'USD';")
        usd_id = cursor.fetchone()[0]

        cursor.execute(
            "INSERT INTO WalletBalances (WalletID, CurrencyID, Balance) VALUES (%s, %s, %s);",
            (wallet_id, usd_id, initial_balance),
        )
        conn.commit()
        return user_id, wallet_id
    except Exception as e:
        # Roll back account setup if any required insert fails.
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


def authenticate_user(username_or_email, password):
    # Find an account matching the username or email and password.
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM Users WHERE (Username = %s OR Email = %s) AND Password = %s;",
        (username_or_email, username_or_email, password),
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user


def record_trade(user_id, wallet_id, coin, side, amount, price, total_usd):
    # Record a completed buy or sell and update both USD and coin balances.
    if amount is None or float(amount) <= 0:
        raise ValueError("Trade amount must be greater than zero.")
    if total_usd is None or float(total_usd) <= 0:
        raise ValueError("Trade total value must be greater than zero.")
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT CurrencyID, Symbol FROM Currencies WHERE Symbol IN ('USD', %s);", (coin,))
        currency_map = {symbol: cid for cid, symbol in cursor.fetchall()}
        usd_id = currency_map["USD"]
        coin_id = currency_map[coin]

        # Buying subtracts cash and adds the purchased coin.
        if side == "BUY":
            cursor.execute(
                "UPDATE WalletBalances SET Balance = Balance - %s WHERE WalletID = %s AND CurrencyID = %s;",
                (total_usd, wallet_id, usd_id),
            )
            cursor.execute("""
                INSERT INTO WalletBalances (WalletID, CurrencyID, Balance)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE Balance = Balance + VALUES(Balance);
            """, (wallet_id, coin_id, amount))
        else:  # Selling adds cash and subtracts the sold coin.
            cursor.execute(
                "UPDATE WalletBalances SET Balance = Balance + %s WHERE WalletID = %s AND CurrencyID = %s;",
                (total_usd, wallet_id, usd_id),
            )
            cursor.execute(
                "UPDATE WalletBalances SET Balance = Balance - %s WHERE WalletID = %s AND CurrencyID = %s;",
                (amount, wallet_id, coin_id),
            )

        cursor.execute("""
            INSERT INTO Orders (UserID, CurrencyID, OrderType, Status, Amount, Price)
            VALUES (%s, %s, %s, 'COMPLETED', %s, %s);
        """, (user_id, coin_id, side, amount, price))
        order_id = cursor.lastrowid

        # Store the completed trade against its order for reporting.
        cursor.execute("""
            INSERT INTO Trades (OrderID, UserID, CurrencyID, Amount, Price, TotalUSD)
            VALUES (%s, %s, %s, %s, %s, %s);
        """, (order_id, user_id, coin_id, amount, price, total_usd))

        conn.commit()
    except Exception as e:
        # Roll back balances and trade records together on failure.
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES;")
        tables = [t[0] for t in cursor.fetchall()]
        print("Connected successfully to database:", os.getenv("MYSQL_DATABASE", "crypto"))
        print("Tables in database:", tables)
        cursor.close()
        conn.close()
        print("Market:", load_market())
        print("Users:", list(load_users().keys()))
    except Exception as err:
        print("Database connection error:", err)
