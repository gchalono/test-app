import contextlib
import json
import io
import tempfile
import unittest
from pathlib import Path

from expense_tracker.cli import main


class CLITests(unittest.TestCase):
    def run_cli(self, args):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = main(args)
        return code, output.getvalue(), errors.getvalue()

    def test_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "data.json")
            self.assertEqual(self.run_cli(["--file", path, "add", "4", "food", "lunch", "--date", "2024-01-01"])[0], 0)
            code, output, _ = self.run_cli(["--file", path, "list", "--category", "food"])
            self.assertEqual(code, 0)
            self.assertIn("lunch", output)
            self.assertEqual(self.run_cli(["--file", path, "summary", "2024-01"])[0], 0)
            self.assertEqual(self.run_cli(["--file", path, "delete", "1"])[0], 0)

    def test_summary_shows_spending_and_budget_only_categories(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "data.json")
            self.run_cli(["--file", path, "add", "8.25", "Food", "", "--date", "2024-01-01"])
            self.run_cli(["--file", path, "budget", "set", "food", "10"])
            self.run_cli(["--file", path, "budget", "set", "Rent", "500"])
            code, output, _ = self.run_cli(["--file", path, "summary", "2024-01"])
            self.assertEqual(code, 0)
            self.assertIn("Food: spent 8.25, budget 10.00, remaining 1.75", output)
            self.assertIn("Rent: spent 0.00, budget 500.00, remaining 500.00", output)

    def test_csv_round_trip_and_line_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            data = str(Path(directory) / "data.json")
            csv_path = Path(directory) / "expenses.csv"
            code, _, _ = self.run_cli(["--file", data, "add", "12.50", "Food", 'a, "quoted"\nline', "--date", "2024-01-01"])
            self.assertEqual(code, 0)
            self.assertEqual(self.run_cli(["--file", data, "export", str(csv_path)])[0], 0)
            self.assertIn('"a, ""quoted""\nline"', csv_path.read_text())
            second = str(Path(directory) / "second.json")
            self.assertEqual(self.run_cli(["--file", second, "import", str(csv_path)])[0], 0)
            self.assertIn("1250", Path(second).read_text())
            csv_path.write_text("date,amount,category,description\n2024-01-01,bad,food,x\n2024-02-30,2,food,y\n")
            before = Path(second).read_text()
            code, _, error = self.run_cli(["--file", second, "import", str(csv_path)])
            self.assertNotEqual(code, 0)
            self.assertIn("line 2: amount must be a positive number with at most two decimal places", error)
            self.assertIn("line 3: date must be a valid date in YYYY-MM-DD format", error)
            self.assertEqual(Path(second).read_text(), before)

    def test_user_errors_and_corrupt_file_are_clean(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "data.json")
            code, _, error = self.run_cli(["--file", path, "add", "nope", "food"])
            self.assertNotEqual(code, 0)
            self.assertIn("Error:", error)
            Path(path).write_text("{", encoding="utf-8")
            code, _, error = self.run_cli(["--file", path, "list"])
            self.assertNotEqual(code, 0)
            self.assertIn("cannot read", error)
            self.assertNotIn("Traceback", error)
