# CryptoX Exchange Platform

A simulated cryptocurrency exchange web application built with Python, Streamlit, and MySQL. It lets users manage a USD wallet, trade cryptocurrencies with tier-based fees, and track their portfolio and trade history.

## Features

- **Account Tiers & Auth**: Register or log in as `Standard` (0.2% trading fee) or `VIP` (0.1% trading fee).
- **USD Wallet**: Deposit and withdraw USD funds with balance validation.
- **Crypto Trading**: Buy and sell cryptocurrencies (`BTC`, `ETH`, `SOL`) with real-time fee and total previews.
- **Wishlist**: Star favorite market assets and view them in a dedicated Wishlist tab.
- **Profile & History**: Edit profile details (full name, email), inspect crypto holdings, and review recent trades.

## Project Structure

- `streamlit_test.py` — Streamlit web interface.
- `project.py` — OOP domain models (`User`, `StandardUser`, `VipUser`, `CryptoExchange`).
- `db.py` — MySQL queries and transactional persistence.
- `validation.py` — Input and DB connection validators.
- `schema.sql` — MySQL database schema (`Users`, `Currencies`, `WalletBalances`, `Trades`, `Watchlist`) and seed data.
- `tests/` — Unit tests (`test_validation.py`, `test_project.py`) and MySQL integration tests (`test_db_integration.py`).

## Setup

1. Create and activate a virtual environment, then install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Create a `.env` file with `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` (defaults: `localhost`, `root`, empty password, `crypto`).
3. Run `schema.sql` in MySQL to create the `crypto` database, tables, and seed currencies. (For MySQL integration tests, also create and initialize the `crypto2` database with the same schema.)

## Usage

Start the Streamlit app:

```powershell
streamlit run streamlit_test.py
```

- **Log in / Create account**: Sign in or register with an initial USD deposit and account tier.
- **Markets / Wishlist**: Star coins to bookmark them and click **Details** to buy or sell.
- **Profile**: Update your profile, deposit or withdraw USD, and view your holdings and recent trades.

## Tests

Run unit tests (no database required):

```powershell
pytest tests/test_validation.py tests/test_project.py -v
```

Run the full test suite (including MySQL integration tests against `crypto2`):

```powershell
pytest -v
```
