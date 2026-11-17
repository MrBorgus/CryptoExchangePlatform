import math
import mysql.connector


def validate_connection(connection):
    if connection is None:
        raise ValueError("Database connection is unavailable.")
    try:
        connection.ping(reconnect=False)
    except mysql.connector.Error as error:
        raise ValueError(f"Database connection failed: {error}") from error
    return connection


def validate_username(username):
    if not username or not str(username).strip():
        raise ValueError("Username is required.")
    cleaned = str(username).strip()
    if " " in cleaned:
        raise ValueError("Username cannot contain spaces.")
    if len(cleaned) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if len(cleaned) > 50:
        raise ValueError("Username must be 50 characters or less.")
    if not cleaned.replace("_", "").isalnum():
        raise ValueError("Username can only contain alphanumeric characters and underscores.")
    return cleaned


def validate_password(password):
    if not password or not str(password).strip():
        raise ValueError("Password is required.")
    if len(str(password)) < 4:
        raise ValueError("Password must be at least 4 characters.")
    return str(password)


def validate_amount(amount, field_name="Amount", min_value=0.00001):
    try:
        val = float(amount)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number.")
    if math.isnan(val) or math.isinf(val):
        raise ValueError(f"{field_name} must be a finite number.")
    if val <= 0:
        raise ValueError(f"{field_name} must be greater than zero. Negative numbers and zero are not allowed.")
    if val < min_value:
        raise ValueError(f"{field_name} must be at least {min_value}.")
    return val


def validate_user(username, user_type, balance, fee_rate=None):
    clean_username = validate_username(username)

    user_type = (user_type or "").strip()
    if user_type not in {"Standard", "VIP"}:
        raise ValueError("Type of the user must be 'Standard' or 'VIP'.")

    try:
        balance_val = float(balance)
    except (TypeError, ValueError):
        raise ValueError("Balance must be a valid number.")
    if balance_val < 0:
        raise ValueError("Balance cannot be negative.")

    if fee_rate is not None:
        try:
            fee_rate = float(fee_rate)
        except (TypeError, ValueError):
            raise ValueError("FeeRate must be a valid number.")
        if fee_rate <= 0 or fee_rate > 1:
            raise ValueError("FeeRate must be between 0 and 1.")

    return clean_username, user_type, balance_val, fee_rate
