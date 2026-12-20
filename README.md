# Expense Tracker

A Python 3.10+ command-line expense tracker using only the standard library. No installation or third-party packages are required; run it from this repository with `python -m expense_tracker`.

The default data file is `expenses.json` in the current directory. Choose another file with the global `--file PATH` option (also accepted as `--data-file`); put this option before the command.

## Commands

Add an expense (amount and category are required; description is optional; date defaults to today):

```sh
python -m expense_tracker add 12.50 food "Lunch" --date 2024-04-15
```

List every expense, or filter by category:

```sh
python -m expense_tracker list
python -m expense_tracker list --category food
```

Delete by the expense ID shown in the list:

```sh
python -m expense_tracker delete 1
```

Show the total and per-category totals for a month:

```sh
python -m expense_tracker summary 2024-04
```
(`monthly-summary` is also accepted as an alias for `summary`.)

To use a custom file with any command, for example: `python -m expense_tracker --file ~/expenses.json list`.

## Budgets and CSV

Set a monthly category limit, list limits, or delete one:

```sh
python -m expense_tracker budget set food 300
python -m expense_tracker budget list
python -m expense_tracker budget delete food
```

Monthly summaries include spending, any budget, and the remaining or overspent amount. Categories compare case-insensitively while preserving their first-seen spelling. Export/import expenses with `python -m expense_tracker export expenses.csv` and `python -m expense_tracker import expenses.csv`.

## Data format and migration

New files are UTF-8 JSON objects containing an `expenses` array and a `budgets` object. Expense amounts are stored as positive integer `amount_cents` (1250 means 12.50); budgets also store integer cents. For example:

```json
{"expenses": [{"id": 1, "amount_cents": 1250, "category": "food", "description": "Lunch", "date": "2024-04-15"}], "budgets": {}}
```

Existing JSON array files with numeric `amount` fields continue to load automatically. Their amounts are converted to cents; the new format is written the next time any data is changed. Missing or empty files are treated as an empty tracker. Invalid input and malformed data produce a clear error and non-zero exit status.

## Tests

Run the standard-library unit tests from the repository root:

```sh
python -m unittest discover -s tests
```
