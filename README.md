# Expense Tracker

A Python 3.10+ command-line expense tracker using only the standard library. Run with `python -m expense_tracker`. The default JSON file is `expenses.json`; use global `--file PATH` before the command to select another.

## Commands

```sh
python -m expense_tracker add 12.50 food "Lunch" --date 2024-04-15
python -m expense_tracker list
python -m expense_tracker list --category FOOD
python -m expense_tracker delete 1
python -m expense_tracker summary 2024-04
python -m expense_tracker budget set food 300
python -m expense_tracker budget list
python -m expense_tracker budget delete food
python -m expense_tracker export expenses.csv
python -m expense_tracker import expenses.csv
```

Amounts accept at most two decimal places and must be positive. Categories are matched case-insensitively; the first spelling is retained. Budgets are monthly limits, and summaries report spending plus any budget and remaining/overspent amount. CSV uses `id,date,amount,category,description`; imported IDs are ignored and new IDs assigned. Imports are transactional: any invalid row prevents all rows from being imported.

## Data format and migration

Amounts are stored as integer cents. The JSON file contains an `expenses` array and a `budgets` object, for example:

```json
{"expenses":[{"id":1,"amount_cents":1250,"category":"food","description":"Lunch","date":"2024-04-15"}],"budgets":{"food":{"category":"food","amount_cents":30000}}}
```

Existing files containing the legacy expense array with numeric `amount` fields are loaded automatically and converted accurately to cents. The next successful write saves the new format. Malformed, mixed or unknown formats are reported clearly. Writes replace the data file atomically.

## Tests

Run `python -m unittest discover -s tests` from the repository root.
