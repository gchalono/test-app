import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
            self.assertEqual(json.loads(storage.path.read_text())["expenses"][0]["amount_cents"], 250)

    def test_legacy_migration_and_mixed_format_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text('[{"id":1,"amount":19.99,"category":"food","description":"","date":"2024-01-01"}]')
            storage = JSONStorage(path)
            self.assertEqual(storage.load()[0].amount_cents, 1999)
            storage.save(storage.load())
            self.assertIn("amount_cents", path.read_text())
            path.write_text('{"expenses":[{"id":1,"amount":2,"category":"x","description":"","date":"2024-01-01"}],"budgets":{}}')
            with self.assertRaisesRegex(StorageError, "mixed"):
                storage.load()

    def test_atomic_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text("original")
            storage = JSONStorage(path)
            with patch("expense_tracker.storage.json.dump", side_effect=OSError("simulated")):
                with self.assertRaises(StorageError):
                    storage.save([Expense(1, 100, "x", "", "2024-01-01")])
            self.assertEqual(path.read_text(), "original")

    def test_corrupt_or_invalid_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "expenses.json"
            for text in ("{", "{}", '[{"id": 1}]'):
                path.write_text(text, encoding="utf-8")
                with self.subTest(text=text), self.assertRaises(StorageError):
                    JSONStorage(path).load()
