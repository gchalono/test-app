import tempfile
import unittest
from pathlib import Path

from expense_tracker.service import ExpenseService, ValidationError, ExpenseNotFoundError
from expense_tracker.storage import JSONStorage


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.service = ExpenseService(JSONStorage(Path(self.directory.name) / "data.json"))

    def tearDown(self):
        self.directory.cleanup()

    def test_add_list_filter_delete(self):
        first = self.service.add("12.5", "food", "lunch", "2024-03-02")
        self.service.add(5, "Travel", "", "2024-03-03")
        self.assertEqual(first.id, 1)
        self.assertEqual(len(self.service.list()), 2)
        self.assertEqual([e.category for e in self.service.list("FOOD")], ["food"])
        self.service.delete(first.id)
        self.assertEqual(len(self.service.list()), 1)
        with self.assertRaises(ExpenseNotFoundError):
            self.service.delete(first.id)

    def test_summary(self):
        self.service.add(10, "food", "", "2024-03-02")
        self.service.add(2.5, "food", "", "2024-03-03")
        self.service.add(7, "rent", "", "2024-04-01")
        total, categories = self.service.summary("2024-03")
        self.assertEqual(total, 12.5)
        self.assertEqual(categories, {"food": 12.5})

    def test_validation(self):
        for amount in (0, -1, "abc"):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                self.service.add(amount, "food")
        for category, day in (("", None), ("food", "2024-02-30")):
            with self.subTest(category=category, day=day), self.assertRaises(ValidationError):
                self.service.add(1, category, expense_date=day)
        with self.assertRaises(ValidationError):
            self.service.summary("2024-13")
