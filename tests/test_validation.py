from io import BytesIO

import pytest
from PIL import Image

from validation import (
    validate_amount,
    validate_email,
    validate_full_name,
    validate_password,
    validate_profile_image,
    validate_user,
    validate_username,
)


# Make sure extra spaces around a valid username get trimmed
def test_validate_username_strips_valid_name():
    assert validate_username("  Alice_1  ") == "Alice_1"


# Usernames with spaces inside should not be allowed
def test_validate_username_rejects_spaces():
    with pytest.raises(ValueError, match="spaces"):
        validate_username("Alice Smith")


# Block short passwords under 4 characters
def test_validate_password_rejects_short_password():
    with pytest.raises(ValueError, match="at least 4"):
        validate_password("123")


# Prevent buying or selling 0 or negative coin amounts
def test_validate_amount_rejects_zero_and_negative():
    with pytest.raises(ValueError, match="greater than zero"):
        validate_amount(0, field_name="Buy amount")
    with pytest.raises(ValueError, match="greater than zero"):
        validate_amount(-5.0, field_name="Buy amount")


# Catch non-numeric inputs for balance and fee rate
def test_validate_user_rejects_invalid_numbers():
    with pytest.raises(ValueError, match="Balance must be a valid number"):
        validate_user("Alice", "Standard", "abc")
    with pytest.raises(ValueError, match="FeeRate must be a valid number"):
        validate_user("Alice", "VIP", 100.0, fee_rate="bad")


# Block usernames shorter than 3 characters
def test_validate_username_rejects_too_short():
    with pytest.raises(ValueError, match="at least 3"):
        validate_username("ab")


def test_validate_full_name_and_email():
    assert validate_full_name("  Alex Smith  ") == "Alex Smith"
    assert validate_email("alex@example.com") == "alex@example.com"
    with pytest.raises(ValueError, match="Full name is required"):
        validate_full_name(" ")
    with pytest.raises(ValueError, match="valid email"):
        validate_email("not-an-email")


def test_validate_profile_image_resizes_to_avatar():
    source = BytesIO()
    Image.new("RGB", (32, 24), color="blue").save(source, format="PNG")

    normalized = validate_profile_image(source.getvalue())

    with Image.open(BytesIO(normalized)) as image:
        assert image.format == "JPEG"
        assert image.size == (256, 256)


def test_validate_profile_image_rejects_invalid_and_oversized_files():
    with pytest.raises(ValueError, match="valid PNG or JPEG"):
        validate_profile_image(b"not an image")
    with pytest.raises(ValueError, match="2 MB or smaller"):
        validate_profile_image(b"x" * (2 * 1024 * 1024 + 1))


# Require initial deposit to be at least $1.00
def test_validate_amount_rejects_below_minimum():
    with pytest.raises(ValueError, match="at least 1.0"):
        validate_amount(0.5, field_name="Initial Deposit", min_value=1.0)
