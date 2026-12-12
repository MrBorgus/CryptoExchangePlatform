import mysql.connector
import streamlit as st

import db
from project import CryptoExchange
from validation import (
    validate_amount,
    validate_connection,
    validate_email,
    validate_full_name,
    validate_password,
    validate_username,
)

LOGO_URLS = {
    "BTC": "https://assets.coingecko.com/coins/images/1/large/bitcoin.png",
    "ETH": "https://assets.coingecko.com/coins/images/279/large/ethereum.png",
    "SOL": "https://assets.coingecko.com/coins/images/4128/large/solana.png",
}


def render_auth_page():
    auth_col = st.columns([1, 1.4, 1])[1]
    with auth_col, st.container(border=True):
        st.subheader("Welcome to CryptoX")
        st.caption("Log in or create an account to access your portfolio.")
        login_tab, register_tab = st.tabs(["Log in", "Create account"])

        with login_tab:
            login_username = st.text_input("Username", key="login_username")
            login_pwd = st.text_input("Password", type="password", key="login_pwd")

            if st.button(
                "Log In", key="auth_login", type="primary", use_container_width=True
            ):
                try:
                    clean_username = validate_username(login_username)
                    clean_pwd = validate_password(login_pwd)
                    user_row = db.authenticate_user(clean_username, clean_pwd)
                    if user_row:
                        st.session_state.user_id = user_row["UserID"]
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")
                except (ValueError, mysql.connector.Error) as error:
                    st.error(str(error))

        with register_tab:
            reg_username = st.text_input("Username", key="reg_username")
            reg_email = st.text_input("Email (optional)", key="reg_email")
            reg_pwd = st.text_input("Password", type="password", key="reg_pwd")
            reg_type = st.radio(
                "Account Type",
                ["Standard (0.2% fee)", "VIP (0.1% fee)"],
                horizontal=True,
            )
            reg_initial = st.number_input(
                "Initial Deposit ($)", min_value=1.0, value=1000.0, step=100.0
            )

            if st.button(
                "Create account",
                key="auth_register",
                type="primary",
                use_container_width=True,
            ):
                try:
                    clean_username = validate_username(reg_username)
                    clean_email = (
                        validate_email(reg_email) if reg_email.strip() else None
                    )
                    clean_password = validate_password(reg_pwd)
                    clean_balance = validate_amount(
                        reg_initial, field_name="Initial Deposit", min_value=1.0
                    )
                    user_type = "VIP" if "VIP" in reg_type else "Standard"

                    user_id = db.register_user(
                        clean_username,
                        clean_password,
                        email=clean_email,
                        user_type=user_type,
                        initial_balance=clean_balance,
                    )
                    st.session_state.user_id = user_id
                    st.rerun()
                except (ValueError, mysql.connector.Error) as error:
                    st.error(str(error))


def render_trade_panel(exchange, user, asset):
    symbol = asset["symbol"]
    owned = user.holdings.get(symbol, 0.0)

    with st.container(border=True):
        st.markdown(f"#### Trade {asset['name']} ({symbol})")
        st.caption(
            f"Wallet balance: ${user.balance:,.2f}  |  You own: {owned:.5f} {symbol}"
        )

        trade_amount = st.number_input(
            f"Amount ({symbol})",
            min_value=0.0,
            value=0.0,
            step=0.01,
            format="%.5f",
            key=f"trade_amount_{symbol}",
        )

        # Show separate previews because buying adds the fee while selling deducts it
        buy_est_col, sell_est_col = st.columns(2)
        if trade_amount > 0:
            _, _, buy_total = exchange.quote_trade(user, symbol, "BUY", trade_amount)
            _, _, sell_total = exchange.quote_trade(user, symbol, "SELL", trade_amount)
        else:
            buy_total, sell_total = 0.0, 0.0

        with buy_est_col:
            st.metric("Buy cost (incl. fee)", f"${buy_total:,.2f}")
        with sell_est_col:
            st.metric("Sell return (after fee)", f"${sell_total:,.2f}")

        buy_col, sell_col = st.columns(2)
        with buy_col:
            if st.button(
                "Buy", key=f"buy_{symbol}", type="primary", use_container_width=True
            ):
                try:
                    clean_trade = validate_amount(
                        trade_amount,
                        field_name=f"{symbol} buy amount",
                        min_value=0.00001,
                    )
                    st.session_state.trade_message = db.execute_trade(
                        exchange, user, symbol, "BUY", clean_trade
                    )
                    st.rerun()
                except (ValueError, mysql.connector.Error) as error:
                    st.error(str(error))

        with sell_col:
            if st.button(
                "Sell", key=f"sell_{symbol}", type="primary", use_container_width=True
            ):
                try:
                    clean_trade = validate_amount(
                        trade_amount,
                        field_name=f"{symbol} sell amount",
                        min_value=0.00001,
                    )
                    st.session_state.trade_message = db.execute_trade(
                        exchange, user, symbol, "SELL", clean_trade
                    )
                    st.rerun()
                except (ValueError, mysql.connector.Error) as error:
                    st.error(str(error))


# Same layout is reused for both Markets and Wishlist views via wishlist_only flag
def render_markets_page(exchange, user, assets, watchlist, wishlist_only=False):
    st.title("Wishlist" if wishlist_only else "Crypto markets")
    st.caption(
        "Your saved assets."
        if wishlist_only
        else "Explore available assets and open Details to trade."
    )

    if trade_msg := st.session_state.pop("trade_message", None):
        st.success(trade_msg)

    visible_assets = (
        [asset for asset in assets if asset["symbol"] in watchlist]
        if wishlist_only
        else assets
    )
    if not visible_assets:
        st.info(
            "Your wishlist is empty." if wishlist_only else "No market assets available."
        )
        return

    for asset in visible_assets:
        symbol = asset["symbol"]
        details_open = st.session_state.get("expanded_coin") == symbol
        owned = user.holdings.get(symbol, 0.0)

        with st.container(border=True):
            logo_col, name_col, owned_col, price_col, star_col, details_col = st.columns(
                [0.6, 2.2, 1.5, 1.5, 0.6, 1.0]
            )
            with logo_col:
                if symbol in LOGO_URLS:
                    st.image(LOGO_URLS[symbol], width=34)
                else:
                    st.markdown(f"**{symbol[:3]}**")
            with name_col:
                st.markdown(f"**{asset['name']}**")
                st.caption(symbol)
            with owned_col:
                st.markdown(f"**{owned:.5f} {symbol}**")
                st.caption("Owned")
            with price_col:
                st.markdown(f"**${asset['price']:,.2f}**")
                st.caption("Current price")
            with star_col:
                is_watchlisted = symbol in watchlist
                if st.button(
                    ":yellow[★]" if is_watchlisted else "☆",
                    key=f"watchlist_{symbol}",
                    help="Remove from wishlist" if is_watchlisted else "Add to wishlist",
                ):
                    try:
                        db.set_watchlisted(user.user_id, symbol, not is_watchlisted)
                        st.rerun()
                    except (ValueError, mysql.connector.Error) as error:
                        st.error(f"Could not update wishlist: {error}")
            with details_col:
                if st.button(
                    "Hide" if details_open else "Details",
                    key=f"details_{symbol}",
                    type="primary",
                    use_container_width=True,
                ):
                    # Store currently opened coin in session_state so only one trade box opens at a time
                    st.session_state.expanded_coin = None if details_open else symbol
                    st.rerun()

        if details_open:
            render_trade_panel(exchange, user, asset)


def render_profile_page(exchange, user, assets):
    profile = db.load_profile(user.user_id)
    display_name = profile["full_name"] or user.username

    st.title("Profile")
    # Uses polymorphism: calls get_account_info() on StandardUser or VipUser
    st.caption(user.get_account_info())

    if st.session_state.pop("profile_save_success", False):
        st.success("Profile updated.")

    with st.container(border=True):
        st.markdown(f"### {display_name}")
        st.write(f"**Username:** {user.username}")
        st.write(f"**Email:** {profile['email']}")
        st.write(f"**Tier:** {user.get_account_info()}")

        with st.expander("Edit profile"), st.form("profile_edit_form"):
            full_name = st.text_input("Full name", value=profile["full_name"])
            email = st.text_input("Email", value=profile["email"])
            if st.form_submit_button("Save profile", type="primary"):
                try:
                    clean_name = validate_full_name(full_name)
                    clean_email = validate_email(email)
                    db.update_profile(user.user_id, clean_name, clean_email)
                    st.session_state.profile_save_success = True
                    st.rerun()
                except (ValueError, mysql.connector.Error) as error:
                    st.error(str(error))

    with st.container(border=True):
        st.markdown("### Wallet")
        st.metric("USD balance", f"${user.balance:,.2f}")
        if wallet_msg := st.session_state.pop("wallet_cash_message", None):
            st.success(wallet_msg)

        cash_col, dep_col, wit_col = st.columns([2, 1, 1], vertical_alignment="bottom")
        with cash_col:
            cash_amount = st.number_input(
                "Cash amount ($)",
                min_value=0.0,
                value=0.0,
                step=10.0,
                format="%.2f",
                key="wallet_cash_amount",
            )
        with dep_col:
            deposit_clicked = st.button(
                "Deposit", key="wallet_deposit", type="primary", use_container_width=True
            )
        with wit_col:
            withdraw_clicked = st.button(
                "Withdraw",
                key="wallet_withdraw",
                type="primary",
                use_container_width=True,
            )

        if deposit_clicked or withdraw_clicked:
            try:
                clean_cash = validate_amount(
                    cash_amount, field_name="Cash amount", min_value=0.01
                )
                st.session_state.wallet_cash_message = db.change_cash_balance(
                    user, clean_cash, is_deposit=deposit_clicked
                )
                st.rerun()
            except (ValueError, mysql.connector.Error) as error:
                st.error(str(error))

        st.markdown("#### Crypto holdings")
        if user.holdings:
            asset_names = {asset["symbol"]: asset["name"] for asset in assets}
            for symbol, amount in sorted(user.holdings.items()):
                price = exchange.get_market_price(symbol)
                name_col, amount_col, value_col = st.columns([2, 1.5, 1.5])
                with name_col:
                    st.write(f"**{asset_names.get(symbol, symbol)}** ({symbol})")
                with amount_col:
                    st.write(f"{amount:.5f} {symbol}")
                with value_col:
                    st.write(f"${amount * price:,.2f}")
        else:
            st.caption("No crypto holdings yet.")

    trades = db.load_trades(user.user_id, limit=10)
    with st.container(border=True):
        st.markdown("### Recent trades")
        if trades:
            st.dataframe(trades, use_container_width=True, hide_index=True)
        else:
            st.caption("No completed trades yet.")


def main():
    st.set_page_config(page_title="CryptoX Exchange", page_icon="🪙", layout="wide")

    # Test database connection once per browser session
    if "db_checked" not in st.session_state:
        try:
            connection = validate_connection(db.get_connection())
            connection.close()
            st.session_state.db_checked = True
        except (ValueError, mysql.connector.Error) as error:
            st.error(str(error))
            st.stop()

    if "user_id" not in st.session_state:
        st.session_state.user_id = None

    if st.session_state.user_id is None:
        render_auth_page()
        return

    # Reload user and market data from MySQL on each rerun so balances stay in sync
    try:
        user = db.load_user(st.session_state.user_id)
        if user is None:
            st.session_state.user_id = None
            st.rerun()
        assets = db.load_market_assets()
        watchlist = db.load_watchlist(user.user_id)
    except mysql.connector.Error as error:
        st.error(f"Database error: {error}")
        st.stop()

    exchange = CryptoExchange({asset["symbol"]: asset["price"] for asset in assets})

    with st.sidebar:
        st.subheader("🪙 CryptoX")
        st.caption(f"Signed in as **{user.username}**")
        active_view = st.radio(
            "Navigation",
            ["Markets", "Wishlist", "Profile"],
            key="active_view",
        )
        st.divider()
        if st.button("Log out", type="primary", use_container_width=True):
            st.session_state.user_id = None
            st.session_state.pop("expanded_coin", None)
            st.rerun()

    if active_view == "Profile":
        render_profile_page(exchange, user, assets)
    elif active_view == "Wishlist":
        render_markets_page(exchange, user, assets, watchlist, wishlist_only=True)
    else:
        render_markets_page(exchange, user, assets, watchlist, wishlist_only=False)


if __name__ == "__main__":
    main()
