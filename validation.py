import math
import re
from io import BytesIO

import mysql.connector
from PIL import Image, ImageOps, UnidentifiedImageError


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


def validate_profile_image(image_data):
    if not image_data:
        raise ValueError("Choose a profile photo to upload.")
    if len(image_data) > 2 * 1024 * 1024:
        raise ValueError("Profile photos must be 2 MB or smaller.")

    try:
        with Image.open(BytesIO(image_data)) as source:
            if source.format not in {"JPEG", "PNG"}:
                raise ValueError("Profile photos must be PNG or JPEG images.")
            if max(source.size) > 4096:
                raise ValueError("Profile photos must be no larger than 4096 pixels per side.")
            image = ImageOps.fit(source.convert("RGB"), (256, 256))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Upload a valid PNG or JPEG image.") from error

    output = BytesIO()
    image.save(output, format="JPEG", quality=85, optimize=True)
    return output.getvalue()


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
        raise ValueError(f"{field_name} must be greater than zero. Negative numbers and zero are not allowed.")
    if val < min_value:
        raise ValueError(f"{field_name} must be at least {min_value}.")
    return val


def validate_user(username, user_type, balance, fee_rate=None):
    clean_username = validate_username(username)

    user_type = (user_type or "").strip()
    if user_type not in {"Standard", "VIP"}:
        raise ValueError("Type of the user must be 'Standard' or 'VIP'.")

    balance_val = _parse_float(balance, "Balance")
    if balance_val < 0:
        raise ValueError("Balance cannot be negative.")

    if fee_rate is not None:
        fee_rate = _parse_float(fee_rate, "FeeRate")
        if fee_rate <= 0 or fee_rate > 1:
            raise ValueError("FeeRate must be between 0 and 1.")

    return clean_username, user_type, balance_val, fee_rate
