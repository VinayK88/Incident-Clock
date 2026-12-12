import unittest
import json
from pathlib import Path

import analysis_engine as engine
from benchmark import report, run
from studio import NOW


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run(dict(as_of=NOW.isoformat(), **engine.demo()))

    def test_published_results(self):
        fixture = Path(__file__).with_name("metrics.json")
        self.assertEqual(self.result["metrics"], json.loads(fixture.read_text()))

    def test_report_escaping(self):
        page = report({"metrics": {}, "evidence": [{"test": "<svg onload=bad>"}]}, "Demo")
        self.assertNotIn("<svg onload", page)

    def test_complete(self):
        self.assertEqual(engine.restricted_mean([(2, False), (6, False)], 5), 3.5)

    def test_tail_unknown(self):
        self.assertIsNone(engine.restricted_mean([(1, True)], 2))

    def test_censored_at_horizon(self):
        self.assertEqual(engine.restricted_mean([(1, True)], 1), 1)

    def test_tied(self):
        self.assertAlmostEqual(engine.restricted_mean([(1, True), (1, False), (3, False)], 3), 1+4/3)
