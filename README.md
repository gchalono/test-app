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

## Data format

The file is a UTF-8 JSON array. Each entry has an integer `id`, positive numeric `amount`, string `category`, string `description`, and ISO date string `date` (`YYYY-MM-DD`). For example:

```json
[
  {"id": 1, "amount": 12.5, "category": "food", "description": "Lunch", "date": "2024-04-15"}
]
```

A missing or empty file is treated as an empty tracker and is created when an expense is saved. Invalid input and malformed data produce a clear error and non-zero exit status.

## Tests

Run the standard-library unit tests from the repository root:

```sh
python -m unittest discover -s tests
```
