import json
import unittest
from itertools import product
from pathlib import Path

from screen import evaluate

HERE = Path(__file__).resolve().parent


class ScreeningTest(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((HERE / "fictional_solar.json").read_text())

    def test_fixture(self):
        result = evaluate(self.case)
        self.assertEqual(result["unknowns"], ["electrical_capacity", "land"])
        self.assertEqual(result["result"], "insufficient_evidence")

    def test_two_gate_reference_truth_table(self):
        variants = ("unknown", "contradicted", "satisfied")
        reference = [
            "insufficient_evidence", "blocked", "insufficient_evidence",
            "blocked", "blocked", "blocked",
            "insufficient_evidence", "blocked", "screen_passed",
        ]
        for (land, capacity), expected in zip(product(variants, repeat=2), reference):
            self.case["evidence"][2]["state"] = land
            self.case["evidence"][5]["state"] = capacity
            result = evaluate(self.case)
            self.assertEqual(result["result"], expected)
            self.assertEqual(len(result["blockers"]), (land, capacity).count("contradicted"))
            self.assertEqual(len(result["unknowns"]), (land, capacity).count("unknown"))

    def test_stale_proposed_wrong_territory_or_wrong_project(self):
        row = self.case["evidence"][1]
        for field, value in [("through", "2026-11-27"), ("basis", "proposed"),
                             ("territory", "B"), ("project", "another project")]:
            self.case["evidence"][1] = dict(row, **{field: value})
            self.assertIn("planning", evaluate(self.case)["unknowns"])

    def test_conflicting_evidence(self):
        original = self.case["evidence"][1]
        self.case["evidence"].append(dict(original, source="fixture:second", state="contradicted"))
        result = evaluate(self.case)["ledger"]["planning"]
        self.assertEqual(result["state"], "unknown")
        self.assertTrue(result["conflict"])
        self.assertEqual(len(result["sources"]), 2)

    def test_positive_appraisal_cannot_clear_unknowns(self):
        result = evaluate(self.case)
        self.assertEqual(result["scenario_pv_gbp"]["delta"], "10.00")
        self.assertEqual(result["result"], "insufficient_evidence")
        self.case["annual_flows"][1]["option"] = None
        self.assertIsNone(evaluate(self.case)["scenario_pv_gbp"]["delta"])
        self.case["annual_flows"][1]["unit"] = "GBP nominal"
        with self.assertRaisesRegex(ValueError, "price basis"):
            evaluate(self.case)

    def test_nearby_feature_alone(self):
        self.case["evidence"] = self.case["evidence"][:1]
        self.assertEqual(len(evaluate(self.case)["unknowns"]), 5)

    def test_mislabelled_source_or_scope(self):
        self.case["evidence"][1]["gate"] = "land"
        with self.assertRaises(ValueError):
            evaluate(self.case)
        self.case["scope"] = "live asset"
        with self.assertRaisesRegex(ValueError, "fictional"):
            evaluate(self.case)


if __name__ == "__main__":
    unittest.main()
