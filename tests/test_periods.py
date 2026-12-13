import unittest
from datetime import date

from expense_tracker.periods import period_for


class PeriodTests(unittest.TestCase):
    def check(self, kind, day, start, end):
        period = period_for(kind, date.fromisoformat(day))
        self.assertEqual((str(period.start), str(period.end)), (start, end))

    def test_week_runs_monday_to_sunday(self):
        self.check("weekly", "2026-12-13", "2026-12-07", "2026-12-13")  # Sunday
        self.check("weekly", "2026-12-14", "2026-12-14", "2026-12-20")  # Monday

    def test_week_crosses_year(self):
        self.check("weekly", "2027-01-01", "2026-12-28", "2027-01-03")

    def test_month_handles_leap_year(self):
        self.check("monthly", "2028-02-10", "2028-02-01", "2028-02-29")
        self.check("monthly", "2026-02-10", "2026-02-01", "2026-02-28")

    def test_quarters(self):
        self.check("quarterly", "2026-03-31", "2026-01-01", "2026-03-31")
        self.check("quarterly", "2026-04-01", "2026-04-01", "2026-06-30")
        self.check("quarterly", "2026-12-31", "2026-10-01", "2026-12-31")

    def test_half_years(self):
        self.check("half-yearly", "2026-06-30", "2026-01-01", "2026-06-30")
        self.check("half-yearly", "2026-07-01", "2026-07-01", "2026-12-31")

    def test_year(self):
        self.check("yearly", "2026-05-05", "2026-01-01", "2026-12-31")


if __name__ == "__main__":
    unittest.main()
