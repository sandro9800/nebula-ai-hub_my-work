"""Tests for PyBank."""

import tempfile
from pathlib import Path
import pytest

from pybank.bank import Bank, BankError, parse_amount, format_cents


@pytest.fixture
def bank():
    with tempfile.TemporaryDirectory() as tmp:
        yield Bank(Path(tmp) / "test.db")


def test_parse_amount():
    assert parse_amount("10") == 1000
    assert parse_amount("10.00") == 1000
    assert parse_amount("10.50") == 1050
    assert parse_amount("0.01") == 1
    assert parse_amount("1000.99") == 100099
    with pytest.raises(BankError):
        parse_amount("-5")
    with pytest.raises(BankError):
        parse_amount("0")
    with pytest.raises(BankError):
        parse_amount("abc")
    with pytest.raises(BankError):
        parse_amount("10.123")


def test_format_cents():
    assert format_cents(1000) == "10.00"
    assert format_cents(1050) == "10.50"
    assert format_cents(1) == "0.01"
    assert format_cents(-1050) == "-10.50"
    assert format_cents(0) == "0.00"


def test_register_and_login(bank):
    user_id = bank.register("alice", "password123")
    assert user_id > 0
    user = bank.login("alice", "password123")
    assert user["id"] == user_id
    assert user["username"] == "alice"


def test_duplicate_user(bank):
    bank.register("bob", "password123")
    with pytest.raises(BankError, match="already exists"):
        bank.register("bob", "different")


def test_invalid_username(bank):
    with pytest.raises(BankError):
        bank.register("ab", "password123")  # too short
    with pytest.raises(BankError):
        bank.register("a@b", "password123")  # invalid char


def test_invalid_password(bank):
    with pytest.raises(BankError):
        bank.register("charlie", "short")  # too short


def test_wrong_password(bank):
    bank.register("dave", "password123")
    with pytest.raises(BankError, match="incorrect"):
        bank.login("dave", "wrongpass")


def test_accounts_created_on_register(bank):
    user = bank.register("eve", "password123")
    accounts = bank.get_accounts(user["id"])
    assert len(accounts) == 1
    assert accounts[0]["name"] == "default"
    assert accounts[0]["balance_cents"] == 15_000


def test_transfer(bank):
    u1 = bank.register("user1", "pass1234")
    u2 = bank.register("user2", "pass1234")
    acc1 = bank.get_accounts(u1["id"])[0]["id"]
    acc2 = bank.get_accounts(u2["id"])[0]["id"]

    bank.transfer(u1["id"], acc1, acc2, 5000, "test transfer")

    a1 = bank.get_account(acc1)
    a2 = bank.get_account(acc2)
    assert a1["balance_cents"] == 10_000
    assert a2["balance_cents"] == 20_000


def test_insufficient_funds(bank):
    u1 = bank.register("u1", "pass1234")
    u2 = bank.register("u2", "pass1234")
    acc1 = bank.get_accounts(u1["id"])[0]["id"]
    acc2 = bank.get_accounts(u2["id"])[0]["id"]

    with pytest.raises(BankError, match="insufficient"):
        bank.transfer(u1["id"], acc1, acc2, 20_000)


def test_not_own_account(bank):
    u1 = bank.register("u1", "pass1234")
    u2 = bank.register("u2", "pass1234")
    acc1 = bank.get_accounts(u1["id"])[0]["id"]
    acc2 = bank.get_accounts(u2["id"])[0]["id"]

    with pytest.raises(BankError, match="not your account"):
        bank.transfer(u2["id"], acc1, acc2, 1000)


def test_same_account_transfer(bank):
    u1 = bank.register("u1", "pass1234")
    acc1 = bank.get_accounts(u1["id"])[0]["id"]

    with pytest.raises(BankError, match="same account"):
        bank.transfer(u1["id"], acc1, acc1, 1000)


def test_transaction_history(bank):
    u1 = bank.register("u1", "pass1234")
    u2 = bank.register("u2", "pass1234")
    acc1 = bank.get_accounts(u1["id"])[0]["id"]
    acc2 = bank.get_accounts(u2["id"])[0]["id"]

    bank.transfer(u1["id"], acc1, acc2, 5000, "first")
    bank.transfer(u1["id"], acc1, acc2, 3000, "second")

    txns = bank.get_transactions(u1["id"])
    assert len(txns) == 2
    assert txns[0]["description"] == "second"
    assert txns[1]["description"] == "first"

    # u2 should see incoming
    txns2 = bank.get_transactions(u2["id"])
    assert len(txns2) == 2
    assert txns2[0]["amount_cents"] == 3000
    assert "+" in format_cents(txns2[0]["amount_cents"])  # incoming


def test_amount_parsing_edge_cases():
    with pytest.raises(BankError):
        parse_amount("10.123")  # too many decimals
    with pytest.raises(BankError):
        parse_amount("1000000000000")  # too large


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
