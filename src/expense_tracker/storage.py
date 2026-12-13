"""Expense data and the JSON file it lives in."""

import json
import os
import tempfile
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

UNCATEGORIZED = "Uncategorized"


class TrackerError(Exception):
    """A problem to report to the user, without a traceback."""


@dataclass
class Expense:
    id: int
    date: date
    description: str
    amount: Decimal
    category: str = ""

    @property
    def category_label(self) -> str:
        return self.category or UNCATEGORIZED


@dataclass
class Ledger:
    expenses: list[Expense] = field(default_factory=list)
    budgets: dict[str, Decimal] = field(default_factory=dict)  # "YYYY-MM" -> amount
    next_id: int = 1

    def add(self, when: date, description: str, amount: Decimal, category: str) -> Expense:
        expense = Expense(self.next_id, when, description, amount, category)
        self.expenses.append(expense)
        self.next_id += 1  # never decreases, so deleted IDs are not reused
        return expense

    def get(self, expense_id: int) -> Expense:
        for expense in self.expenses:
            if expense.id == expense_id:
                return expense
        raise TrackerError(f"No expense found with ID {expense_id}")

    def delete(self, expense_id: int) -> None:
        self.expenses.remove(self.get(expense_id))


def default_path() -> Path:
    override = os.environ.get("EXPENSE_TRACKER_FILE")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".expense-tracker" / "expenses.json"


def _positive(text: object) -> Decimal:
    if not isinstance(text, str):
        raise ValueError("amount must be stored as text")
    amount = Decimal(text)
    if not amount.is_finite() or amount <= 0:
        raise ValueError("amount must be positive")
    return amount


def load(path: Path) -> Ledger:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        expenses = [
            Expense(
                id=int(item["id"]),
                date=date.fromisoformat(item["date"]),
                description=str(item["description"]),
                amount=_positive(item["amount"]),
                category=str(item["category"]),
            )
            for item in raw["expenses"]
        ]
        budgets = {month: _positive(amount) for month, amount in raw["budgets"].items()}
        next_id = max([int(raw["next_id"])] + [e.id + 1 for e in expenses])
    except FileNotFoundError:
        return Ledger()
    except (ValueError, ArithmeticError, KeyError, TypeError, AttributeError) as error:
        raise TrackerError(
            f"The data file {path} is damaged and was left unchanged. "
            "Repair it, or move it away to start fresh."
        ) from error
    return Ledger(expenses, budgets, next_id)


def save(path: Path, ledger: Ledger) -> None:
    """Write to a temporary file, then swap it in, so a crash can't corrupt the data."""
    data = {
        "next_id": ledger.next_id,
        "expenses": [
            {
                "id": e.id,
                "date": e.date.isoformat(),
                "description": e.description,
                "amount": str(e.amount),
                "category": e.category,
            }
            for e in ledger.expenses
        ],
        "budgets": {month: str(amount) for month, amount in ledger.budgets.items()},
    }
    path = path.resolve()  # keep a symlinked data file a symlink
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".expenses-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as temp:
            json.dump(data, temp, indent=2, ensure_ascii=False)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, path)
    except BaseException:
        os.unlink(temp_name)
        raise
