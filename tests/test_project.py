import pytest

from project import CryptoExchange, StandardUser, VipUser


def test_negative_initial_balance_is_rejected():
    with pytest.raises(ValueError, match="cannot be negative"):
        StandardUser("Alice", -10.0)


def test_polymorphism_fee_rates_and_account_info():
    std_user = StandardUser("Std", 100.0)
    vip_user = VipUser("Vip", 100.0)

    assert std_user.get_fee_rate() == 0.002
    assert vip_user.get_fee_rate() == 0.001
    assert "Standard" in std_user.get_account_info()
    assert "VIP" in vip_user.get_account_info()


def test_quote_trade_adds_fee_on_buy_and_subtracts_on_sell():
    exchange = CryptoExchange({"BTC": 1000.0})
    user = StandardUser("Alice", 5000.0)

    _, buy_fee, buy_total = exchange.quote_trade(user, "BTC", "BUY", 1.0)
    _, sell_fee, sell_total = exchange.quote_trade(user, "BTC", "SELL", 1.0)

    assert buy_fee == 2.0
    assert buy_total == 1002.0
    assert sell_fee == 2.0
    assert sell_total == 998.0


def test_buy_and_sell_repeated_tenths_leaves_no_float_dust():
    exchange = CryptoExchange({"SOL": 100.0})
    user = VipUser("Trader", 1000.0)

    for _ in range(3):
        exchange.buy_coin(user, "SOL", 0.1)
    assert user.holdings["SOL"] == 0.3

    for _ in range(3):
        exchange.sell_coin(user, "SOL", 0.1)
    assert "SOL" not in user.holdings


def test_deposit_and_withdraw_limits():
    user = StandardUser("Bob", 100.0)
    user.deposit(25.5)
    assert user.balance == 125.5

    user.withdraw(25.5)
    assert user.balance == 100.0

    with pytest.raises(ValueError, match="Insufficient balance"):
        user.withdraw(100.01)
