import json
import tempfile
import unittest
from pathlib import Path

from expense_tracker.service import ExpenseService, ValidationError, ExpenseNotFoundError
from expense_tracker.storage import JSONStorage
from expense_tracker.models import validate_amount, format_amount


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "data.json"
        self.service = ExpenseService(JSONStorage(self.path))

    def tearDown(self):
        self.directory.cleanup()

    def test_cents_validation_and_formatting(self):
        self.assertEqual([validate_amount(v) for v in ("12", "12.5", "12.50")], [1200, 1250, 1250])
        self.assertEqual(format_amount(1250), "12.50")
        for value in ("1.001", 0, -1, "abc", "NaN", "Infinity"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_amount(value)

    def test_add_list_filter_delete(self):
        first = self.service.add("12.5", "Food", "lunch", "2024-03-02")
        self.service.add(5, "Travel", "", "2024-03-03")
        self.assertEqual(first.amount_cents, 1250)
        self.assertEqual(len(self.service.list()), 2)
        self.assertEqual([e.category for e in self.service.list("food")], ["Food"])
        self.service.add(1, "FOOD", "snack", "2024-03-04")
        self.assertEqual(self.service.list()[2].category, "Food")
        self.service.delete(first.id)
        self.assertEqual(len(self.service.list()), 2)
        with self.assertRaises(ExpenseNotFoundError):
            self.service.delete(first.id)

    def test_summary_and_budget(self):
        self.service.add(10, "food", "", "2024-03-02")
        self.service.add(2.5, "FOOD", "", "2024-03-03")
        self.service.add(7, "rent", "", "2024-04-01")
        total, categories = self.service.summary("2024-03")
        self.assertEqual((total, categories), (1250, {"food": 1250}))
        self.service.set_budget("FOOD", "20")
        self.assertEqual(self.service.list_budgets(), {"food": 2000})
        self.assertEqual(json.loads(self.path.read_text())["budgets"], {"food": 2000})
        self.service.delete_budget("Food")
        self.assertEqual(self.service.list_budgets(), {})

    def test_validation(self):
        for amount in (0, -1, "abc", "1.001"):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                self.service.add(amount, "food")
        for category, day in (("", None), ("food", "2024-02-30")):
            with self.subTest(category=category, day=day), self.assertRaises(ValidationError):
                self.service.add(1, category, expense_date=day)
        with self.assertRaises(ValidationError):
            self.service.summary("2024-13")
