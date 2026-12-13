"""Command-line interface."""

import argparse
import calendar
import os
import re
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from . import reports, storage
from .periods import PERIODS, Period, period_for
from .storage import Expense, Ledger, TrackerError

# --- Argument types -------------------------------------------------------


def amount_arg(text: str) -> Decimal:
    if not re.fullmatch(r"-?[0-9]{1,12}(\.[0-9]{1,2})?", text):
        raise argparse.ArgumentTypeError(
            f"'{text}' is not a valid amount (use a number such as 20 or 12.50)"
        )
    amount = Decimal(text)
    if amount <= 0:
        raise argparse.ArgumentTypeError("amount must be greater than zero")
    return amount


def date_arg(text: str) -> date:
    try:
        day = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"'{text}' is not a valid date (use YYYY-MM-DD)"
        ) from None
    if not 1900 <= day.year <= 2999:
        raise argparse.ArgumentTypeError("year must be between 1900 and 2999")
    return day


def month_arg(text: str) -> int:
    if not re.fullmatch(r"0?[1-9]|1[0-2]", text):
        raise argparse.ArgumentTypeError("month must be a number from 1 to 12")
    return int(text)


def id_arg(text: str) -> int:
    if not re.fullmatch(r"[0-9]{1,18}", text):
        raise argparse.ArgumentTypeError(f"'{text}' is not a valid ID")
    return int(text)


def text_arg(text: str) -> str:
    return " ".join(text.split())  # newlines would break the table


def description_arg(text: str) -> str:
    description = text_arg(text)
    if not description:
        raise argparse.ArgumentTypeError("description cannot be empty")
    return description


# --- Commands -------------------------------------------------------------


def warn_if_over_budget(ledger: Ledger, day: date) -> None:
    warning = reports.budget_warning(ledger, period_for("monthly", day))
    if warning:
        print(warning, file=sys.stderr)


def cmd_add(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    when = args.date or date.today()
    expense = ledger.add(when, args.description, args.amount, args.category)
    storage.save(path, ledger)
    print(f"Expense added successfully (ID: {expense.id})")
    warn_if_over_budget(ledger, expense.date)


def cmd_update(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    fields = ("description", "amount", "category", "date")
    changes = {f: getattr(args, f) for f in fields if getattr(args, f) is not None}
    if not changes:
        raise TrackerError(
            "Nothing to update: give --description, --amount, --category or --date"
        )
    expense = ledger.get(args.id)
    for name, value in changes.items():
        setattr(expense, name, value)
    storage.save(path, ledger)
    print("Expense updated successfully")
    warn_if_over_budget(ledger, expense.date)


def cmd_delete(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    ledger.delete(args.id)
    storage.save(path, ledger)
    print("Expense deleted successfully")


def chosen_period(args: argparse.Namespace) -> Period | None:
    if args.period:
        return period_for(args.period, args.date or date.today())
    if args.date:
        raise TrackerError("--date needs --period (for example: --period weekly)")
    return None


def cmd_list(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    expenses: list[Expense] = reports.select(
        ledger.expenses, chosen_period(args), args.category
    )
    print(reports.table(expenses) if expenses else "No expenses found")


def cmd_summary(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    period = chosen_period(args)
    if args.month:
        month = period_for("monthly", date(date.today().year, args.month, 1))
        spent = reports.total(reports.select(ledger.expenses, month))
        name = calendar.month_name[args.month]
        print(f"Total expenses for {name}: {reports.money(spent)}")
    elif period:
        expenses = reports.select(ledger.expenses, period)
        print(f"Total expenses for {period.label}: {reports.money(reports.total(expenses))}")
        for category, spent in reports.by_category(expenses):
            print(f"  {category}: {reports.money(spent)}")
    else:
        print(f"Total expenses: {reports.money(reports.total(ledger.expenses))}")


def cmd_budget(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    first = date(date.today().year, args.month, 1)
    ledger.budgets[f"{first:%Y-%m}"] = args.amount
    storage.save(path, ledger)
    print(f"Budget for {first:%B %Y} set to {reports.money(args.amount)}")
    warn_if_over_budget(ledger, first)


def cmd_export(args: argparse.Namespace, ledger: Ledger, path: Path) -> None:
    output = Path(args.output).expanduser()
    if output.resolve() == path.resolve():
        raise TrackerError("Choose another file: that is where your expenses are stored")
    reports.write_csv(output, ledger.expenses)
    print(f"Exported {len(ledger.expenses)} expense(s) to {output}")


# --- Entry point ----------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker", description="Track your expenses."
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def command(name, handler, summary):
        sub = commands.add_parser(name, help=summary, description=summary)
        sub.set_defaults(handler=handler)
        return sub

    add = command("add", cmd_add, "Add an expense")
    add.add_argument("--description", type=description_arg, required=True)
    add.add_argument("--amount", type=amount_arg, required=True)
    add.add_argument("--category", type=text_arg, default="")
    add.add_argument("--date", type=date_arg, help="YYYY-MM-DD (default: today)")

    update = command("update", cmd_update, "Change an expense")
    update.add_argument("--id", type=id_arg, required=True)
    update.add_argument("--description", type=description_arg)
    update.add_argument("--amount", type=amount_arg)
    update.add_argument("--category", type=text_arg, help='use "" to remove it')
    update.add_argument("--date", type=date_arg, help="YYYY-MM-DD")

    delete = command("delete", cmd_delete, "Delete an expense")
    delete.add_argument("--id", type=id_arg, required=True)

    period_help = "current period, or the one containing --date"
    listing = command("list", cmd_list, "List expenses")
    listing.add_argument("--category", type=text_arg)
    listing.add_argument("--period", choices=PERIODS, help=period_help)
    listing.add_argument("--date", type=date_arg, help="YYYY-MM-DD, with --period")

    summary = command("summary", cmd_summary, "Show total expenses")
    span = summary.add_mutually_exclusive_group()
    span.add_argument("--month", type=month_arg, help="1-12, in the current year")
    span.add_argument("--period", choices=PERIODS, help=period_help)
    summary.add_argument("--date", type=date_arg, help="YYYY-MM-DD, with --period")

    budget = command("budget", cmd_budget, "Set a month's budget")
    budget.add_argument(
        "--month", type=month_arg, required=True, help="1-12, in the current year"
    )
    budget.add_argument("--amount", type=amount_arg, required=True)

    export = command("export", cmd_export, "Export all expenses to a CSV file")
    export.add_argument("--output", required=True, help="file to write (overwritten)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = storage.default_path()
    try:
        args.handler(args, storage.load(path), path)
        sys.stdout.flush()
    except BrokenPipeError:  # e.g. piped into `head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except (TrackerError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
