import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from expense_tracker.cli import main
from expense_tracker.models import Expense, format_amount, validate_amount
from expense_tracker.service import ExpenseService, ImportValidationError
from expense_tracker.storage import JSONStorage, StorageError


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "data.json"
        self.storage = JSONStorage(self.path)
        self.service = ExpenseService(self.storage)

    def tearDown(self):
        self.temp.cleanup()

    def test_cents(self):
        self.assertEqual([validate_amount(x) for x in ("12", "12.5", "12.50")], [1200, 1250, 1250])
        self.assertEqual(format_amount(1250), "12.50")
        for value in ("1.001", "0", "NaN", "inf", "no"):
            with self.assertRaises(ValueError):
                validate_amount(value)

    def test_legacy_migration(self):
        self.path.write_text(json.dumps([{"id": 1, "amount": 0.1 + 0.2, "category": "food", "description": "", "date": "2024-01-01"}, {"id": 2, "amount": 19.99, "category": "x", "description": "", "date": "2024-01-01"}]))
        expenses = self.storage.load()
        self.assertEqual([e.amount_cents for e in expenses], [30, 1999])
        self.storage.save(expenses)
        self.assertEqual(json.loads(self.path.read_text())["expenses"][1]["amount_cents"], 1999)

    def test_categories_budgets_and_summary(self):
        self.service.add("10", "Food", expense_date="2024-01-01")
        self.service.add("2", "fOOD", expense_date="2024-01-02")
        self.assertEqual([e.category for e in self.service.list("FOOD")], ["Food", "Food"])
        self.service.set_budget("food", "15")
        self.assertEqual(self.service.budgets()["food"], ("Food", 1500))
        total, categories = self.service.summary("2024-01")
        self.assertEqual((total, categories), (1200, {"Food": 1200}))

    def test_budget_created_first_retains_category_spelling(self):
        self.service.set_budget("FOOD", "10")
        expense = self.service.add("1", "food", expense_date="2024-01-01")
        self.assertEqual(expense.category, "FOOD")
        self.assertEqual(self.service.budgets()["food"][0], "FOOD")
        self.assertEqual(self.service.summary("2024-01")[1], {"FOOD": 100})

    def test_csv_round_trip_and_errors(self):
        self.service.add("1.25", "Food", 'a, "quoted"\nline', "2024-01-01")
        path = Path(self.temp.name) / "out.csv"
        self.service.export_csv(path)
        with path.open(newline="", encoding="utf-8") as stream:
            reader = csv.reader(stream)
            self.assertEqual(next(reader), ["id", "date", "amount", "category", "description"])
            self.assertEqual(next(reader)[:3], ["1", "2024-01-01", "1.25"])
        other = ExpenseService(JSONStorage(Path(self.temp.name) / "other.json"))
        other.import_csv(path)
        self.assertEqual(other.list()[0].description, 'a, "quoted"\nline')
        path.write_text('id,date,amount,category,description\n,2024-01-01,1.001,x,ok\n,invalid,nope,,bad\n')
        with self.assertRaises(ImportValidationError) as caught:
            other.import_csv(path)
        self.assertEqual([line for line, _ in caught.exception.errors], [2, 3])
        self.assertEqual(len(other.list()), 1)

    def test_cli_budget_summary_and_import_errors(self):
        def invoke(args):
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                code = main(["--file", str(self.path), *args])
            return code, output.getvalue(), errors.getvalue()

        self.assertEqual(invoke(["budget", "set", "FOOD", "10"])[0], 0)
        code, output, _ = invoke(["summary", "2024-01"])
        self.assertEqual(code, 0)
        self.assertIn("FOOD: spent 0.00, budget 10.00, remaining 10.00", output)
        code, output, _ = invoke(["budget", "list"])
        self.assertEqual(code, 0)
        self.assertIn("FOOD: 10.00", output)
        self.assertEqual(invoke(["budget", "delete", "food"])[0], 0)

        csv_path = Path(self.temp.name) / "invalid.csv"
        csv_path.write_text("id,date,amount,category,description\n,2024-01-01,0,x,bad\n")
        code, _, error = invoke(["import", str(csv_path)])
        self.assertNotEqual(code, 0)
        self.assertIn("line 2:", error)
        self.assertIn("Error:", error)

    def test_atomic_failure_keeps_original(self):
        self.path.write_text("original")
        storage = self.storage
        with patch("expense_tracker.storage.os.replace", side_effect=OSError("simulated")):
            with self.assertRaises(StorageError):
                storage.save([Expense(1, 100, "food", "", "2024-01-01")])
        self.assertEqual(self.path.read_text(), "original")

    def test_mixed_format_is_clear(self):
        self.path.write_text(json.dumps({"expenses": [{"id": 1, "amount": 2, "amount_cents": 200, "category": "x", "description": "", "date": "2024-01-01"}], "budgets": {}}))
        with self.assertRaisesRegex(StorageError, "mixed or unknown"):
            self.storage.load()
