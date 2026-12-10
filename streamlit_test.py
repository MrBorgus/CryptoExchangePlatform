from html import escape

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
    validate_profile_image,
    validate_username,
)

st.set_page_config(page_title="CryptoX Exchange", page_icon="🪙", layout="wide")
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] { background: #0c0e12; }
    [data-testid="stHeader"] { background: transparent; }
    .block-container { max-width: 1440px; padding: 2rem 3rem; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #14171d;
        border: 1px solid #252a33;
        border-radius: 12px;
    }
    .profile-avatar {
        display: grid;
        place-items: center;
        border-radius: 50%;
        background: #f5a34b;
        color: #17120d;
        font-weight: 700;
    }
    [data-testid="stImage"] img { border-radius: 50%; }
    .st-key-open_profile button {
        min-height: 2rem;
        padding: 0.25rem 0.5rem;
        border: 0;
        background: transparent;
        color: #d7d9de;
    }
    .st-key-open_profile button:hover {
        border: 0;
        background: #191c22;
        color: #ffffff;
    }
    .st-key-toggle_profile_edit button {
        min-height: 1.75rem;
        padding: 0.1rem 0.25rem;
        border: 0;
        background: transparent;
        color: #f5a34b;
    }
    .st-key-auth_panel {
        margin-top: 5vh;
    }
    .st-key-auth_panel [data-testid="stVerticalBlockBorderWrapper"] {
        padding: 1.5rem;
    }
    .st-key-auth_panel div.stButton > button {
        min-height: 2.75rem;
        border: 0;
        background: #f5a34b;
        color: #17120d;
        font-weight: 600;
    }
    .st-key-auth_panel div.stButton > button:hover {
        border: 0;
        background: #ffb766;
        color: #17120d;
    }
    .st-key-auth_panel [role="tab"][aria-selected="true"] {
        color: #f5a34b !important;
    }
    .st-key-auth_panel .react-aria-SelectionIndicator {
        background: #f5a34b !important;
    }
    [data-testid="stSidebar"] {
        width: 76px !important;
        min-width: 76px !important;
        max-width: 76px !important;
        background: #14161c;
    }
    [data-testid="stSidebar"] > div:first-child { width: 76px; }
    [data-testid="stSidebar"] .block-container { padding: 0.75rem 0.4rem; }
    [data-testid="stSidebar"] .stButton > button {
        width: 44px;
        height: 44px;
        padding: 0;
        border: 0;
        border-radius: 10px;
        background: transparent;
        color: #858b96;
        justify-content: center;
    }
    [data-testid="stSidebar"] .stButton > button p { display: none; }
    [data-testid="stSidebar"] .stButton > button:hover {
        border: 0;
        background: #242730;
        color: #f5a34b;
    }
    .sidebar-logo {
        display: grid;
        width: 2.5rem;
        height: 2.5rem;
        margin: 0 auto 1.25rem;
        place-items: center;
        border-radius: 50%;
        background: #f5a34b;
        color: #17120d;
        font-weight: 800;
    }
    div.stButton > button {
        border-color: #f5a34b;
        color: #f5a34b;
        border-radius: 8px;
    }
    div.stButton > button:hover {
        border-color: #f5a34b;
        background: #f5a34b;
        color: #17120d;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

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

if "active_view" not in st.session_state:
    st.session_state.active_view = "market"

if "edit_profile_open" not in st.session_state:
    st.session_state.edit_profile_open = False

exchange = st.session_state.exchange

def render_avatar(image_data, display_name, size):
    if image_data:
        st.image(image_data, width=size)
        return

    initials = "".join(part[0] for part in display_name.split()[:2]).upper()
    initials = initials or display_name[:2].upper() or "?"
    st.markdown(
        f'<div class="profile-avatar" style="width:{size}px;height:{size}px">'
        f"{escape(initials)}</div>",
        unsafe_allow_html=True,
    )

# ----------------- AUTHENTICATION (LOGIN / REGISTER) -----------------
if not st.session_state.logged_in_user:
    auth_col = st.columns([1, 1.5, 1])[1]
    with auth_col:
        with st.container(key="auth_panel", border=True):
            st.subheader("Welcome")
            st.caption("Log in or create an account to access your portfolio.")
            auth_tab1, auth_tab2 = st.tabs(["Log in", "Create account"])

            with auth_tab1:
                st.markdown("##### Log in to your account")
                login_id = st.text_input("Username", key="login_id")
                login_pwd = st.text_input("Password", type="password", key="login_pwd")

                if st.button("Log In", key="auth_login", use_container_width=True):
                    try:
                        clean_id = validate_username(login_id)
                        clean_pwd = validate_password(login_pwd)
                        user_row = db.authenticate_user(clean_id, clean_pwd)
                        if user_row:
                            st.session_state.logged_in_user = user_row["Username"]
                            st.session_state.users = db.load_users()
                            st.session_state.active_view = "market"
                            st.success(f"Welcome back, {user_row['Username']}!")
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")
                    except ValueError as error:
                        st.error(str(error))

            with auth_tab2:
                st.markdown("##### Create your account")
                reg_username = st.text_input("Username", key="reg_username")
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
                    "Create account", key="auth_register", use_container_width=True
                ):
                    try:
                        clean_username = validate_username(reg_username)
                        clean_password = validate_password(reg_pwd)
                        clean_balance = validate_amount(
                            reg_initial, field_name="Initial Deposit", min_value=1.0
                        )
                        u_type = "VIP" if "VIP" in reg_type else "Standard"

                        db.register_user(
                            clean_username,
                            clean_password,
                            user_type=u_type,
                            initial_balance=clean_balance,
                        )
                        st.session_state.users = db.load_users()
                        st.session_state.logged_in_user = clean_username
                        st.session_state.active_view = "market"
                        st.success("Account registered successfully! Logging you in...")
                        st.rerun()
                    except ValueError as error:
                        st.error(str(error))
                    except Exception as e:
                        st.error(str(e))

else:
    current_username = st.session_state.logged_in_user

    # Keep session user synced with database
    if current_username not in st.session_state.users:
        st.session_state.users = db.load_users()

    user = st.session_state.users[current_username]

    try:
        profile = db.load_profile(user.user_id)
        assets = db.load_market_assets()
        watchlist = db.load_watchlist(user.user_id)
    except mysql.connector.Error as error:
        st.error(f"Could not load profile and market data: {error}")
        st.stop()

    profile_name = profile["full_name"] or user.username
    active_view = st.session_state.active_view
    visible_assets = (
        [asset for asset in assets if asset["symbol"] in watchlist]
        if active_view == "wishlist"
        else assets
    )
    active_nav = f".st-key-nav_{active_view}"
    st.markdown(
        f"""
        <style>
        {active_nav} button {{
            position: relative;
            background: #242730 !important;
            color: #f5a34b !important;
        }}
        {active_nav} button::before {{
            position: absolute;
            top: 50%;
            left: -0.4rem;
            width: 3px;
            height: 18px;
            border-radius: 2px;
            background: #f5a34b;
            content: "";
            transform: translateY(-50%);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown('<div class="sidebar-logo">C</div>', unsafe_allow_html=True)
        for view, label, icon, help_text in (
            ("market", "Markets", ":material/home:", "Main page"),
            ("wishlist", "Wishlist", ":material/star:", "Your wishlist"),
            ("profile", "Profile", ":material/account_circle:", "Personal information"),
        ):
            if st.button(
                "",
                key=f"nav_{view}",
                icon=icon,
                help=f"{label}: {help_text}",
                type="tertiary",
            ):
                st.session_state.active_view = view
                st.rerun()

    top_col, profile_col = st.columns([6, 2])
    with top_col:
        if active_view == "profile":
            st.title("Profile")
            st.caption("Your account information and wallet.")
        elif active_view == "wishlist":
            st.title("Wishlist")
            if visible_assets:
                st.caption("Your saved assets.")
        else:
            st.title("Crypto markets")
            st.caption("Explore available assets. Open Details to trade.")
    with profile_col:
        st.write("")
        st.write("")
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(
                f"{profile_name}  ▾",
                key="open_profile",
                icon=":material/account_circle:",
                type="tertiary",
            ):
                st.session_state.active_view = "profile"
                st.rerun()

    if st.session_state.active_view == "profile":
        if st.button("← Back to markets", key="back_to_markets"):
            st.session_state.active_view = "market"
            st.rerun()

        with st.container(border=True):
            avatar_col, details_col = st.columns([1, 4])
            with avatar_col:
                render_avatar(profile["avatar"], profile_name, 96)
            with details_col:
                st.markdown(f"### {profile_name}")
                st.write(f"**Username:** {user.username}")
                st.write(f"**Email:** {profile['email']}")
                if st.button(
                    "Edit" if not st.session_state.edit_profile_open else "Close edit",
                    key="toggle_profile_edit",
                    type="tertiary",
                ):
                    st.session_state.edit_profile_open = not st.session_state.edit_profile_open
                    st.rerun()

            if st.session_state.edit_profile_open:
                st.caption("Your username cannot be changed.")
                with st.form("profile_edit_form"):
                    full_name = st.text_input(
                        "Full name",
                        value=profile["full_name"],
                        key=f"profile_full_name_{user.user_id}",
                    )
                    email = st.text_input(
                        "Email",
                        value=profile["email"],
                        key=f"profile_email_{user.user_id}",
                    )
                    avatar_upload = st.file_uploader(
                        "Profile photo",
                        type=["png", "jpg", "jpeg"],
                        help="PNG or JPEG, up to 2 MB. It will be cropped to a square avatar.",
                        key=f"profile_avatar_{user.user_id}",
                        max_upload_size=2,
                    )
                    save_profile = st.form_submit_button("Save profile")

                if save_profile:
                    try:
                        clean_full_name = validate_full_name(full_name)
                        clean_email = validate_email(email)
                        avatar = (
                            validate_profile_image(avatar_upload.getvalue())
                            if avatar_upload is not None
                            else None
                        )
                        db.update_profile(
                            user.user_id,
                            clean_full_name,
                            clean_email,
                            avatar,
                        )
                        st.session_state.edit_profile_open = False
                        st.session_state.profile_save_success = True
                        st.rerun()
                    except (ValueError, mysql.connector.Error) as error:
                        st.error(str(error))

        if st.session_state.pop("profile_save_success", False):
            st.success("Profile updated.")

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
                deposit_clicked = st.button("Deposit", key="wallet_deposit", use_container_width=True)
            with wit_col:
                withdraw_clicked = st.button("Withdraw", key="wallet_withdraw", use_container_width=True)
            if deposit_clicked or withdraw_clicked:
                try:
                    clean_cash = validate_amount(cash_amount, field_name="Cash amount", min_value=0.01)
                    st.session_state.wallet_cash_message = (
                        user.deposit(clean_cash) if deposit_clicked else user.withdraw(clean_cash)
                    )
                    st.rerun()
                except (ValueError, mysql.connector.Error) as error:
                    st.error(str(error))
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

        if st.button("Log out", key="profile_logout"):
            st.session_state.logged_in_user = None
            st.session_state.active_view = "market"
            st.session_state.edit_profile_open = False
            st.rerun()
        st.stop()

    if active_view == "wishlist" and not visible_assets:
        st.caption("Your wishlist is empty.")
    else:
        st.markdown("### Wishlist" if active_view == "wishlist" else "### Available assets")

    # These are fixed display values, not calculated from price history.
    interest_rates = {"BTC": 0.4, "ETH": 0.7, "SOL": 1.1}
    logo_urls = {
        "BTC": "https://assets.coingecko.com/coins/images/1/large/bitcoin.png",
        "ETH": "https://assets.coingecko.com/coins/images/279/large/ethereum.png",
        "SOL": "https://assets.coingecko.com/coins/images/4128/large/solana.png",
    }

    for asset in visible_assets:
        symbol = asset["symbol"]
        details_open = st.session_state.get("expanded_coin") == symbol

        with st.container(border=True):
            logo_col, name_col, interest_col, price_col, star_col, details_col = st.columns(
                [0.55, 2.2, 1.3, 1.5, 0.55, 1]
            )

            with logo_col:
                if symbol in logo_urls:
                    st.image(logo_urls[symbol], width=34)
                else:
                    st.markdown(f"**{symbol[:3]}**")

            with name_col:
                st.markdown(f"**{asset['name']}**")
                st.caption(symbol)

            with interest_col:
                interest = interest_rates.get(symbol)
                st.markdown(f"**+{interest:.1f}%**" if interest is not None else "—")
                st.caption("Interest")

            with price_col:
                price = exchange.get_market_price(symbol)
                st.markdown(f"**${price:,.2f}**")
                st.caption("Current price")

            with star_col:
                is_watchlisted = symbol in watchlist
                if st.button(
                    "★" if is_watchlisted else "☆",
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
                    use_container_width=True,
                ):
                    st.session_state.expanded_coin = None if details_open else symbol
                    st.rerun()

        if details_open:
            with st.container(border=True):
                st.markdown(f"### Trade {asset['name']}")
                wallet_balance = st.empty()
                wallet_balance.caption(f"Wallet balance: ${user.balance:,.2f}")
                owned_balance = st.empty()
                owned_balance.caption(
                    f"You own: {user.holdings.get(symbol, 0):.5f} {symbol}"
                )
                amount_col, estimate_col = st.columns(2)

                with amount_col:
                    trade_amount = st.number_input(
                        f"Amount ({symbol})",
                        min_value=0.0,
                        value=0.0,
                        step=0.01,
                        format="%.5f",
                        key=f"trade_amount_{symbol}",
                    )

                with estimate_col:
                    trade_total = trade_amount * price
                    trade_fee = trade_total * user.get_fee_rate()
                    estimated_total = (
                        trade_total + trade_fee if trade_amount > 0 else 0.0
                    )
                    st.metric("Estimated total (including fee)", f"${estimated_total:,.2f}")

                buy_col, sell_col = st.columns(2)
                with buy_col:
                    if st.button("Buy", key=f"buy_{symbol}", use_container_width=True):
                        try:
                            clean_trade = validate_amount(
                                trade_amount,
                                field_name=f"{symbol} buy amount",
                                min_value=0.00001,
                            )
                            message = exchange.buy_coin(user, symbol, clean_trade)
                            st.success(message)
                            wallet_balance.caption(f"Wallet balance: ${user.balance:,.2f}")
                            owned_balance.caption(
                                f"You own: {user.holdings.get(symbol, 0):.5f} {symbol}"
                            )
                        except ValueError as error:
                            st.error(str(error))

                with sell_col:
                    if st.button("Sell", key=f"sell_{symbol}", use_container_width=True):
                        try:
                            clean_trade = validate_amount(
                                trade_amount,
                                field_name=f"{symbol} sell amount",
                                min_value=0.00001,
                            )
                            message = exchange.sell_coin(user, symbol, clean_trade)
                            st.success(message)
                            wallet_balance.caption(f"Wallet balance: ${user.balance:,.2f}")
                            owned_balance.caption(
                                f"You own: {user.holdings.get(symbol, 0):.5f} {symbol}"
                            )
                        except ValueError as error:
                            st.error(str(error))
