import pytest

from validation import (
    validate_amount,
    validate_email,
    validate_full_name,
    validate_password,
    validate_username,
)


def test_validate_username_strips_valid_name():
    assert validate_username("  Alice_1  ") == "Alice_1"


def test_validate_username_rejects_spaces():
    with pytest.raises(ValueError, match="spaces"):
        validate_username("Alice Smith")


def test_validate_username_rejects_too_short():
    with pytest.raises(ValueError, match="at least 3"):
        validate_username("ab")


def test_validate_password_rejects_short_and_padded_passwords():
    with pytest.raises(ValueError, match="at least 4"):
        validate_password("123")
    with pytest.raises(ValueError, match="at least 4"):
        validate_password("   a")


def test_validate_amount_rejects_zero_and_negative():
    with pytest.raises(ValueError, match="greater than zero"):
        validate_amount(0, field_name="Buy amount")
    with pytest.raises(ValueError, match="greater than zero"):
        validate_amount(-5.0, field_name="Buy amount")


def test_validate_amount_rejects_non_numeric_and_below_minimum():
    with pytest.raises(ValueError, match="valid number"):
        validate_amount("abc", field_name="Deposit")
    with pytest.raises(ValueError, match="at least 1.0"):
        validate_amount(0.5, field_name="Initial Deposit", min_value=1.0)


def test_validate_full_name_and_email():
    assert validate_full_name("  Alex Smith  ") == "Alex Smith"
    assert validate_email("alex@example.com") == "alex@example.com"
    with pytest.raises(ValueError, match="Full name is required"):
        validate_full_name(" ")
    with pytest.raises(ValueError, match="valid email"):
        validate_email("not-an-email")
