# Report
## 1. Ruff finding

```
F401 `getpass.getpass` imported but unused
 --> project.py:1:21
```

`getpass` was imported at the top of `project.py` from an older version of the code and was never used, so I removed it.

## 2. Refactoring (`validation.py`)

`float()` conversion with `try/except` was written three times in `validation.py`, so I moved it into one helper function `_parse_float`.

Before:

```python
try:
    val = float(amount)
except (TypeError, ValueError):
    raise ValueError(f"{field_name} must be a valid number.")
```

After:

```python
def _parse_float(value, field_name):
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number.")
```

## 3. Pytest output

```
tests/test_db_integration.py::test_register_user PASSED                  
tests/test_validation.py::test_validate_username_strips_valid_namePASSED                     [ 14%]
tests/test_validation.py::test_validate_username_rejects_spaces PASSED                        [ 28%]
tests/test_validation.py::test_validate_password_rejects_short_password PASSED                [ 42%]
tests/test_validation.py::test_validate_amount_rejects_zero_and_negative PASSED               [ 57%]
tests/test_validation.py::test_validate_user_rejects_invalid_numbers PASSED                   [ 71%]
tests/test_validation.py::test_validate_username_rejects_too_short PASSED                     [ 85%]
tests/test_validation.py::test_validate_amount_rejects_below_minimum PASSED                   [100%]

7 passed in 0.05s
```
