# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Tests for the frozen phase 3 grader, on synthetic data only (no outcome data exists yet)."""
import unittest

import grade_payments as g


def rows(period, month, cls, count, usd=None, melvin=None):
    return [{"period": period, "month": month, "number": 0, "class": cls,
             "outside_usd": usd, "melvin_pr": melvin, "note": ""} for _ in range(count)]


def synthetic():
    a = (rows("A", "2024-09", "IMPL", 12, 500) + rows("A", "2024-10", "REVONLY", 3, 250)
         + rows("A", "2024-11", "REPONLY", 2, 50) + rows("A", "2024-11", "NONE", 3))
    b = (rows("B", "2026-09", "IMPL", 2, 500, False) + rows("B", "2026-10", "REVONLY", 10, 175, True)
         + rows("B", "2026-10", "REVONLY", 2, 175, None) + rows("B", "2026-11", "REPONLY", 1, 50, False)
         + rows("B", "2026-11", "NONE", 5))
    return {"counts": {"A": {"label": 600, "phrase": 580}, "B": {"label": 450, "phrase": 400}},
            "sample": a + b}


class TestPositions(unittest.TestCase):
    def test_spread(self):
        self.assertEqual(g.sample_positions(25), [2, 4, 7, 9, 12, 14, 17, 19, 22, 24])
        self.assertEqual(g.sample_positions(100), [5, 15, 25, 35, 45, 55, 65, 75, 85, 95])

    def test_small_month_takes_all(self):
        self.assertEqual(g.sample_positions(7), [1, 2, 3, 4, 5, 6, 7])


class TestWilson(unittest.TestCase):
    def test_known_value(self):
        lo, hi = g.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, delta=0.001)
        self.assertAlmostEqual(hi, 0.7634, delta=0.001)

    def test_empty(self):
        self.assertIsNone(g.wilson(0, 0))


class TestGrade(unittest.TestCase):
    def setUp(self):
        self.res = g.grade(synthetic())
        self.h = self.res["hypotheses"]

    def test_counts(self):
        self.assertEqual(self.res["n_sampled"], {"A": 20, "B": 20})
        self.assertEqual(self.res["class_counts"]["B"]["REVONLY"], 12)

    def test_m1(self):
        m1 = self.h["M1_reviewer_shift"]
        self.assertEqual((m1["base_A"], m1["base_B"]), (15, 14))
        self.assertEqual(m1["rev_share_A"], 0.2)
        self.assertEqual(m1["rev_share_B"], 0.8571)
        self.assertEqual(m1["diff"], 0.6571)
        self.assertEqual(m1["verdict"], "PASS")

    def test_m2(self):
        m2 = self.h["M2_money_still_flows"]
        self.assertEqual(m2["ratio"], 0.75)
        self.assertEqual(m2["ratio_phrase"], 0.6897)
        self.assertEqual(m2["verdict"], "PASS")

    def test_m2_instrument_disagrees(self):
        data = synthetic()
        data["counts"]["B"]["phrase"] = 100   # 100/580 = 0.17 vs 0.75
        self.assertEqual(g.grade(data)["hypotheses"]["M2_money_still_flows"]["verdict"], "INCONCLUSIVE")

    def test_m2_fail(self):
        data = synthetic()
        data["counts"]["B"] = {"label": 120, "phrase": 110}   # 0.2 and 0.19
        self.assertEqual(g.grade(data)["hypotheses"]["M2_money_still_flows"]["verdict"], "FAIL")

    def test_m3(self):
        m3 = self.h["M3_paid_implementation_collapsed"]
        self.assertEqual(m3["impl_per_month_A"], 120.0)
        self.assertEqual(m3["impl_per_month_B"], 15.0)
        self.assertEqual(m3["ratio"], 0.125)
        self.assertEqual(m3["verdict"], "PASS")

    def test_m4(self):
        m4 = self.h["M4_agent_wrote_paid_fixes"]
        self.assertEqual((m4["n"], m4["melvin"]), (13, 10))
        self.assertEqual(m4["share"], 0.7692)
        self.assertEqual(m4["verdict"], "PASS")

    def test_m1_inconclusive_when_small(self):
        data = synthetic()
        data["sample"] = [r for r in data["sample"] if not (r["period"] == "B" and r["class"] == "REVONLY")]
        m1 = g.grade(data)["hypotheses"]["M1_reviewer_shift"]
        self.assertEqual(m1["base_B"], 2)
        self.assertEqual(m1["verdict"], "INCONCLUSIVE")

    def test_m1_fail_when_no_shift(self):
        data = synthetic()
        for r in data["sample"]:
            if r["period"] == "B" and r["class"] == "REVONLY":
                r["class"] = "IMPL"
        m1 = g.grade(data)["hypotheses"]["M1_reviewer_shift"]
        self.assertEqual(m1["rev_share_B"], 0.0)
        self.assertEqual(m1["verdict"], "FAIL")

    def test_descriptive(self):
        d = self.res["descriptive"]
        self.assertEqual(d["median_outside_usd_A"], 500)
        self.assertEqual(d["median_outside_usd_B"], 175)
        self.assertEqual(d["n_usd_A"], 17)
        self.assertEqual(d["by_month_B"]["2026-10"]["REVONLY"], 12)

    def test_unknown_class_rejected(self):
        data = synthetic()
        data["sample"][0]["class"] = "OTHER"
        with self.assertRaises(ValueError):
            g.grade(data)


if __name__ == "__main__":
    unittest.main()
