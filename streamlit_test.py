import mysql.connector
import streamlit as st

import db
from project import CryptoExchange
from validation import (
    validate_amount,
    validate_connection,
    validate_password,
    validate_username,
)

st.set_page_config(page_title="CryptoX Exchange", page_icon="🪙", layout="centered")
st.title("CryptoX Trading Platform")

# Validate Database Connection & Initialize Global State
if "users" not in st.session_state:
    try:
        connection = validate_connection(db.get_connection())
        connection.close()
        st.session_state.users = db.load_users()
        st.session_state.exchange = CryptoExchange()
    except (ValueError, mysql.connector.Error) as error:
        st.error(str(error))
        st.stop()

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

exchange = st.session_state.exchange

# ----------------- AUTHENTICATION (LOGIN / REGISTER) -----------------
if not st.session_state.logged_in_user:
    st.subheader("Welcome to CryptoX")
    auth_tab1, auth_tab2 = st.tabs(["🔑 Login", "📝 Register"])

    with auth_tab1:
        st.markdown("##### Log in to your account")
        login_id = st.text_input("Username", key="login_id")
        login_pwd = st.text_input("Password", type="password", key="login_pwd")

        if st.button("Log In", use_container_width=True):
            try:
                clean_id = validate_username(login_id)
                clean_pwd = validate_password(login_pwd)
                user_row = db.authenticate_user(clean_id, clean_pwd)
                if user_row:
                    st.session_state.logged_in_user = user_row["Username"]
                    st.session_state.users = db.load_users()
                    st.success(f"Welcome back, {user_row['Username']}!")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
            except ValueError as error:
                st.error(str(error))

    with auth_tab2:
        st.markdown("##### Create a new trader account")
        reg_username = st.text_input("Username", key="reg_username")
        reg_pwd = st.text_input("Password", type="password", key="reg_pwd")
        reg_type = st.radio("Account Type", ["Standard (0.2% fee)", "VIP (0.1% fee)"], horizontal=True)
        reg_initial = st.number_input("Initial Deposit ($)", min_value=1.0, value=1000.0, step=100.0)

        if st.button("Register & Open Wallet", use_container_width=True):
            try:
                clean_username = validate_username(reg_username)
                clean_password = validate_password(reg_pwd)
                clean_balance = validate_amount(reg_initial, field_name="Initial Deposit", min_value=1.0)
                u_type = "VIP" if "VIP" in reg_type else "Standard"

                db.register_user(
                    clean_username,
                    clean_password,
                    user_type=u_type,
                    initial_balance=clean_balance,
                )
                st.session_state.users = db.load_users()
                st.session_state.logged_in_user = clean_username
                st.success("Account registered successfully! Logging you in...")
                st.rerun()
            except ValueError as error:
                st.error(str(error))
            except Exception as e:
                st.error(str(e))

else:
    # ----------------- LOGGED IN DASHBOARD -----------------
    current_username = st.session_state.logged_in_user

    # Keep session user synced with database
    if current_username not in st.session_state.users:
        st.session_state.users = db.load_users()

    user = st.session_state.users[current_username]

    # Header & Logout
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.markdown(f"### Trader: **{user.username}** (`{type(user).__name__}`)")
    with top_col2:
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()

    # Dynamic metric placeholder so it updates immediately without page reloads
    metric_placeholder = st.empty()
    metric_placeholder.metric(
        label="Available Cash (USD)",
        value=f"${user.balance:.5f}",
        delta=f"Fee Rate: {user.get_fee_rate() * 100:.1f}%",
    )

    st.divider()

    # ----------------- DEPOSIT & WITHDRAW -----------------
    st.subheader("💵 Wallet Operations")
    fund_col1, fund_col2 = st.columns([2, 2])

    with fund_col1:
        cash_amount = st.number_input("Amount (USD)", value=0.0, step=50.0, format="%.2f")

    with fund_col2:
        st.write("")
        st.write("")
        btn_dep_col, btn_wdr_col = st.columns(2)
        with btn_dep_col:
            if st.button("➕ Deposit", use_container_width=True):
                try:
                    clean_deposit = validate_amount(cash_amount, field_name="Deposit amount", min_value=0.01)
                    msg = user.deposit(clean_deposit)
                    st.success(msg)
                    metric_placeholder.metric(
                        label="Available Cash (USD)",
                        value=f"${user.balance:.5f}",
                        delta=f"Fee Rate: {user.get_fee_rate() * 100:.1f}%",
                    )
                except ValueError as error:
                    st.error(str(error))

        with btn_wdr_col:
            if st.button("➖ Withdraw", use_container_width=True):
                try:
                    clean_withdraw = validate_amount(cash_amount, field_name="Withdrawal amount", min_value=0.01)
                    if clean_withdraw > user.balance:
                        raise ValueError(f"Insufficient funds: cannot withdraw ${clean_withdraw:.5f} (available: ${user.balance:.5f}).")
                    msg = user.withdraw(clean_withdraw)
                    st.success(msg)
                    metric_placeholder.metric(
                        label="Available Cash (USD)",
                        value=f"${user.balance:.5f}",
                        delta=f"Fee Rate: {user.get_fee_rate() * 100:.1f}%",
                    )
                except ValueError as error:
                    st.error(str(error))

    st.divider()

    # ----------------- TRADING (BUY / SELL) -----------------
    st.subheader("📈 Trade Cryptocurrencies")
    trade_col1, trade_col2 = st.columns(2)

    with trade_col1:
        coin = st.selectbox("Choose Cryptocurrency", list(exchange.market.keys()))
        price = exchange.get_market_price(coin)
        st.caption(f"Current Market Price: **${price:,.2f}**")

    with trade_col2:
        trade_amount = st.number_input("Coin Amount", value=0.0, step=0.01000, format="%.5f")
        fee = (trade_amount * price) * user.get_fee_rate() if trade_amount > 0 else 0.0
        est_total = (trade_amount * price) + fee if trade_amount > 0 else 0.0
        st.caption(f"Estimated Total (incl. fee): **${est_total:.5f}**")

    buy_col, sell_col = st.columns(2)
    with buy_col:
        if st.button("🛒 Buy Coin", use_container_width=True):
            try:
                clean_trade = validate_amount(trade_amount, field_name="Buy amount", min_value=0.00001)
                msg = exchange.buy_coin(user, coin, clean_trade)
                st.success(msg)
                metric_placeholder.metric(
                    label="Available Cash (USD)",
                    value=f"${user.balance:.5f}",
                    delta=f"Fee Rate: {user.get_fee_rate() * 100:.1f}%",
                )
            except ValueError as error:
                st.error(str(error))

    with sell_col:
        if st.button("💰 Sell Coin", use_container_width=True):
            try:
                clean_trade = validate_amount(trade_amount, field_name="Sell amount", min_value=0.00001)
                msg = exchange.sell_coin(user, coin, clean_trade)
                st.success(msg)
                metric_placeholder.metric(
                    label="Available Cash (USD)",
                    value=f"${user.balance:.5f}",
                    delta=f"Fee Rate: {user.get_fee_rate() * 100:.1f}%",
                )
            except ValueError as error:
                st.error(str(error))

    st.divider()

    # ----------------- PORTFOLIO DISPLAY -----------------
    st.subheader("📊 Your Portfolio")
    st.text(user.display_portfolio(exchange))
