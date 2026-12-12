import unittest
from pathlib import Path

from incident_clock import analyze, instant, load


class TestReport(unittest.TestCase):
    def setUp(self):
        self.rows = load(Path(__file__).with_name("sample.csv"))
        self.now = instant("2026-12-01T12:00Z")

    def test_sample(self):
        out = analyze(self.rows, self.now)
        self.assertEqual(len(out["findings"]), 2)
        self.assertEqual(out["by_severity"]["P1"]["p90_min"], 15)
        self.assertEqual(out["findings"][0]["incident"], "I2")
        self.assertEqual(out["by_severity"]["P2"]["open"], 1)

    def test_invalid_export(self):
        rows = self.rows
        rows[0]["acknowledged"] = "2026-11-30T00:00Z"
        with self.assertRaises(ValueError):
            analyze(rows, self.now)

    def test_offset_equivalence(self):
        other = instant("2026-12-01T07:00-05:00")
        self.assertEqual(analyze(self.rows, self.now), analyze(self.rows, other))

    def test_clean_case(self):
        self.assertEqual(analyze([self.rows[0]], self.now)["findings"], [])
