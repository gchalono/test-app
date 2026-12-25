import unittest

from csvstats.stats import summarize


class SummarizeTests(unittest.TestCase):
    def test_numeric_and_text(self):
        summary = summarize([["1", "a"], ["2", "b"], ["", "a"]], ["n", "t"])
        self.assertEqual(summary["n"]["type"], "numeric")
        self.assertEqual(summary["n"]["count"], 2)
        self.assertEqual(summary["n"]["missing"], 1)
        self.assertEqual(summary["n"]["min"], 1)
        self.assertEqual(summary["n"]["max"], 2)
        self.assertEqual(summary["n"]["mean"], 1.5)
        self.assertEqual(summary["t"]["type"], "text")
        self.assertEqual(summary["t"]["distinct"], 2)
        self.assertEqual(summary["t"]["most_frequent"], "a")

    def test_header_only(self):
        summary = summarize([], ["a"])
        self.assertEqual(summary["a"]["type"], "text")
        self.assertEqual(summary["a"]["count"], 0)
        self.assertEqual(summary["a"]["missing"], 0)
        self.assertEqual(summary["a"]["distinct"], 0)
        self.assertIsNone(summary["a"]["most_frequent"])

    def test_text_tie_break_first_seen(self):
        summary = summarize([["x"], ["y"], ["y"], ["x"]], ["a"])
        self.assertEqual(summary["a"]["most_frequent"], "x")

    def test_all_missing_is_text(self):
        summary = summarize([[""], ["   "]], ["a"])
        self.assertEqual(summary["a"]["type"], "text")
        self.assertEqual(summary["a"]["count"], 0)
        self.assertEqual(summary["a"]["missing"], 2)
        self.assertEqual(summary["a"]["distinct"], 0)
        self.assertIsNone(summary["a"]["most_frequent"])
