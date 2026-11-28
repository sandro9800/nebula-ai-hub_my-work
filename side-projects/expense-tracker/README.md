# Expense Tracker

A simple CLI expense tracking application with JSON persistence, decimal-safe money handling, and rich terminal output.

## Features

- **Add expenses** with amount, category, description, and date
- **List expenses** with optional filters (category, date range)
- **Delete expenses** by ID
- **Spending summary** with totals and per-category breakdown
- **CSV export** for spreadsheet analysis
- **Decimal-safe arithmetic** using Python's `Decimal` type
- **Atomic JSON saves** via temp-file rename
- **Corrupted file recovery** - backs up unreadable JSON automatically
- **Rich terminal tables** (optional, falls back to plain text)

## Quick Start

```bash
cd side-projects/expense-tracker
pip install -r requirements.txt
python tracker.py add 12.50 Food "Lunch with friends"
python tracker.py list
python tracker.py summary
python tracker.py export expenses.csv
```

## Commands

| Command | Description |
|---------|-------------|
| `add <amount> <category> <description> [--date YYYY-MM-DD]` | Add new expense |
| `list [--category CAT] [--start-date YYYY-MM-DD] [--end-date YYYY-MM-DD]` | List expenses |
| `delete <id>` | Delete expense by ID |
| `summary` | Show total and per-category breakdown |
| `export <file.csv>` | Export to CSV |

## Examples

```bash
# Add expenses
python tracker.py add 25.00 Food "Team lunch"
python tracker.py add 15.50 Transport "Uber to airport" --date 2026-01-15

# List with filters
python tracker.py list --category Food
python tracker.py list --start-date 2026-01-01 --end-date 2026-01-31

# Summary
python tracker.py summary
# Total expenses: 2
# Total amount: $40.50
# By category:
#   Food: $25.00
#   Transport: $15.50

# Export
python tracker.py export expenses.csv
```

## Data Storage

Expenses stored in `expenses.json` next to the script:

```json
[
  {
    "id": 1,
    "amount": 25.0,
    "category": "Food",
    "description": "Team lunch",
    "date": "2026-01-15"
  }
]
```

- **Atomic writes**: Uses temp file + rename to prevent corruption
- **Auto-backup**: Corrupted JSON files are renamed to `.bak` before starting fresh
- **Portable**: Data file stays with the script regardless of working directory

## Money Handling

- Uses Python's `Decimal` type for exact arithmetic
- Amounts rounded to 2 decimal places (banker's rounding)
- Stored as float in JSON for compatibility, but computed as Decimal
- Validation: amounts must be > 0, max 2 decimal places

## Testing

```bash
cd side-projects/expense-tracker
pytest test_tracker.py -v
```

## Project Structure

```
expense-tracker/
├── tracker.py          # Main CLI + ExpenseTracker class
├── test_tracker.py     # Unit tests
├── requirements.txt    # rich (optional), pytest
├── expenses.json       # Data file (created automatically)
└── README.md
```

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| JSON storage | Simple, human-readable, no external deps |
| Decimal for money | Avoids floating-point errors |
| Atomic temp-file rename | Prevents data loss on crash/power loss |
| Auto-backup corrupted files | Never silently lose user data |
| Rich optional | Works without extra deps, prettier with them |

## License

MIT
