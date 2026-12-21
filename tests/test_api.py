import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from expense_tracker.database import Database
from expense_tracker.web import make_handler


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database_path = self.temp.name + "/db.sqlite"
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(Database(self.database_path))
        )
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.base = "http://127.0.0.1:" + str(self.server.server_port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def request(self, path, data=None, method=None):
        raw = json.dumps(data).encode() if data is not None else None
        request = Request(
            self.base + path,
            data=raw,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def test_expense_crud_validation_and_missing_ids(self):
        status, created = self.request("/api/expenses", {
            "amount": "12.50", "category": "Food", "description": "Lunch downtown",
            "date": "2024-05-02",
        })
        self.assertEqual(status, 201)
        identifier = created["id"]
        self.assertEqual(self.request(f"/api/expenses/{identifier}")[1]["amount_cents"], 1250)
        self.assertEqual(self.request("/api/expenses", {"amount": "-1", "category": "x"})[0], 400)
        self.assertEqual(self.request("/api/expenses/nope")[0], 400)
        self.assertEqual(self.request("/api/expenses/nope", method="DELETE")[0], 400)
        self.assertEqual(self.request("/api/expenses/nope", {}, "PUT")[0], 400)
        self.assertEqual(self.request("/api/expenses/999")[0], 404)
        self.assertEqual(self.request("/api/expenses/999", method="DELETE")[0], 404)
        self.assertEqual(self.request(f"/api/expenses/{identifier}", {
            "amount": "15", "category": "FOOD", "description": "Updated", "date": "2024-05-02",
        }, "PUT")[0], 200)
        self.assertEqual(self.request(f"/api/expenses/{identifier}")[1]["category"], "Food")
        self.assertEqual(self.request(f"/api/expenses/{identifier}", method="DELETE")[0], 200)

    def test_search_category_inclusive_range_and_sorting(self):
        rows = [
            ("10", "Food", "Lunch downtown", "2024-05-02"),
            ("3", "food", "Snack", "2024-05-01"),
            ("20", "Travel", "Lunch train", "2024-05-03"),
        ]
        for amount, category, description, day in rows:
            self.request("/api/expenses", {
                "amount": amount, "category": category, "description": description, "date": day,
            })
        result = self.request("/api/expenses?search=lunch&category=FOOD&month=2024-05")[1]
        self.assertEqual([item["description"] for item in result], ["Lunch downtown"])
        ranged = self.request("/api/expenses?from=2024-05-01&to=2024-05-02")[1]
        self.assertEqual({item["date"] for item in ranged}, {"2024-05-01", "2024-05-02"})
        by_date = self.request("/api/expenses?sort=date")[1]
        self.assertEqual([item["date"] for item in by_date], ["2024-05-01", "2024-05-02", "2024-05-03"])
        by_amount = self.request("/api/expenses?sort=amount")[1]
        self.assertEqual([item["amount_cents"] for item in by_amount], [300, 1000, 2000])
        self.assertEqual(self.request("/api/expenses?from=zzz&to=aaa")[0], 400)
        self.assertEqual(self.request("/api/expenses?from=2024-06-02&to=2024-06-01")[0], 400)

    def test_budget_crud_persistence_validation_and_summary(self):
        status, created = self.request("/api/budgets", {"category": "Food", "amount": "20"})
        self.assertEqual(status, 201)
        self.assertEqual(created["amount_cents"], 2000)
        self.assertEqual(self.request("/api/budgets", {"category": "FOOD", "amount": "25"})[0], 201)
        budgets = self.request("/api/budgets")[1]
        self.assertEqual(budgets, [{"category": "Food", "amount_cents": 2500}])
        self.assertEqual(self.request("/api/budgets", {"category": "", "amount": "10"})[0], 400)
        self.assertEqual(self.request("/api/budgets", {"category": "bad", "amount": "0"})[0], 400)
        self.assertEqual(self.request("/api/budgets/Food", {"amount": "30"}, "PUT")[1]["amount_cents"], 3000)
        self.assertEqual(self.request("/api/budgets")[1][0]["amount_cents"], 3000)
        self.assertEqual(Database(self.database_path).set_budget("Other", 400), "Other")
        self.assertEqual(len(self.request("/api/budgets")[1]), 2)
        self.request("/api/expenses", {"amount": "35", "category": "Food", "date": "2024-05-02"})
        summary = self.request("/api/summary?month=2024-05")[1]
        self.assertEqual(summary["total_cents"], 3500)
        self.assertEqual(summary["categories"]["Food"]["overspent_cents"], 500)
        self.assertEqual(self.request("/api/series?from=2024-05&to=2024-06")[1][0]["total_cents"], 3500)
        self.assertEqual(self.request("/api/budgets/Food", method="DELETE")[0], 200)
        self.assertEqual(self.request("/api/budgets/Food", method="DELETE")[0], 404)
