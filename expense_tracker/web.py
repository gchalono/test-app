"""Standard-library JSON API and static web server."""
import argparse
import json
import re
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .database import Database
from .models import Expense, validate_amount, validate_date


def make_handler(database):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, data):
            body = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def body(self):
            length = int(self.headers.get("Content-Length", 0))
            value = json.loads(self.rfile.read(length))
            if not isinstance(value, dict):
                raise ValueError("request body must be a JSON object")
            return value

        @staticmethod
        def resource_id(path):
            value = path.rsplit("/", 1)[-1]
            try:
                identifier = int(value)
            except (ValueError, TypeError) as exc:
                raise ValueError("resource ID must be an integer") from exc
            if identifier <= 0:
                raise ValueError("resource ID must be a positive integer")
            return identifier

        @staticmethod
        def valid_month(month):
            if not isinstance(month, str) or not re.fullmatch(r"\d{4}-\d{2}", month):
                raise ValueError("month must be in YYYY-MM format")
            try:
                parsed = date.fromisoformat(month + "-01")
            except ValueError as exc:
                raise ValueError("month must be a valid month in YYYY-MM format") from exc
            if parsed.strftime("%Y-%m") != month:
                raise ValueError("month must be a valid month in YYYY-MM format")
            return month

        @staticmethod
        def months(start, end):
            year, month = map(int, start.split("-"))
            end_year, end_month = map(int, end.split("-"))
            result = []
            while (year, month) <= (end_year, end_month):
                result.append(f"{year:04d}-{month:02d}")
                month += 1
                if month == 13:
                    year += 1
                    month = 1
            return result

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)
            try:
                if path == "/api/expenses":
                    return self.list_expenses(query)
                if path.startswith("/api/expenses/"):
                    identifier = self.resource_id(path)
                    expense = next((item for item in database.expenses() if item.id == identifier), None)
                    if expense is None:
                        return self.send_json(404, {"error": "expense not found"})
                    return self.send_json(200, expense.to_dict())
                if path == "/api/budgets":
                    with database.connect() as db:
                        budgets = [dict(row) for row in db.execute(
                            "SELECT category, amount_cents FROM budgets ORDER BY category"
                        )]
                    return self.send_json(200, budgets)
                if path == "/api/summary":
                    return self.summary(query)
                if path == "/api/series":
                    return self.series(query)
                if path == "/" or path.startswith("/static/"):
                    return self.static_file(path)
                return self.send_json(404, {"error": "not found"})
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                return self.send_json(400, {"error": str(exc)})

        def list_expenses(self, query):
            month = query.get("month", [None])[0]
            if month is not None:
                self.valid_month(month)
            start = query.get("from", [None])[0]
            end = query.get("to", [None])[0]
            if start is not None:
                start = validate_date(start)
            if end is not None:
                end = validate_date(end)
            if start is not None and end is not None and start > end:
                raise ValueError("from date must not be after to date")
            category = query.get("category", [None])[0]
            search = query.get("search", [""])[0].casefold()
            values = database.expenses()
            values = [item for item in values
                      if (month is None or item.date.startswith(month))
                      and (category is None or item.category.casefold() == category.casefold())
                      and search in item.description.casefold()
                      and (start is None or item.date >= start)
                      and (end is None or item.date <= end)]
            sort = query.get("sort", ["date"])[0]
            if sort not in ("date", "amount"):
                raise ValueError("sort must be date or amount")
            key = "date" if sort == "date" else "amount_cents"
            values.sort(key=lambda item: (getattr(item, key), item.id))
            return self.send_json(200, [item.to_dict() for item in values])

        def summary(self, query):
            month = self.valid_month(query.get("month", [""])[0])
            grouped = {}
            for item in database.expenses():
                if item.date.startswith(month):
                    grouped[item.category] = grouped.get(item.category, 0) + item.amount_cents
            with database.connect() as db:
                budgets = {row["category"]: row["amount_cents"] for row in db.execute("SELECT * FROM budgets")}
            categories = {}
            for category in set(grouped) | set(budgets):
                spent = grouped.get(category, 0)
                budget = budgets.get(category)
                categories[category] = {
                    "spent_cents": spent,
                    "budget_cents": budget,
                    "remaining_cents": budget - spent if budget is not None else None,
                    "overspent_cents": max(0, spent - budget) if budget is not None else 0,
                }
            return self.send_json(200, {
                "month": month, "total_cents": sum(grouped.values()), "categories": categories
            })

        def series(self, query):
            start = self.valid_month(query.get("from", [""])[0])
            end = self.valid_month(query.get("to", [""])[0])
            if start > end:
                raise ValueError("from month must not be after to month")
            totals = {}
            for item in database.expenses():
                month = item.date[:7]
                if start <= month <= end:
                    totals[month] = totals.get(month, 0) + item.amount_cents
            return self.send_json(200, [
                {"month": month, "total_cents": totals.get(month, 0)}
                for month in self.months(start, end)
            ])

        def static_file(self, path):
            root = Path(__file__).parent / "static"
            filename = "index.html" if path == "/" else unquote(path.rsplit("/", 1)[-1])
            if filename not in {"index.html", "app.js", "styles.css"}:
                return self.send_json(404, {"error": "not found"})
            file_path = root / filename
            content = file_path.read_bytes()
            content_type = {
                ".html": "text/html", ".js": "text/javascript", ".css": "text/css"
            }[file_path.suffix]
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_POST(self):
            path = urlparse(self.path).path
            try:
                data = self.body()
                if path == "/api/expenses":
                    return self.store_expense(data)
                if path == "/api/budgets":
                    category, cents = self.budget_fields(data)
                    category = database.set_budget(category, cents)
                    return self.send_json(201, {"category": category, "amount_cents": cents})
                return self.send_json(404, {"error": "not found"})
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                return self.send_json(400, {"error": str(exc)})

        @staticmethod
        def budget_fields(data):
            category = data.get("category")
            if not isinstance(category, str) or not category.strip():
                raise ValueError("category must not be empty")
            if "amount" in data:
                cents = validate_amount(data["amount"])
            else:
                value = data.get("amount_cents")
                if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                    raise ValueError("amount_cents must be a positive integer")
                cents = value
            return category.strip(), cents

        def store_expense(self, data, identifier=None):
            if "amount" in data:
                cents = validate_amount(data["amount"])
            else:
                value = data.get("amount_cents")
                if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                    raise ValueError("amount_cents must be a positive integer")
                cents = value
            category = data.get("category")
            description = data.get("description", "")
            if not isinstance(category, str) or not category.strip():
                raise ValueError("category must not be empty")
            if not isinstance(description, str):
                raise ValueError("description must be text")
            item = Expense(identifier or 0, cents, category.strip(), description,
                           validate_date(data.get("date", date.today().isoformat())))
            result = database.save_expense(item, identifier)
            return self.send_json(201 if identifier is None else 200, result.to_dict())

        def do_PUT(self):
            path = urlparse(self.path).path
            try:
                if path.startswith("/api/expenses/"):
                    identifier = self.resource_id(path)
                    if not any(item.id == identifier for item in database.expenses()):
                        return self.send_json(404, {"error": "expense not found"})
                    return self.store_expense(self.body(), identifier)
                if path.startswith("/api/budgets/"):
                    data = self.body()
                    category, cents = self.budget_fields({**data, "category": unquote(path.rsplit("/", 1)[1])})
                    category = database.set_budget(category, cents)
                    return self.send_json(200, {"category": category, "amount_cents": cents})
                return self.send_json(404, {"error": "not found"})
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                return self.send_json(400, {"error": str(exc)})

        def do_DELETE(self):
            path = urlparse(self.path).path
            try:
                with database.connect() as db:
                    if path.startswith("/api/expenses/"):
                        identifier = self.resource_id(path)
                        cursor = db.execute("DELETE FROM expenses WHERE id=?", (identifier,))
                    elif path.startswith("/api/budgets/"):
                        category = unquote(path.rsplit("/", 1)[1])
                        cursor = db.execute("DELETE FROM budgets WHERE category=?", (category,))
                    else:
                        return self.send_json(404, {"error": "not found"})
                    if cursor.rowcount == 0:
                        return self.send_json(404, {"error": "resource not found"})
                    return self.send_json(200, {"deleted": True})
            except (ValueError, TypeError) as exc:
                return self.send_json(400, {"error": str(exc)})

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="expenses.sqlite3")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(Database(args.db)))
    print(f"Listening on http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
