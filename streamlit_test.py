'''sql used for this + assigment:

CREATE DATABASE CryptoExchange;
USE CryptoExchange;

CREATE TABLE Users (
    Username VARCHAR(50) PRIMARY KEY,
    UserType VARCHAR(20) NOT NULL,
    Balance DECIMAL(18, 2) DEFAULT 1000.00,
    FeeRate DECIMAL(5, 4) NOT NULL
);
INSERT INTO Users (Username, UserType, Balance, FeeRate) VALUES 
('Alice', 'Standard', 5000.00, 0.0020),
('Bob', 'VIP', 8000.00, 0.0010),
('Charlie', 'Standard', 1500.50, 0.0020);
'''
import streamlit as st
import mysql.connector

import db
from project import CryptoExchange, StandardUser, VipUser
from validation import validate_connection, validate_user

st.title("CryptoX")

if "users" not in st.session_state:
    try:
        connection = validate_connection(db.get_connection())
    except (ValueError, mysql.connector.Error) as error:
        st.error(str(error))
        st.stop()

    cursor = connection.cursor()
    cursor.execute("SELECT Username, UserType, Balance, FeeRate FROM Users")
    rows = cursor.fetchall()
    cursor.close()
    connection.close()

    users = {}
    for username, user_type, balance, fee_rate in rows:
        if user_type == "VIP":
            user = VipUser(username, float(balance))
        else:
            user = StandardUser(username, float(balance))
        user.fee_rate = float(fee_rate)
        users[username] = user

    st.session_state.users = users
    st.session_state.exchange = CryptoExchange()

exchange = st.session_state.exchange
username = st.selectbox("Choose a user", list(st.session_state.users))
user = st.session_state.users[username]
st.write("Balance:", f"${user.balance:.2f}")

coin = st.selectbox("Choose a cryptocurrency", list(exchange.market))
amount = st.number_input("Amount", min_value=0.01, step=0.01)

if st.button("Buy"):
    try:
        st.success(exchange.buy_coin(user, coin, amount))
    except ValueError as error:
        st.error(str(error))

st.text(user.display_portfolio(exchange))
