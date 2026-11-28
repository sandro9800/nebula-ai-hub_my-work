"""Tests for the ExpenseTracker."""

import tempfile
from pathlib import Path
import pytest

from tracker import ExpenseTracker


def test_add_and_list():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        tracker.add("10.00", "Food", "Sandwich", date="2026-01-01")
        tracker.add("5.50", "Transport", "Bus", date="2026-01-02")

        expenses = tracker.list_all()
        assert len(expenses) == 2
        amounts = {e["amount"] for e in expenses}
        assert amounts == {10.00, 5.50}


def test_delete():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        tracker.add("10.00", "Food", "Sandwich", date="2026-01-01")
        tracker.add("20.00", "Food", "Pizza", date="2026-01-01")

        assert tracker.delete(1) is True
        assert tracker.delete(999) is False
        assert len(tracker.list_all()) == 1


def test_summary():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        tracker.add("10.00", "Food", "Sandwich", date="2026-01-01")
        tracker.add("20.00", "Food", "Pizza", date="2026-01-01")
        tracker.add("5.00", "Transport", "Bus", date="2026-01-01")

        summary = tracker.summary()
        assert summary["total"] == 35.00
        assert summary["count"] == 3
        assert summary["by_category"]["Food"] == 30.00
        assert summary["by_category"]["Transport"] == 5.00


def test_amount_validation():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        with pytest.raises(ValueError):
            tracker.add("-5.00", "Food", "Bad", date="2026-01-01")
        with pytest.raises(ValueError):
            tracker.add("0", "Food", "Bad", date="2026-01-01")
        with pytest.raises(ValueError):
            tracker.add("abc", "Food", "Bad", date="2026-01-01")


def test_text_fields_and_date():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        with pytest.raises(ValueError):
            tracker.add("5", "  ", "No category")
        with pytest.raises(ValueError):
            tracker.add("5", "Food", "   ")
        with pytest.raises(ValueError):
            tracker.add("5", "Food", "Bad date", date="banana")
        with pytest.raises(ValueError):
            tracker.add("5", "Food", "Impossible date", date="2026-02-31")

        expense = tracker.add("5", "Food", "Good date", date="2026-02-01")
        assert expense["date"] == "2026-02-01"


def test_filter_by_category_and_dates():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        tracker.add("1", "Food", "a", date="2026-01-01")
        tracker.add("2", "Food", "b", date="2026-02-01")
        tracker.add("3", "Coffee", "c", date="2026-03-01")

        assert [e["description"] for e in tracker.filter_expenses(category="food")] == ["b", "a"]
        assert [e["description"] for e in tracker.filter_expenses(start_date="2026-02-01")] == ["c", "b"]
        assert [e["description"] for e in tracker.filter_expenses(end_date="2026-01-31")] == ["a"]
        with pytest.raises(ValueError):
            tracker.filter_expenses(start_date="not-a-date")


def test_unreadable_file_backup():
    with tempfile.TemporaryDirectory() as tmp:
        data_file = Path(tmp) / "expenses.json"
        data_file.write_text("{ this is not json", encoding="utf-8")

        tracker = ExpenseTracker(data_file)
        assert tracker.list_all() == []
        tracker.add("5", "Food", "New", date="2026-01-01")

        backup = Path(tmp) / "expenses.json.bak"
        assert backup.read_text(encoding="utf-8") == "{ this is not json"


def test_export_csv():
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        tracker.add("1.5", "Food", "a", date="2026-01-01")
        out = Path(tmp) / "out.csv"
        assert tracker.export_csv(out) == 1
        lines = out.read_text(encoding="utf-8").splitlines()
        assert lines[0] == "id,date,category,amount,description"
        assert lines[1] == "1,2026-01-01,Food,1.5,a"


def test_decimal_precision():
    """Test that decimal amounts are handled correctly."""
    with tempfile.TemporaryDirectory() as tmp:
        tracker = ExpenseTracker(Path(tmp) / "expenses.json")
        tracker.add("10.005", "Food", "Rounds up")   # 10.01
        tracker.add("10.004", "Food", "Rounds down") # 10.00
        tracker.add("0.005", "Food", "Half cent")    # 0.01
        expenses = tracker.list_all()
        assert expenses[0]["amount"] == 10.01
        assert expenses[1]["amount"] == 10.00
        assert expenses[2]["amount"] == 0.01


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
