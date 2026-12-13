import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from expense_tracker import storage
from expense_tracker.storage import Ledger, TrackerError


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "data" / "expenses.json"

    def saved(self):
        ledger = Ledger()
        ledger.add(date(2026, 1, 2), "Café", Decimal("0.10"), "Food")
        ledger.budgets["2026-01"] = Decimal("50")
        storage.save(self.path, ledger)
        return ledger

    def test_missing_file_is_empty(self):
        self.assertEqual(storage.load(self.path), Ledger())

    def test_round_trip(self):
        self.assertEqual(self.saved(), storage.load(self.path))

    def test_damaged_files_are_reported_and_kept(self):
        self.path.parent.mkdir()
        for content in ("{oops", "[]", "{}", '{"next_id":1,"expenses":[{}],"budgets":{}}'):
            with self.subTest(content):
                self.path.write_text(content)
                with self.assertRaisesRegex(TrackerError, "damaged"):
                    storage.load(self.path)
                self.assertEqual(self.path.read_text(), content)

    def test_failed_save_keeps_old_data(self):
        ledger = self.saved()
        before = self.path.read_text()
        ledger.delete(1)
        with mock.patch("os.replace", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                storage.save(self.path, ledger)
        self.assertEqual(self.path.read_text(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


if __name__ == "__main__":
    unittest.main()
