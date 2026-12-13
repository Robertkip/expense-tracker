#!/usr/bin/env bash
# Fill a separate test file with sample expenses. Your real data is not touched.
# Running it again resets the test file.
set -euo pipefail

export EXPENSE_TRACKER_FILE=/tmp/expense-tracker-sample.json
export PYTHONPATH="$(cd "$(dirname "$0")/.." && pwd)/src"
rm -f "$EXPENSE_TRACKER_FILE"

while IFS=, read -r day category amount description; do
    python3 -m expense_tracker add --date "$day" --category "$category" \
        --amount "$amount" --description "$description" > /dev/null
done <<'DATA'
2026-01-01,Rent,300,January rent
2026-01-06,Water,15.50,Water bill
2026-02-14,Shopping,80,Clothes
2026-03-01,Rent,300,March rent
2026-03-20,Transport,25,Bus pass
2026-05-05,Water,18,Water bill
2026-06-30,Shopping,45.75,Groceries
2026-07-01,Rent,300,July rent
2026-08-10,Transport,30,Taxi
2026-09-15,Water,16.25,Water bill
2026-10-01,Rent,300,October rent
2026-11-20,Shopping,120,Shoes
2026-12-01,Rent,300,December rent
2026-12-03,Water,17.50,Water bill
2026-12-08,Transport,12,Bus fare
2026-12-10,Shopping,65.25,Groceries
2026-12-12,Transport,8.50,Taxi
DATA

echo "Sample data is ready. To use it in this terminal, run:"
echo "  export EXPENSE_TRACKER_FILE=$EXPENSE_TRACKER_FILE"
