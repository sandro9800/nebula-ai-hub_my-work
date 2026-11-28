#!/usr/bin/env python3
"""PyBank - A simple banking simulation."""

from pybank.bank import Bank
from pybank.menus import auth_menu, bank_menu


def main():
    with Bank() as bank:
        while True:
            user = auth_menu(bank)
            if user is None:
                continue
            if user == "quit":
                break
            result = bank_menu(bank, user)
            if result == "quit":
                break
    print("\nGoodbye!")


if __name__ == "__main__":
    main()
