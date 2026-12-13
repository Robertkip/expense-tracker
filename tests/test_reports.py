import unittest
from datetime import date
from decimal import Decimal

from expense_tracker import reports
from expense_tracker.storage import Expense


def expense(amount, category=""):
    return Expense(1, date(2026, 1, 1), "x", Decimal(amount), category)


class ReportTests(unittest.TestCase):
    def test_money(self):
        for amount, text in (("20", "$20"), ("20.5", "$20.50"), ("20.00", "$20"), ("100", "$100")):
            self.assertEqual(reports.money(Decimal(amount)), text)

    def test_totals_are_exact(self):
        self.assertEqual(reports.total([expense("0.10"), expense("0.20")]), Decimal("0.30"))

    def test_categories_ignore_case_and_sort_by_size(self):
        expenses = [expense("5", "Food"), expense("9"), expense("6", "food")]
        self.assertEqual(
            reports.by_category(expenses),
            [("Food", Decimal(11)), ("Uncategorized", Decimal(9))],
        )


if __name__ == "__main__":
    unittest.main()
