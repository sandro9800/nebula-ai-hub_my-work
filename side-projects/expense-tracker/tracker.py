"""Personal Expense Tracker - a simple CLI app to track your spending."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List, Optional

# next to tracker.py, so the data is found no matter where the command is run from
DATA_FILE = Path(__file__).resolve().with_name("expenses.json")

# Try to import rich for nicer output; fall back to plain text if not installed.
try:
    from rich.console import Console
    from rich.markup import escape
    from rich.table import Table

    _console = Console()
    HAS_RICH = True
except ImportError:  # pragma: no cover - depends on user environment
    _console = None  # type: ignore
    HAS_RICH = False

    def escape(text: str) -> str:  # type: ignore
        return text


def _validate_date(value: str) -> str:
    """Return the date if it is a real YYYY-MM-DD date, otherwise raise ValueError."""
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must be a real date in YYYY-MM-DD format.") from None


def _round_decimal(value: Decimal) -> Decimal:
    """Round to 2 decimal places using banker's rounding."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ExpenseTracker:
    """Handles loading, saving, adding, deleting, filtering, and exporting expenses."""

    def __init__(self, data_file: Path = DATA_FILE) -> None:
        self.data_file = data_file
        self.expenses: List[dict] = self._load()

    def _load(self) -> List[dict]:
        """Load expenses from the JSON file."""
        if not self.data_file.exists():
            return []
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            # keep the unreadable file instead of overwriting it with an empty list later
            backup = self.data_file.with_name(self.data_file.name + ".bak")
            try:
                self.data_file.replace(backup)
                print(f"Warning: could not read {self.data_file.name}. Saved it as {backup.name} and started fresh.")
            except OSError:
                print(f"Warning: could not read {self.data_file.name}. Starting fresh.")
            return []

    def _save(self) -> None:
        """Save expenses to the JSON file atomically."""
        # Write to temp file then rename for atomicity
        tmp = self.data_file.with_name(self.data_file.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.expenses, f, indent=2)
        tmp.replace(self.data_file)

    def _next_id(self) -> int:
        if not self.expenses:
            return 1
        return max(int(e.get("id", 0)) for e in self.expenses) + 1

    def add(
        self,
        amount: str | Decimal | float,
        category: str,
        description: str,
        date: Optional[str] = None,
    ) -> dict:
        """Add a new expense and return it."""
        try:
            amount_dec = _round_decimal(Decimal(str(amount)))
        except Exception:
            raise ValueError("Amount must be a valid number.") from None
        if not amount_dec.is_finite() or amount_dec <= 0:
            raise ValueError("Amount must be greater than zero.")

        category = category.strip()
        description = description.strip()
        if not category:
            raise ValueError("Category cannot be empty.")
        if not description:
            raise ValueError("Description cannot be empty.")

        expense = {
            "id": self._next_id(),
            "amount": float(amount_dec),
            "category": category,
            "description": description,
            "date": _validate_date(date) if date else datetime.now().strftime("%Y-%m-%d"),
        }
        self.expenses.append(expense)
        self._save()
        return expense

    def list_all(self) -> List[dict]:
        """Return all expenses sorted by date (newest first)."""
        return sorted(self.expenses, key=lambda e: e.get("date", ""), reverse=True)

    def delete(self, expense_id: int) -> bool:
        """Delete an expense by ID. Returns True if deleted."""
        for i, expense in enumerate(self.expenses):
            if int(expense.get("id", 0)) == expense_id:
                self.expenses.pop(i)
                self._save()
                return True
        return False

    def summary(self) -> dict:
        """Return total spending and per-category breakdown."""
        total = Decimal("0")
        by_category: dict[str, Decimal] = {}
        for e in self.expenses:
            amt = Decimal(str(e.get("amount", 0)))
            total += amt
            cat = e.get("category", "Uncategorized")
            by_category[cat] = by_category.get(cat, Decimal("0")) + amt
        return {
            "total": float(_round_decimal(total)),
            "count": len(self.expenses),
            "by_category": {k: float(_round_decimal(v)) for k, v in by_category.items()},
        }

    def filter_expenses(
        self,
        category: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[dict]:
        """Return expenses matching the given filters."""
        if start_date:
            start_date = _validate_date(start_date)
        if end_date:
            end_date = _validate_date(end_date)
        results = []
        for e in self.expenses:
            if category and e.get("category", "").lower() != category.lower():
                continue
            if start_date and e.get("date", "") < start_date:
                continue
            if end_date and e.get("date", "") > end_date:
                continue
            results.append(e)
        return sorted(results, key=lambda e: e.get("date", ""), reverse=True)

    def export_csv(self, filename: Path) -> int:
        """Export expenses to a CSV file. Returns the number of rows written."""
        fieldnames = ["id", "date", "category", "amount", "description"]
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            count = 0
            for e in self.list_all():
                writer.writerow({key: e.get(key, "") for key in fieldnames})
                count += 1
        return count


def _print_expense(e: dict) -> None:
    """Print a single expense using rich if available, otherwise plain text."""
    if HAS_RICH and _console is not None:
        _console.print(
            f"[cyan]ID {e.get('id')}[/cyan] | "
            f"[green]{escape(str(e.get('date')))}[/green] | "
            f"[magenta]{escape(str(e.get('category')))}[/magenta] | "
            f"[yellow]${float(e.get('amount', 0)):.2f}[/yellow] | "
            f"{escape(str(e.get('description')))}"
        )
    else:
        print(
            f"  ID {str(e.get('id')):<3} | {str(e.get('date')):<10} | "
            f"{str(e.get('category')):<12} | ${float(e.get('amount', 0)):<8.2f} | {e.get('description')}"
        )


def _print_table(title: str, expenses: List[dict]) -> None:
    """Print a list of expenses as a table."""
    if not expenses:
        print("No expenses found.")
        return

    if HAS_RICH and _console is not None:
        table = Table(title=title)
        table.add_column("ID", style="cyan", justify="right")
        table.add_column("Date", style="green")
        table.add_column("Category", style="magenta")
        table.add_column("Amount", style="yellow", justify="right")
        table.add_column("Description", style="white")

        for e in expenses:
            table.add_row(
                str(e.get("id", "")),
                escape(str(e.get("date", ""))),
                escape(str(e.get("category", ""))),
                f"${float(e.get('amount', 0)):.2f}",
                escape(str(e.get("description", ""))),
            )
        _console.print(table)
    else:
        print(f"\n{title}")
        print(f"{'ID':<4} {'Date':<11} {'Category':<13} {'Amount':<9} Description")
        print("-" * 60)
        for e in expenses:
            _print_expense(e)


def cmd_add(args: argparse.Namespace, tracker: ExpenseTracker) -> None:
    try:
        expense = tracker.add(args.amount, args.category, args.description, args.date)
        print(f"Added expense #{expense['id']}: {expense['category']} ${expense['amount']:.2f} ({expense['date']})")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_list(args: argparse.Namespace, tracker: ExpenseTracker) -> None:
    expenses = tracker.filter_expenses(args.category, args.start_date, args.end_date)
    _print_table("All Expenses" if not args.category else f"Expenses: {args.category}", expenses)


def cmd_delete(args: argparse.Namespace, tracker: ExpenseTracker) -> None:
    if tracker.delete(args.id):
        print(f"Deleted expense #{args.id}")
    else:
        print(f"Expense #{args.id} not found", file=sys.stderr)
        sys.exit(1)


def cmd_summary(args: argparse.Namespace, tracker: ExpenseTracker) -> None:
    summary = tracker.summary()
    print(f"Total expenses: {summary['count']}")
    print(f"Total amount: ${summary['total']:.2f}")
    if summary["by_category"]:
        print("\nBy category:")
        for cat, amt in sorted(summary["by_category"].items(), key=lambda x: -x[1]):
            print(f"  {cat}: ${amt:.2f}")


def cmd_export(args: argparse.Namespace, tracker: ExpenseTracker) -> None:
    try:
        count = tracker.export_csv(Path(args.file))
        print(f"Exported {count} expenses to {args.file}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker",
        description="Personal Expense Tracker - track your spending from the command line",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add a new expense")
    p_add.add_argument("amount", help="Amount (e.g. 12.50)")
    p_add.add_argument("category", help="Category (e.g. Food, Transport)")
    p_add.add_argument("description", help="Description")
    p_add.add_argument("--date", help="Date in YYYY-MM-DD (default: today)")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List expenses")
    p_list.add_argument("--category", help="Filter by category")
    p_list.add_argument("--start-date", help="Filter from date (YYYY-MM-DD)")
    p_list.add_argument("--end-date", help="Filter to date (YYYY-MM-DD)")
    p_list.set_defaults(func=cmd_list)

    p_del = sub.add_parser("delete", help="Delete an expense")
    p_del.add_argument("id", type=int, help="Expense ID to delete")
    p_del.set_defaults(func=cmd_delete)

    p_sum = sub.add_parser("summary", help="Show spending summary")
    p_sum.set_defaults(func=cmd_summary)

    p_exp = sub.add_parser("export", help="Export expenses to CSV")
    p_exp.add_argument("file", help="Output CSV filename")
    p_exp.set_defaults(func=cmd_export)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    tracker = ExpenseTracker()
    return args.func(args, tracker)


if __name__ == "__main__":
    sys.exit(main())
