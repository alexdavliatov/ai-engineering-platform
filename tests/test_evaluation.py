import json
import unittest

from evaluate import DATA, STRATEGIES, report


class PublishedResults(unittest.TestCase):
    def test_paired_results(self):
        rows = json.loads((DATA / "sample.json").read_text())
        self.assertEqual(len(rows), 24)
        cells = {(r["task"], r["model"], r["strategy"]) for r in rows}
        self.assertEqual(len(cells), len(rows))
        self.assertEqual({r["strategy"] for r in rows}, set(STRATEGIES))
        for r in rows:
            self.assertEqual(r["correct"], r["passed_cases"] == r["cases"])
            self.assertGreater(r["seconds"], 0)
        self.assertEqual(report(rows), (DATA / "sample.md").read_text())
