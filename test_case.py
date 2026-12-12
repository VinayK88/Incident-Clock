import json
import unittest

from case_study import ROOT, evaluate_fixture


class CaseTest(unittest.TestCase):
    def test_decision(self):
        policy = json.loads((ROOT / "case.json").read_text())
        result = evaluate_fixture(policy)
        rows = result["evidence"]
        self.assertEqual(result["metrics"]["P1 p90 min"], 12)
        self.assertEqual(rows[0]["incident"], "SOC-43")
        self.assertEqual(rows[0]["overdue_min"], 10)
        self.assertEqual(rows[1]["minutes_left"], 5)
