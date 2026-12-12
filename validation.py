import math
import re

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
    if password is None or not str(password).strip():
        raise ValueError("Password is required.")
    text = str(password)
    if len(text.strip()) < 4:
        raise ValueError("Password must be at least 4 characters.")
    if len(text) > 255:
        raise ValueError("Password must be 255 characters or less.")
    return text


def validate_full_name(full_name):
    cleaned = str(full_name or "").strip()
    if not cleaned:
        raise ValueError("Full name is required.")
    if len(cleaned) > 255:
        raise ValueError("Full name must be 255 characters or less.")
    return cleaned


def validate_email(email):
    cleaned = str(email or "").strip()
    if len(cleaned) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned


def _parse_float(value, field_name):
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number.")


def validate_amount(amount, field_name="Amount", min_value=0.00001):
    val = _parse_float(amount, field_name)
    if math.isnan(val) or math.isinf(val):
        raise ValueError(f"{field_name} must be a finite number.")
    if val <= 0:
        raise ValueError(
            f"{field_name} must be greater than zero. Negative numbers and zero are not allowed."
        )
    if val < min_value:
        raise ValueError(f"{field_name} must be at least {min_value}.")
    return val
