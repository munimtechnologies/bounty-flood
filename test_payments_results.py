# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Checks the shipped phase 3 verdicts against the frozen grader, run on the shipped sample.

The verdicts in results/payments-results-2026-12-03.json were computed by hand on the
collecting host (no Python there). This test recomputes them with grade_payments.py and
requires every verdict and count to match exactly and every share within 0.051, the same
tolerance used for phase 2 (test_grade_expensify.py).
"""
import json
import os
import unittest

import grade_payments as g

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "results", "payments-sample-2026-12-03.json")
SHIPPED = os.path.join(HERE, "results", "payments-results-2026-12-03.json")
TOL = 0.051


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class TestSampleIntegrity(unittest.TestCase):
    def setUp(self):
        self.data = load(SAMPLE)

    def test_sixty_rows_ten_per_month(self):
        rows = self.data["sample"]
        self.assertEqual(len(rows), 60)
        per_month = {}
        for r in rows:
            per_month[r["month"]] = per_month.get(r["month"], 0) + 1
        totals = self.data["queries"]["monthly_label_totals"]
        for month, n_month in totals.items():
            self.assertEqual(per_month[month], len(g.sample_positions(n_month)), month)

    def test_positions_follow_prereg_formula(self):
        totals = self.data["queries"]["monthly_label_totals"]
        for month, positions in self.data["queries"]["sample_positions"].items():
            self.assertEqual(positions, g.sample_positions(totals[month]), month)

    def test_numbers_unique_and_periods_consistent(self):
        rows = self.data["sample"]
        numbers = [r["number"] for r in rows]
        self.assertEqual(len(numbers), len(set(numbers)))
        for r in rows:
            self.assertIn(r["class"], g.CLASSES)
            self.assertEqual(r["period"], "A" if r["month"].startswith("2024") else "B")
            if r["period"] == "A":
                self.assertIsNone(r["melvin_pr"])
            elif r["class"] in ("IMPL", "REVONLY", "REPONLY"):
                self.assertIsNotNone(r["melvin_pr"], r["number"])

    def test_monthly_totals_sum_to_period_counts(self):
        totals = self.data["queries"]["monthly_label_totals"]
        counts = self.data["counts"]
        self.assertEqual(sum(v for k, v in totals.items() if k.startswith("2024")), counts["A"]["label"])
        self.assertEqual(sum(v for k, v in totals.items() if k.startswith("2026")), counts["B"]["label"])


class TestShippedVerdicts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = g.grade(load(SAMPLE))
        cls.shipped = load(SHIPPED)

    def test_class_counts_and_n(self):
        self.assertEqual(self.out["class_counts"], self.shipped["class_counts"])
        self.assertEqual(self.out["n_sampled"], self.shipped["n_sampled"])
        self.assertEqual(self.out["descriptive"]["by_month_A"], self.shipped["descriptive"]["by_month_A"])
        self.assertEqual(self.out["descriptive"]["by_month_B"], self.shipped["descriptive"]["by_month_B"])

    def test_verdicts(self):
        for name, h in self.shipped["hypotheses"].items():
            self.assertEqual(self.out["hypotheses"][name]["verdict"], h["verdict"], name)
        self.assertEqual(self.out["hypotheses"]["M1_reviewer_shift"]["verdict"], "PASS")
        self.assertEqual(self.out["hypotheses"]["M2_money_still_flows"]["verdict"], "INCONCLUSIVE")
        self.assertEqual(self.out["hypotheses"]["M3_paid_implementation_collapsed"]["verdict"], "FAIL")
        self.assertEqual(self.out["hypotheses"]["M4_agent_wrote_paid_fixes"]["verdict"], "FAIL")

    def test_numbers_within_tolerance(self):
        for name, h in self.shipped["hypotheses"].items():
            got = self.out["hypotheses"][name]
            for key, want in h.items():
                if key == "verdict":
                    continue
                self.assertIn(key, got, f"{name}.{key}")
                if isinstance(want, list):
                    for a, b in zip(got[key], want):
                        self.assertAlmostEqual(a, b, delta=TOL, msg=f"{name}.{key}")
                elif isinstance(want, (int, float)):
                    tol = TOL if abs(want) < 10 else TOL * abs(want)
                    self.assertAlmostEqual(got[key], want, delta=tol, msg=f"{name}.{key}")

    def test_descriptive(self):
        d = self.out["descriptive"]
        s = self.shipped["descriptive"]
        for key in ("median_outside_usd_A", "median_outside_usd_B", "n_usd_A", "n_usd_B"):
            self.assertEqual(d[key], s[key], key)

    def test_pr_author_type_tally(self):
        rows = load(SAMPLE)["sample"]
        tally = {}
        for r in rows:
            if r["period"] == "B" and r["class"] in ("IMPL", "REVONLY", "REPONLY"):
                tally[r["pr_author_type"]] = tally.get(r["pr_author_type"], 0) + 1
        want = dict(self.shipped["not_pre_registered"]["resolving_pr_author_type_B_paid_issues"])
        total = want.pop("total")
        self.assertEqual(tally, want)
        self.assertEqual(sum(tally.values()), total)
        melvin = sum(1 for r in rows if r["period"] == "B" and r["melvin_pr"] is True)
        self.assertEqual(melvin, tally["melvinbot"])


if __name__ == "__main__":
    unittest.main()
