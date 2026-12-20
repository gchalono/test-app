import json
import tempfile
import unittest
from pathlib import Path

from expense_tracker.storage import JSONStorage, StorageError
from expense_tracker.models import Expense


class StorageTests(unittest.TestCase):
    def test_missing_and_empty_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "expenses.json"
            storage = JSONStorage(path)
            self.assertEqual(storage.load(), [])
            path.write_text("  ", encoding="utf-8")
            self.assertEqual(storage.load(), [])

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = JSONStorage(Path(directory) / "expenses.json")
            expenses = [Expense(1, 250, "food", "lunch", "2024-01-02")]
            storage.save(expenses)
            self.assertEqual(storage.load(), expenses)
            self.assertIsInstance(json.loads(storage.path.read_text()), dict)
            self.assertEqual(json.loads(storage.path.read_text())["expenses"][0]["amount_cents"], 250)

    def test_legacy_amount_outside_decimal_context_is_storage_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "expenses.json"
            path.write_text('[{"id": 1, "amount": 1e1000, "category": "food", "description": "", "date": "2024-01-01"}]', encoding="utf-8")
            with self.assertRaises(StorageError) as error:
                JSONStorage(path).load()
            self.assertIn("cannot read expense data", str(error.exception))

    def test_corrupt_or_invalid_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "expenses.json"
            for text in ("{", "{}", '[{"id": 1}]'):
                path.write_text(text, encoding="utf-8")
                with self.subTest(text=text), self.assertRaises(StorageError):
                    JSONStorage(path).load()
