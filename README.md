# Expense Tracker

A Python 3.10+ command-line expense tracker using only the standard library. Run with `python -m expense_tracker`; choose the JSON file using `--file PATH` before the command.

## Commands

```sh
python -m expense_tracker add 12.50 food "Lunch" --date 2024-04-15
python -m expense_tracker list [--category food]
python -m expense_tracker delete 1
python -m expense_tracker summary 2024-04
python -m expense_tracker budget set food 300
python -m expense_tracker budget list
python -m expense_tracker budget delete food
python -m expense_tracker export expenses.csv
python -m expense_tracker import expenses.csv
```

`monthly-summary` remains an alias for `summary`. Amounts accept up to two decimal places and must be positive; they display with exactly two decimals. Category matching is case-insensitive and preserves the first spelling. Budgets apply to each month and summary reports spending and remaining/overspent values.

CSV files use the columns `id,date,amount,category,description`; imported IDs are ignored and reassigned. CSV output quotes fields as needed. Import validates the entire file before writing; all bad rows are reported with line numbers and nothing is imported if any row is invalid.

## Data format and migration

New data is stored as JSON with `expenses` and `budgets`, for example:

```json
{"expenses":[{"id":1,"amount_cents":1250,"category":"food","description":"Lunch","date":"2024-04-15"}],"budgets":{"food":30000}}
```

Amounts and budget values are integer cents. Existing JSON expense arrays using the old floating `amount` field continue to load automatically; the next successful write converts them to `amount_cents`. Mixed or unknown expense formats are rejected clearly. Writes use an atomic replacement to protect existing files against interrupted writes.

## Tests

Run `python -m unittest discover -s tests` from the repository root.
