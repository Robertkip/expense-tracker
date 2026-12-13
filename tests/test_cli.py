import contextlib
import csv
import io
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from expense_tracker import cli


class FixedDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 8, 6)


class CliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.data = self.folder / "expenses.json"
        for patch in (
            mock.patch.dict(os.environ, {"EXPENSE_TRACKER_FILE": str(self.data)}),
            mock.patch.object(cli, "date", FixedDate),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(list(args))
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 0, err)
        return out.rstrip("\n")

    def fails(self, message, *args):
        code, _, err = self.run_cli(*args)
        self.assertNotEqual(code, 0)
        self.assertIn(message, err)

    def add(self, description, amount, *extra):
        return self.ok("add", "--description", description, "--amount", amount, *extra)

    def test_brief_example(self):
        self.assertEqual(self.add("Lunch", "20"), "Expense added successfully (ID: 1)")
        self.assertEqual(self.add("Dinner", "10"), "Expense added successfully (ID: 2)")
        self.assertEqual(
            self.ok("list"),
            "ID  Date        Description  Amount\n"
            "1   2026-08-06  Lunch        $20\n"
            "2   2026-08-06  Dinner       $10",
        )
        self.assertEqual(self.ok("summary"), "Total expenses: $30")
        self.assertEqual(self.ok("delete", "--id", "2"), "Expense deleted successfully")
        self.assertEqual(self.ok("summary"), "Total expenses: $20")
        self.assertEqual(self.ok("summary", "--month", "8"), "Total expenses for August: $20")

    def test_deleted_id_is_not_reused(self):
        self.add("Lunch", "20")
        self.ok("delete", "--id", "1")
        self.assertIn("ID: 2", self.add("Dinner", "10"))

    def test_update_changes_only_given_fields(self):
        self.add("Lunch", "20", "--category", "Food")
        self.ok("update", "--id", "1", "--amount", "25.50")
        self.assertRegex(self.ok("list"), r"2026-08-06 +Lunch +Food +\$25\.50")
        self.ok("update", "--id", "1", "--category", "")
        self.assertNotIn("Category", self.ok("list"))

    def test_month_means_current_year(self):
        self.add("Old", "5", "--date", "2025-08-01")
        self.add("New", "7")
        self.assertEqual(self.ok("summary", "--month", "8"), "Total expenses for August: $7")

    def test_period_summaries(self):
        for amount, day in (
            ("1", "2026-08-03"), ("2", "2026-08-31"), ("4", "2026-09-01"),
            ("8", "2026-12-31"), ("16", "2026-01-01"), ("32", "2025-12-31"),
        ):
            self.add("x", amount, "--date", day)
        for kind, label, expected in (
            ("weekly", "week 2026-08-03 to 2026-08-09", 1),
            ("monthly", "August 2026", 3),
            ("quarterly", "Q3 2026", 7),
            ("half-yearly", "Jul-Dec 2026", 15),
            ("yearly", "2026", 31),
        ):
            self.assertEqual(
                self.ok("summary", "--period", kind),
                f"Total expenses for {label}: ${expected}\n  Uncategorized: ${expected}",
            )
        self.assertIn("$32", self.ok("summary", "--period", "yearly", "--date", "2025-01-01"))
        self.assertEqual(len(self.ok("list", "--period", "weekly").splitlines()), 2)

    def test_category_filter(self):
        self.add("Lunch", "20", "--category", "Food")
        self.add("Bus", "3")
        self.assertNotIn("Bus", self.ok("list", "--category", "food"))
        self.assertNotIn("Lunch", self.ok("list", "--category", "uncategorized"))
        self.assertEqual(self.ok("list", "--category", "Rent"), "No expenses found")

    def test_budget_warning(self):
        self.ok("budget", "--month", "8", "--amount", "20")
        add = ("add", "--description", "x", "--amount")
        self.assertEqual(self.run_cli(*add, "20")[2], "")  # exactly on budget
        self.assertIn("$1 over your August 2026 budget", self.run_cli(*add, "1")[2])
        self.assertEqual(self.run_cli(*add, "99", "--date", "2026-09-01")[2], "")
        update = self.run_cli("update", "--id", "1", "--amount", "24")
        self.assertIn("$5 over", update[2])

    def test_export(self):
        self.add('Tea, "green"', "2.5", "--category", "Food")
        target = self.folder / "out.csv"
        self.ok("export", "--output", str(target))
        with target.open(newline="", encoding="utf-8") as file:
            rows = list(csv.reader(file))
        self.assertEqual(rows[1], ["1", "2026-08-06", 'Tea, "green"', "Food", "2.50"])

    def test_export_will_not_overwrite_the_data(self):
        self.add("Lunch", "20")
        self.fails("Choose another file", "export", "--output", str(self.data))
        self.assertEqual(self.ok("summary"), "Total expenses: $20")

    def test_invalid_input(self):
        for amount, message in (
            ("-5", "greater than zero"), ("0", "greater than zero"),
            ("abc", "not a valid amount"), ("nan", "not a valid amount"),
            ("1.234", "not a valid amount"),
        ):
            self.fails(message, "add", "--description", "x", "--amount", amount)
        self.fails("cannot be empty", "add", "--description", " ", "--amount", "1")
        self.fails("not a valid date", "add", "--description", "x", "--amount", "1", "--date", "2026-02-30")
        self.fails("1 to 12", "summary", "--month", "13")
        self.fails("No expense found with ID 9", "delete", "--id", "9")
        self.fails("No expense found with ID 9", "update", "--id", "9", "--amount", "1")
        self.fails("Nothing to update", "update", "--id", "9")
        self.fails("needs --period", "list", "--date", "2026-01-01")
        self.fails("not allowed with", "summary", "--month", "1", "--period", "weekly")
        self.assertFalse(self.data.exists())


if __name__ == "__main__":
    unittest.main()
