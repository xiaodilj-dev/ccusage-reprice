import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run_report(data, *quotes, model="claude-fable-5-2"):
    return subprocess.run(
        [sys.executable, str(ROOT / "ccusage_reprice.py"), "-", "--model", model, *quotes],
        input=json.dumps(data), capture_output=True, text=True, check=False,
    )


class PriceTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))
        self.quote = ["--quote", "A", "1.8350", "9.1760", ".0459", "2.2940", "3.6710"]

    def test_sample_and_paired_difference(self):
        result = run_report(self.report, *self.quote, "--quote", "B", "3.059", "15.294", ".0765", "3.824", "6.118")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("A: USD 0.949720 to 1.046110", result.stdout)
        self.assertIn("B minus A: USD 0.633320 to 0.697510", result.stdout)
        self.assertIn("Excluded models: another-model", result.stdout)

    def test_opposite_ttl_prices_and_negative_difference(self):
        result = run_report(self.report, "--quote", "A", "0", "0", "0", "4", "2",
                            "--quote", "B", "0", "0", "0", "1", "3")
        self.assertIn("B minus A: USD -0.180000 to 0.100000", result.stdout)

    def test_all_writes_have_known_lifetime(self):
        for row in self.report["daily"]:
            for entry in row["modelBreakdowns"]:
                entry["cacheCreation1hTokens"] = entry["cacheCreationTokens"]
        result = run_report(self.report, *self.quote)
        self.assertIn("A: USD 1.046110\n", result.stdout)

    def test_uncategorized_and_absent_model(self):
        self.report["daily"][0]["totalTokens"] += 42
        self.assertIn("42 (excluded)", run_report(self.report, *self.quote).stdout)
        self.assertEqual(run_report(self.report, *self.quote, model="no-match").returncode, 2)

    def test_invalid_counts_and_partial_report(self):
        for bad in (-1, True, "100", 1.5, None):
            self.report["daily"][0]["modelBreakdowns"][0]["inputTokens"] = bad
            self.assertEqual(run_report(self.report, *self.quote).returncode, 2)
        self.report["daily"][0]["modelBreakdowns"] = []
        self.assertEqual(run_report(self.report, *self.quote).returncode, 2)

    def test_duplicates_and_invalid_prices(self):
        self.assertEqual(run_report(self.report, *self.quote, *self.quote).returncode, 2)
        self.assertEqual(run_report(self.report, "--quote", "A", "0", "NaN", "1", "1", "2").returncode, 2)
        self.report["daily"].append(self.report["daily"][0])
        self.assertEqual(run_report(self.report, *self.quote).returncode, 2)


if __name__ == "__main__":
    unittest.main()
