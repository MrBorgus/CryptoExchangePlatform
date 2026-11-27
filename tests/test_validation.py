import pytest

from validation import (
    validate_amount,
    validate_password,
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


# Require initial deposit to be at least $1.00
def test_validate_amount_rejects_below_minimum():
    with pytest.raises(ValueError, match="at least 1.0"):
        validate_amount(0.5, field_name="Initial Deposit", min_value=1.0)
