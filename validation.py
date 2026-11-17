import mysql.connector


def validate_connection(connection):
    if connection is None:
        raise ValueError("Database connection is unavailable.")
    try:
        connection.ping(reconnect=False)
    except mysql.connector.Error as error:
        raise ValueError(f"Database connection failed: {error}") from error
    return connection

#schizo code does not fit maybe with streamlit test
def validate_user(username, user_type, balance, fee_rate):
    username = (username or "").strip()
    if not username:
        raise ValueError("Username is required.")
    if len(username) > 50:
        raise ValueError("Username must be 50 characters or less.")

    user_type = (user_type or "").strip()
    if user_type not in {"Standard", "VIP"}:
        raise ValueError("Type of the user must be 'Standard' or 'VIP'.")

    try:
        balance = float(balance)
    except (TypeError, ValueError):
        raise ValueError("Balance must be a valid number.")
    if balance < 0:
        raise ValueError("Balance cannot be negative.")

    try:
        fee_rate = float(fee_rate)
    except (TypeError, ValueError):
        raise ValueError("FeeRate must be a valid number.")
    if fee_rate <= 0 or fee_rate > 1:
        raise ValueError("FeeRate must be between 0 and 1.")

    return username, user_type, balance, fee_rate

#check for schizo