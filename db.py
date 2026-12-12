import os

import mysql.connector
from dotenv import load_dotenv

from project import StandardUser, VipUser

load_dotenv()


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "crypto"),
    )


def load_market_assets():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            "SELECT Symbol, Name, PriceUSD FROM Currencies "
            "WHERE Symbol != 'USD' ORDER BY Symbol;"
        )
        return [
            {
                "symbol": row["Symbol"],
                "name": row["Name"],
                "price": float(row["PriceUSD"]),
            }
            for row in cursor.fetchall()
        ]
    finally:
        cursor.close()
        conn.close()


def load_market():
    return {asset["symbol"]: asset["price"] for asset in load_market_assets()}


# Create user and starting USD balance together, rolling back if either insert fails
def register_user(username, password, email=None, user_type="Standard", initial_balance=0.0):
    if not email:
        email = f"{username.lower().strip()}@cryptox.com"

    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            "SELECT Username, Email FROM Users WHERE Username = %s OR Email = %s;",
            (username, email),
        )
        for row in cursor.fetchall():
            if row["Username"].lower() == username.lower():
                raise ValueError(f"Username '{username}' is already registered.")
            if row["Email"].lower() == email.lower():
                raise ValueError(f"Email '{email}' is already in use.")

        cursor.execute("SELECT CurrencyID FROM Currencies WHERE Symbol = 'USD' LIMIT 1;")
        usd_row = cursor.fetchone()
        if usd_row is None:
            raise ValueError("USD currency is missing from Currencies table.")

        cursor.execute(
            "INSERT INTO Users (Username, Email, Password, UserType) VALUES (%s, %s, %s, %s);",
            (username, email, password, user_type),
        )
        user_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO WalletBalances (UserID, CurrencyID, Balance) VALUES (%s, %s, %s);",
            (user_id, usd_row["CurrencyID"], round(float(initial_balance), 8)),
        )
        conn.commit()
        return user_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def authenticate_user(username, password):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            "SELECT UserID, Username, Email, FullName, UserType "
            "FROM Users WHERE Username = %s AND Password = %s LIMIT 1;",
            (username, password),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


# Rebuild the right User subclass (VIP or Standard) with its USD and coin balances
def load_user(user_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            """
            SELECT u.UserID, u.Username, u.UserType, COALESCE(wb.Balance, 0) AS Balance
            FROM Users u
            LEFT JOIN Currencies c ON c.Symbol = 'USD'
            LEFT JOIN WalletBalances wb ON wb.UserID = u.UserID AND wb.CurrencyID = c.CurrencyID
            WHERE u.UserID = %s
            LIMIT 1;
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        cls = VipUser if row["UserType"] == "VIP" else StandardUser
        user = cls(row["Username"], float(row["Balance"]), user_id=row["UserID"])

        cursor.execute(
            """
            SELECT c.Symbol, wb.Balance
            FROM WalletBalances wb
            JOIN Currencies c ON c.CurrencyID = wb.CurrencyID
            WHERE wb.UserID = %s AND c.Symbol != 'USD' AND wb.Balance > 0;
            """,
            (user_id,),
        )
        for holding in cursor.fetchall():
            user.holdings[holding["Symbol"]] = round(float(holding["Balance"]), 8)
        return user
    finally:
        cursor.close()
        conn.close()


def load_profile(user_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            "SELECT Username, Email, FullName FROM Users WHERE UserID = %s LIMIT 1;",
            (user_id,),
        )
        profile = cursor.fetchone()
        if profile is None:
            raise ValueError("User profile was not found.")
        return {
            "username": profile["Username"],
            "email": profile["Email"],
            "full_name": profile["FullName"] or "",
        }
    finally:
        cursor.close()
        conn.close()


def update_profile(user_id, full_name, email):
    conn = get_connection()
    cursor = conn.cursor(buffered=True)
    try:
        # Lock user row during update and check that no other account uses this email
        cursor.execute("SELECT UserID FROM Users WHERE UserID = %s FOR UPDATE;", (user_id,))
        if cursor.fetchone() is None:
            raise ValueError("User account was not found.")

        cursor.execute(
            "SELECT UserID FROM Users WHERE Email = %s AND UserID != %s LIMIT 1;",
            (email, user_id),
        )
        if cursor.fetchone() is not None:
            raise ValueError("That email address is already in use.")

        cursor.execute(
            "UPDATE Users SET FullName = %s, Email = %s WHERE UserID = %s;",
            (full_name, email, user_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def change_cash_balance(user, amount, is_deposit=True):
    amount = round(float(amount), 8)
    if amount <= 0:
        raise ValueError("Cash amount must be greater than zero.")
    if not is_deposit and user.balance < amount:
        raise ValueError("Insufficient balance for withdrawal.")

    conn = get_connection()
    cursor = conn.cursor(buffered=True)
    try:
        cursor.execute("SELECT CurrencyID FROM Currencies WHERE Symbol = 'USD' LIMIT 1;")
        usd_row = cursor.fetchone()
        if usd_row is None:
            raise ValueError("USD currency is missing from Currencies table.")
        usd_id = usd_row[0]

        if is_deposit:
            cursor.execute(
                """
                INSERT INTO WalletBalances (UserID, CurrencyID, Balance)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE Balance = Balance + %s;
                """,
                (user.user_id, usd_id, amount, amount),
            )
        else:
            # Check Balance >= amount in SQL too so concurrent withdrawals can't go below zero
            cursor.execute(
                """
                UPDATE WalletBalances
                SET Balance = Balance - %s
                WHERE UserID = %s AND CurrencyID = %s AND Balance >= %s;
                """,
                (amount, user.user_id, usd_id, amount),
            )
            if cursor.rowcount == 0:
                raise ValueError("Insufficient balance for withdrawal.")

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    # Update Python user object only after database commit succeeds
    return user.deposit(amount) if is_deposit else user.withdraw(amount)


# Save both wallet balance changes and the trade log in a single transaction
def execute_trade(exchange, user, coin, side, amount):
    amount = round(float(amount), 8)
    price, _, total_usd = exchange.quote_trade(user, coin, side, amount)

    if side == "BUY" and user.balance < total_usd:
        raise ValueError("Insufficient funds to complete the purchase.")
    if side == "SELL" and round(user.holdings.get(coin, 0), 8) < amount:
        raise ValueError(f"You do not own enough {coin} to sell.")

    conn = get_connection()
    cursor = conn.cursor(buffered=True)
    try:
        cursor.execute(
            "SELECT CurrencyID, Symbol FROM Currencies WHERE Symbol IN ('USD', %s);",
            (coin,),
        )
        currency_map = {symbol: cid for cid, symbol in cursor.fetchall()}
        if "USD" not in currency_map or coin not in currency_map:
            raise ValueError(f"{coin} is not available in the market.")
        usd_id = currency_map["USD"]
        coin_id = currency_map[coin]

        if side == "BUY":
            cursor.execute(
                """
                UPDATE WalletBalances
                SET Balance = Balance - %s
                WHERE UserID = %s AND CurrencyID = %s AND Balance >= %s;
                """,
                (total_usd, user.user_id, usd_id, total_usd),
            )
            if cursor.rowcount == 0:
                raise ValueError("Insufficient funds to complete the purchase.")
            cursor.execute(
                """
                INSERT INTO WalletBalances (UserID, CurrencyID, Balance)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE Balance = Balance + %s;
                """,
                (user.user_id, coin_id, amount, amount),
            )
        elif side == "SELL":
            cursor.execute(
                """
                UPDATE WalletBalances
                SET Balance = Balance - %s
                WHERE UserID = %s AND CurrencyID = %s AND Balance >= %s;
                """,
                (amount, user.user_id, coin_id, amount),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"You do not own enough {coin} to sell.")
            cursor.execute(
                """
                INSERT INTO WalletBalances (UserID, CurrencyID, Balance)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE Balance = Balance + %s;
                """,
                (user.user_id, usd_id, total_usd, total_usd),
            )
        else:
            raise ValueError("Trade side must be 'BUY' or 'SELL'.")

        cursor.execute(
            """
            INSERT INTO Trades (UserID, CurrencyID, Side, Amount, Price, TotalUSD)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (user.user_id, coin_id, side, amount, price, total_usd),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    return (
        exchange.buy_coin(user, coin, amount)
        if side == "BUY"
        else exchange.sell_coin(user, coin, amount)
    )


def load_trades(user_id, limit=10):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            """
            SELECT t.Side, c.Symbol, t.Amount, t.Price, t.TotalUSD, t.CreatedAt
            FROM Trades t
            JOIN Currencies c ON c.CurrencyID = t.CurrencyID
            WHERE t.UserID = %s
            ORDER BY t.TradeID DESC
            LIMIT %s;
            """,
            (user_id, limit),
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def load_watchlist(user_id):
    conn = get_connection()
    cursor = conn.cursor(buffered=True)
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
    cursor = conn.cursor(buffered=True)
    try:
        cursor.execute("SELECT CurrencyID FROM Currencies WHERE Symbol = %s LIMIT 1;", (symbol,))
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
