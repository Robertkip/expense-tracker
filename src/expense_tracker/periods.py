"""Calendar periods: the week, month, quarter, half-year or year around a date."""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

PERIODS = ("weekly", "monthly", "quarterly", "half-yearly", "yearly")


@dataclass(frozen=True)
class Period:
    label: str
    start: date
    end: date  # inclusive

    def __contains__(self, day: date) -> bool:
        return self.start <= day <= self.end


def _months(label: str, year: int, first: int, last: int) -> Period:
    last_day = calendar.monthrange(year, last)[1]
    return Period(label, date(year, first, 1), date(year, last, last_day))


def period_for(kind: str, day: date) -> Period:
    year, month = day.year, day.month
    if kind == "weekly":
        start = day - timedelta(days=day.weekday())  # Monday
        end = start + timedelta(days=6)
        return Period(f"week {start} to {end}", start, end)
    if kind == "monthly":
        return _months(f"{calendar.month_name[month]} {year}", year, month, month)
    if kind == "quarterly":
        quarter = (month - 1) // 3 + 1
        return _months(f"Q{quarter} {year}", year, quarter * 3 - 2, quarter * 3)
    if kind == "half-yearly":
        if month <= 6:
            return _months(f"Jan-Jun {year}", year, 1, 6)
        return _months(f"Jul-Dec {year}", year, 7, 12)
    if kind == "yearly":
        return _months(str(year), year, 1, 12)
    raise ValueError(f"unknown period: {kind}")
