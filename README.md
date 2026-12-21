# Expense Tracker and Personal Finance

A Python 3.10+ CLI and SQLite-backed personal-finance web application. CLI JSON behavior remains available unchanged.

## Installation and startup

No Python packages are required. Install Node test dependency with `npm install` (Node.js required). Start the web app with `python -m expense_tracker.web --db expenses.sqlite3 --host 127.0.0.1 --port 8000`, then open http://127.0.0.1:8000. The SQLite schema is created on first start.

The CLI remains `python -m expense_tracker`, for example `python -m expense_tracker add 12.50 food "Lunch" --date 2024-04-15`. Import its JSON data into SQLite using `python -m expense_tracker.import_json expenses.json --db expenses.sqlite3`. Both current JSON and legacy float-array files are accepted; import is transactional and preserves IDs.

## API reference

All endpoints use JSON. Expense fields are `amount` (decimal dollars on writes) or `amount_cents` (integer), `category`, `description`, and `date` (YYYY-MM-DD). Example: `curl -X POST localhost:8000/api/expenses -H 'Content-Type: application/json' -d '{"amount":"12.50","category":"food","description":"Lunch","date":"2024-04-15"}'`.

* `GET /api/expenses?search=lunch&category=food&from=2024-04-01&to=2024-04-30&month=2024-04&sort=date` lists/filter/sorts; sort is `date` or `amount`.
* `POST /api/expenses` creates; `GET /api/expenses/{id}` gets; `PUT /api/expenses/{id}` updates; `DELETE /api/expenses/{id}` deletes.
* `POST /api/budgets` with `{"category":"food","amount":"300"}` sets/updates; `GET /api/budgets` lists; `DELETE /api/budgets/{category}` deletes.
* `GET /api/summary?month=2024-04` returns total cents and per-category spent/budget/remaining/overspent cents.
* `GET /api/series?from=2024-01&to=2024-06` returns monthly total cents.

Invalid input returns HTTP 400 and `{"error":"..."}`; missing resources return 404. Categories match case-insensitively and preserve first-seen spelling. Amounts are positive and have at most two decimal places.

## Tests

Install the declared frontend dependency using `npm install`. Run all backend and frontend tests in one command from the repository root: `python -m unittest discover -s tests -v && npm test`.
