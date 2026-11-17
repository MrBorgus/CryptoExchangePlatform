import mysql.connector
from getpass import getpass
import db
# Crypto exchange platform
'''
Idea of this project is to create a crypto exchange platform where users can register,
buy and sell crypto and manage their portfolios. The project demonstrates the use of OOP
concepts such as classes, inheritance, polymorphism, abstraction, and encapsulation. It also 
includes error handling for various scenarios like insufficient funds or invalid transactions.
'''
from abc import ABC, abstractmethod

#Creating a class for the crypto exchange platform
class CryptoExchange:
    platform_name = "CryptoX"
    member_count = 0

    #Initializing the class with a list of users and crypto market prices
    def __init__(self):
        self.users = []
        try:
            self.market = db.load_market()
        except Exception:
            self.market = {
                "BTC": 90000.0,
                "ETH": 3200.0,
                "SOL": 210.0,
            }
    #Method to display the exchange information
    def display_info(self):
        return f"Platform: {self.platform_name}, Members: {CryptoExchange.member_count}"
    
    #Method to register a new user to the exchange
    #Implementer aggregation relationship between CryptoExchange and User classes
    def register_user(self, user):
        if user not in self.users:
            self.users.append(user)
            CryptoExchange.member_count += 1
        return f"User {user.username} registered successfully."

    #Method to get the current market price of a specific cryptocurrency
    def get_market_price(self, coin):
        if coin not in self.market:
            raise ValueError(f"{coin} is not available in the market.")
        return self.market[coin]

    #Method to buy a specific cryptocurrency
    def buy_coin(self, user, coin, amount):
        if amount <= 0:
            raise ValueError("Amount must be greater than zero. Negative numbers and zero are not allowed.")

        #Calculating the total cost including the transaction fee
        price = self.get_market_price(coin)
        fee = (amount * price) * user.get_fee_rate()
        total = (amount * price) + fee

        #Checking if the user has sufficient funds to complete the purchase
        if user.balance < total:
            raise ValueError("Insufficient funds to complete the purchase.")

        #Persisting transaction if connected to database
        if getattr(user, "user_id", None) and getattr(user, "wallet_id", None):
            db.record_trade(user.user_id, user.wallet_id, coin, "BUY", amount, price, total)

        #Updating the user's balance and holdings after purchase
        user.balance -= total
        user.holdings[coin] = user.holdings.get(coin, 0) + amount
        return f"{user.username} bought {amount} {coin} at ${price:.2f} each. Total cost: ${total:.2f} | Fee: ${fee:.2f}"

    #Method to sell a specific cryptocurrency
    def sell_coin(self, user, coin, amount):
        if amount <= 0:
            raise ValueError("Amount must be greater than zero. Negative numbers and zero are not allowed.")
        if user.holdings.get(coin, 0) < amount:
            raise ValueError(f"You do not own enough {coin} to sell.")

        #Calculating the total revenue from the sale after deducting the transaction fee
        price = self.get_market_price(coin)
        fee = (amount * price) * user.get_fee_rate()
        total = (amount * price) - fee

        #Persisting transaction if connected to database
        if getattr(user, "user_id", None) and getattr(user, "wallet_id", None):
            db.record_trade(user.user_id, user.wallet_id, coin, "SELL", amount, price, total)

        #Updating the user's balance and holdings after sale
        user.holdings[coin] -= amount
        #If user holds 0 of a coin, remove it from holdings
        if user.holdings[coin] == 0:
            del user.holdings[coin]

        #Updating the user's balance after the sale
        user.balance += total
        return f"{user.username} sold {amount} {coin} at ${price:.2f} each. Amount received: ${total:.2f} | Fee: ${fee:.2f}"

#Creating an abstract base class for users of the crypto exchange
class User(ABC):
    fee_rate = 0.002

    def __init__(self, username, balance=1000.0, user_id=None, wallet_id=None):
        self.username = username
        self._balance = balance
        self.holdings = {}
        self.user_id = user_id
        self.wallet_id = wallet_id

    #Property and setter for the user's balance with validation
    @property
    def balance(self):
        return self._balance

    @balance.setter
    def balance(self, value):
        if value < 0:
            raise ValueError("Balance cannot be negative.")
        self._balance = value

    #Abstract method to get account information
    @abstractmethod
    def get_account_info(self):
        pass

    #Method to deposit money
    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Deposit amount must be greater than zero. Negative numbers and zero are not allowed.")
        if getattr(self, "wallet_id", None):
            db.update_cash_balance(self.wallet_id, amount, is_deposit=True)
        self.balance += amount
        return f"{self.username} deposited ${amount:.5f}. New balance: ${self.balance:.5f}"

    #Method to withdraw money
    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Withdrawal amount must be greater than zero. Negative numbers and zero are not allowed.")
        if self.balance < amount:
            raise ValueError("Insufficient balance for withdrawal.")
        if getattr(self, "wallet_id", None):
            db.update_cash_balance(self.wallet_id, amount, is_deposit=False)
        self.balance -= amount
        return f"{self.username} withdrew ${amount:.5f}. New balance: ${self.balance:.5f}"
    #Method to get the fee rate for transactions
    def get_fee_rate(self):
        return self.fee_rate

    #Method to display the user's portfolio
    def display_portfolio(self, member):
        if not self.holdings:
            return f"Portfolio for {self.username}\nAvailable Funds: ${self.balance:.5f}\nNo crypto holdings yet."
        
        #Calculating the total value of the user's portfolio (funds + crypto)
        result = f"Portfolio for {self.username}\n"
        result += f"Available Funds: ${self.balance:.5f}\n"
        result += "Holdings:\n"

        total_value = self.balance

        #Calculating the value of each cryptocurrency
        #Using aggregation relationship to get market prices
        #Using items() to iterate through the holdings
        for coin, amount in self.holdings.items():
            price = member.get_market_price(coin)
            value = amount * price
            total_value += value
            result += f"{coin}: {amount:.5f} coins | price: ${price:.2f} | value: ${value:.2f}\n"

        result += f"Total Portfolio Value: ${total_value:.5f}"
        return result
    

#Creating a class for VIP users (Inheritance and polymorphism)
class VipUser(User):
    fee_rate = 0.001

    #Example of polymorphism: overriding the get_account_info method to provide specific info
    def get_account_info(self):
        return f"Name: {self.username}, Available Funds: ${self.balance:.5f}, Type: VIP, Fee Rate: {self.fee_rate * 100:.1f}%"

#Creating a class for Standard users (Inheritance and polymorphism)
class StandardUser(User):
    fee_rate = 0.002

    def get_account_info(self):
        return f"Name: {self.username}, Available Funds: ${self.balance:.5f}, Type: Standard, Fee Rate: {self.fee_rate * 100:.1f}%"