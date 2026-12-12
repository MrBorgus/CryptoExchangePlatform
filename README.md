# CryptoX Exchange Platform

A simple cryptocurrency exchange platform built with Python, Streamlit, and MySQL. Users can register (`Standard` or `VIP` tiers), deposit/withdraw USD, buy and sell cryptocurrencies, and track their watchlist and trade history.

## Project Structure

- `project.py` — OOP domain models (`User`, `StandardUser`, `VipUser`, `CryptoExchange`).
- `db.py` — MySQL queries and atomic balance/trade persistence.
- `validation.py` — Input and database connection validation helpers.
- `streamlit_test.py` — Streamlit web interface.
- `SQL/schema.sql` — Database schema (`Users`, `Currencies`, `WalletBalances`, `Trades`, `Watchlist`) and initial currency seed data.
- `tests/` — Unit tests (`test_validation.py`, `test_project.py`) and MySQL integration tests (`test_db_integration.py`).

## Setup

1. Create and activate a virtual environment, then install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Configure `.env` with `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` (default: `crypto`).
3. In MySQL, select your database (`USE crypto;`) and run `SQL/schema.sql`. For integration tests, also run `SQL/schema.sql` against `crypto2` (`USE crypto2;`).

## Run

```powershell
streamlit run streamlit_test.py
```

## Tests

```powershell
pytest -v
```
