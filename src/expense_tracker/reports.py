"""Filtering, totals, and formatting for output."""

import csv
from decimal import Decimal
from pathlib import Path

from .periods import Period
from .storage import Expense, Ledger


def money(amount: Decimal) -> str:
    return f"${amount:.0f}" if amount == amount.to_integral_value() else f"${amount:.2f}"


def total(expenses: list[Expense]) -> Decimal:
    return sum((e.amount for e in expenses), Decimal(0))


def select(
    expenses: list[Expense], period: Period | None = None, category: str | None = None
) -> list[Expense]:
    return [
        e
        for e in expenses
        if (period is None or e.date in period)
        and (category is None or e.category_label.casefold() == category.casefold())
    ]


def by_category(expenses: list[Expense]) -> list[tuple[str, Decimal]]:
    """Totals per category, largest first. "food" and "Food" count as one."""
    labels: dict[str, str] = {}
    totals: dict[str, Decimal] = {}
    for e in expenses:
        key = e.category_label.casefold()
        labels.setdefault(key, e.category_label)
        totals[key] = totals.get(key, Decimal(0)) + e.amount
    ranked = sorted(totals, key=lambda key: (-totals[key], key))
    return [(labels[key], totals[key]) for key in ranked]


def budget_warning(ledger: Ledger, month: Period) -> str | None:
    budget = ledger.budgets.get(f"{month.start:%Y-%m}")
    spent = total(select(ledger.expenses, month))
    if budget is None or spent <= budget:
        return None
    return (
        f"Warning: you are {money(spent - budget)} over your {month.label} budget "
        f"(spent {money(spent)} of {money(budget)})"
    )


def table(expenses: list[Expense]) -> str:
    """Aligned columns. Category appears only when an expense has one."""
    show_category = any(e.category for e in expenses)
    rows = [["ID", "Date", "Description", "Category", "Amount"]]
    rows += [
        [str(e.id), str(e.date), e.description, e.category_label, money(e.amount)]
        for e in expenses
    ]
    if not show_category:
        rows = [row[:3] + row[4:] for row in rows]
    widths = [max(map(len, column)) for column in zip(*rows)]
    return "\n".join(
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip()
        for row in rows
    )


def write_csv(path: Path, expenses: list[Expense]) -> None:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["ID", "Date", "Description", "Category", "Amount"])
        for e in expenses:
            writer.writerow([e.id, e.date, e.description, e.category, f"{e.amount:.2f}"])
