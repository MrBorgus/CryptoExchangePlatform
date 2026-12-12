from abc import ABC, abstractmethod

DEFAULT_MARKET = {
    "BTC": 90000.0,
    "ETH": 3200.0,
    "SOL": 210.0,
}


class CryptoExchange:
    platform_name = "CryptoX"

    def __init__(self, market=None):
        self.market = dict(DEFAULT_MARKET) if market is None else dict(market)

    def get_market_price(self, coin):
        if coin not in self.market:
            raise ValueError(f"{coin} is not available in the market.")
        return float(self.market[coin])

    def quote_trade(self, user, coin, side, amount):
        if amount <= 0:
            raise ValueError(
                "Amount must be greater than zero. Negative numbers and zero are not allowed."
            )
        price = self.get_market_price(coin)
        subtotal = amount * price
        fee = round(subtotal * user.get_fee_rate(), 8)

        # Add fee when buying, subtract fee when selling
        if side == "BUY":
            total = round(subtotal + fee, 8)
        elif side == "SELL":
            total = round(subtotal - fee, 8)
        else:
            raise ValueError("Trade side must be 'BUY' or 'SELL'.")
        return price, fee, total

    def buy_coin(self, user, coin, amount):
        amount = round(float(amount), 8)
        price, fee, total = self.quote_trade(user, coin, "BUY", amount)
        if user.balance < total:
            raise ValueError("Insufficient funds to complete the purchase.")

        user.balance = round(user.balance - total, 8)
        user.holdings[coin] = round(user.holdings.get(coin, 0.0) + amount, 8)
        return (
            f"{user.username} bought {amount:.5f} {coin} at ${price:,.2f} each. "
            f"Total cost: ${total:,.2f} | Fee: ${fee:,.2f}"
        )

    def sell_coin(self, user, coin, amount):
        amount = round(float(amount), 8)
        price, fee, total = self.quote_trade(user, coin, "SELL", amount)
        owned = round(user.holdings.get(coin, 0.0), 8)
        if owned < amount:
            raise ValueError(f"You do not own enough {coin} to sell.")

        # Round to 8 decimals and delete zero balances so float rounding leftovers don't stay
        remaining = round(owned - amount, 8)
        if remaining <= 0:
            user.holdings.pop(coin, None)
        else:
            user.holdings[coin] = remaining

        user.balance = round(user.balance + total, 8)
        return (
            f"{user.username} sold {amount:.5f} {coin} at ${price:,.2f} each. "
            f"Amount received: ${total:,.2f} | Fee: ${fee:,.2f}"
        )


# Abstract base user class for shared wallet logic
class User(ABC):
    fee_rate = 0.002

    def __init__(self, username, balance=0.0, user_id=None):
        self.username = username
        # Assign through @balance.setter so negative starting balance is rejected
        self.balance = balance
        self.holdings = {}
        self.user_id = user_id

    @property
    def balance(self):
        return self._balance

    @balance.setter
    def balance(self, value):
        val = round(float(value), 8)
        if val < 0:
            raise ValueError("Balance cannot be negative.")
        self._balance = val

    # Each user type must return its own account tier description
    @abstractmethod
    def get_account_info(self):
        pass

    def get_fee_rate(self):
        return self.fee_rate

    def deposit(self, amount):
        amount = round(float(amount), 8)
        if amount <= 0:
            raise ValueError(
                "Deposit amount must be greater than zero. Negative numbers and zero are not allowed."
            )
        self.balance = round(self.balance + amount, 8)
        return f"Deposited ${amount:,.2f}. New balance: ${self.balance:,.2f}"

    def withdraw(self, amount):
        amount = round(float(amount), 8)
        if amount <= 0:
            raise ValueError(
                "Withdrawal amount must be greater than zero. Negative numbers and zero are not allowed."
            )
        if self.balance < amount:
            raise ValueError("Insufficient balance for withdrawal.")
        self.balance = round(self.balance - amount, 8)
        return f"Withdrew ${amount:,.2f}. New balance: ${self.balance:,.2f}"


class VipUser(User):
    fee_rate = 0.001

    def get_account_info(self):
        return f"VIP account ({self.fee_rate * 100:.1f}% trading fee)"


class StandardUser(User):
    fee_rate = 0.002

    def get_account_info(self):
        return f"Standard account ({self.fee_rate * 100:.1f}% trading fee)"
