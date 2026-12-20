import contextlib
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
