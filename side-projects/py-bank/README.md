# PyBank

A banking simulation learning project with SQLite persistence, proper password hashing, and atomic transactions.

## Features

- **User registration & login** with secure PBKDF2-SHA256 password hashing
- **Multiple accounts per user** with unique names
- **Money transfers** between accounts with atomic transactions
- **Transaction history** with descriptions and timestamps
- **Decimal-safe money handling** - all amounts stored as integer cents
- **Input validation** for usernames, passwords, amounts, descriptions
- **Console-based UI** with guided menus

## Design Principles

| Principle | Implementation |
|-----------|----------------|
| **No floating-point money** | All amounts stored as integer cents (`int`) |
| **Secure passwords** | PBKDF2-HMAC-SHA256 with 600k iterations, per-user salt |
| **Atomic transfers** | `BEGIN IMMEDIATE` transactions with row-level locking |
| **No plain-text secrets** | Passwords never logged or stored in plain text |
| **Timing-safe auth** | Dummy hash verification for non-existent users |
| **SQLite WAL mode** | Concurrent readers, single writer |

## Quick Start

```bash
cd side-projects/py-bank
pip install -r requirements.txt  # only for tests
python main.py
```

## Usage

```
--- AUTH MENU ---
1. REGISTER
2. LOGIN
3. QUIT
> 1
--- REGISTRATION MENU ---
(leave the username empty to go back)
enter username: alice
enter password (min 8 characters): **********
--- BANK MENU ---
Welcome to pybank alice ^_^
Balance: 150.00
CHOOSE OPERATION YOU WISH TO PERFORM
1. SHOW MY ACCOUNTS
2. SHOW MY TRANSACTIONS
3. MAKE TRANSACTION
4. LOG OUT
5. QUIT
> 3
--- TRANSFER MENU ---
Your accounts:
ID 1 - $150.00

Type 'back' to return to the main menu at any prompt.

From account ID: 1
To account ID: 2
Amount: 50.00
Description (optional, press enter to skip): lunch
Confirm transfer? (yes/no): yes

Transfer successful! $50.00 sent from account 1 to account 2.
```

## Testing

```bash
cd side-projects/py-bank
pytest tests/ -v
```

## Project Structure

```
py-bank/
├── main.py              # Entry point
├── requirements.txt     # pytest only
├── pybank/
│   ├── __init__.py      # Exports: Bank, BankError, format_cents, parse_amount, auth_menu, bank_menu
│   ├── bank.py          # Core logic: users, accounts, transfers, transactions
│   └── menus.py         # Console UI: registration, login, bank operations
└── tests/
    └── test_bank.py     # Unit tests for all functionality
```

## Database Schema

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL
);

CREATE TABLE accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    balance_cents INTEGER NOT NULL DEFAULT 15000 CHECK (balance_cents >= 0),
    UNIQUE (name, user_id)
);

CREATE TABLE transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    src_account_id INTEGER NOT NULL REFERENCES accounts(id),
    dest_account_id INTEGER NOT NULL REFERENCES accounts(id),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    description TEXT NOT NULL DEFAULT 'personal transfer',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## Security Notes

- **Learning project only** - not for real banking use
- Passwords use 600k PBKDF2 iterations (configurable via `PBKDF2_ITERATIONS`)
- Each user gets a default account with $150.00 demo money
- Transfers validate ownership, balance, and positive amounts
- All user inputs validated and sanitized

## License

MIT
