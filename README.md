# Expense Tracker

Track your expenses from the command line, and see what you spent by week,
month, quarter, half-year or year. Needs Python 3.10 or later and nothing else.

Project page: https://roadmap.sh/projects/expense-tracker

Source code: https://github.com/Robertkip/expense-tracker/tree/main

## Install

From this folder, with [pipx](https://pipx.pypa.io):

```bash
pipx install .
```

Or in a virtual environment:

```bash
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/expense-tracker --help
```

## Use

```bash
# Add, change, delete
expense-tracker add --description "Lunch" --amount 20
expense-tracker add --description "Bus" --amount 2.50 --category Transport --date 2026-12-01
expense-tracker update --id 1 --amount 25
expense-tracker delete --id 2

# View
expense-tracker list
expense-tracker list --category Transport
expense-tracker list --period weekly

# Totals
expense-tracker summary                       # everything
expense-tracker summary --month 8             # August of this year
expense-tracker summary --period quarterly    # this quarter, by category
expense-tracker summary --period half-yearly --date 2026-03-15   # Jan-Jun 2026

# Budget and export
expense-tracker budget --month 12 --amount 500
expense-tracker export --output expenses.csv
```

`--period` accepts `weekly` (Monday to Sunday), `monthly`, `quarterly`,
`half-yearly` (Jan-Jun, Jul-Dec) and `yearly`. It shows the current period
unless you give a `--date` inside another one.

Budgets apply to months of the current year. You get a warning when adding or
changing an expense leaves that month over budget.

## Your data

Expenses are stored in `~/.expense-tracker/expenses.json`, separately for each
user of the computer. Set `EXPENSE_TRACKER_FILE` to use a different file.

## Run the tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```
