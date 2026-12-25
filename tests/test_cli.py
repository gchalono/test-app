import json
import os
import subprocess
import sys
import tempfile
import unittest


class CLITests(unittest.TestCase):
    def run_cli(self, content=None, *args, filename="data.csv"):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, filename)
            if content is not None:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(content)
            proc = subprocess.run(
                [sys.executable, "-m", "csvstats", *args, path],
                capture_output=True,
                text=True,
            )
            return proc

    def test_numeric_and_text(self):
        proc = self.run_cli("n,t\n1,a\n2,b\n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Column: n", proc.stdout)
        self.assertIn("type: numeric", proc.stdout)
        self.assertIn("Column: t", proc.stdout)
        self.assertIn("type: text", proc.stdout)

    def test_missing_values(self):
        proc = self.run_cli("n,t\n1, a \n ,b\n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("missing: 1", proc.stdout)

    def test_text_tie_break_first_seen(self):
        proc = self.run_cli("t\nx\ny\ny\nx\n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("most_frequent: x", proc.stdout)

    def test_columns(self):
        proc = self.run_cli("a,b\n1,x\n", "--columns", "b")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Column: b", proc.stdout)
        self.assertNotIn("Column: a", proc.stdout)

    def test_unknown_column(self):
        proc = self.run_cli("a,b\n1,x\n", "--columns", "c")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown column c", proc.stderr)

    def test_json(self):
        proc = self.run_cli("a\n1\n", "--json")
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["a"]["count"], 1)
        self.assertEqual(data["a"]["type"], "numeric")

    def test_quoted_fields(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "quoted.csv")
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write('a,b\n')
                f.write('1,"hello, world"\n')
                f.write('2,"hello\nworld"\n')
            proc = subprocess.run([sys.executable, "-m", "csvstats", path], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0)
            self.assertIn("hello, world", proc.stdout)
            self.assertIn("hello", proc.stdout)
            self.assertIn("world", proc.stdout)

    def test_missing_file(self):
        proc = self.run_cli(None, filename="missing.csv")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("file not found", proc.stderr)

    def test_no_header(self):
        proc = self.run_cli("", filename="empty.csv")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no header row", proc.stderr)

    def test_header_only(self):
        proc = self.run_cli("a,b\n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("count: 0", proc.stdout)
        self.assertIn("missing: 0", proc.stdout)

    def test_all_missing_column_is_text(self):
        proc = self.run_cli("a\n\n   \n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("type: text", proc.stdout)
        self.assertIn("count: 0", proc.stdout)
