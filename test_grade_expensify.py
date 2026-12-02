# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
import json
import os
import unittest

import grade_expensify as g

HERE = os.path.dirname(os.path.abspath(__file__))
COUNTS = os.path.join(HERE, "results", "expensify-counts-2026-12-02.json")
RESULTS = os.path.join(HERE, "results", "expensify-results.json")


class TestPreregMedian(unittest.TestCase):
    def test_smallest_k_reaching_half(self):
        # n = 10, half = 5: count(<=3) = 4 < 5, count(<=4) = 5 >= 5 -> median 4
        self.assertEqual(g.prereg_median({3: 4, 4: 5, 5: 9}, 10), 4)

    def test_needs_previous_key(self):
        self.assertIsNone(g.prereg_median({4: 5, 5: 9}, 10))      # k-1 unknown
        self.assertIsNone(g.prereg_median({2: 1, 4: 5}, 10))      # gap before k

    def test_above_known_range(self):
        self.assertIsNone(g.prereg_median({3: 1, 4: 2}, 10))

    def test_real_cdfs(self):
        # P0: n/2 = 1753.5; 1751 at k=17 is just below, 1889 at k=18 reaches it
        self.assertEqual(g.prereg_median({16: 1615, 17: 1751, 18: 1889, 20: 2094}, 3507), 18)
        # P1: n/2 = 775.5; 751 at k=22, 785 at k=23
        self.assertEqual(g.prereg_median({20: 672, 22: 751, 23: 785, 25: 861}, 1551), 23)


class TestGrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(COUNTS, encoding="utf-8") as f:
            cls.data = json.load(f)
        cls.res = g.grade(cls.data)
        cls.h = cls.res["hypotheses"]

    def test_queries_complete(self):
        for k, v in self.data["graded"].items():
            self.assertIsInstance(v["n"], int, k)
            self.assertTrue(v["q"], k)

    def test_x1(self):
        x1 = self.h["X1_attempt_flood"]
        self.assertEqual((x1["median_P0"], x1["median_P1"]), (18, 23))
        self.assertEqual(x1["ratio"], round(23 / 18, 4))
        self.assertEqual(x1["verdict"], "FAIL")

    def test_x2(self):
        x2 = self.h["X2_fewer_completed"]
        self.assertAlmostEqual(x2["drop_pp"], 100 * (3463 / 3507 - 1522 / 1551), places=2)
        self.assertEqual((x2["share_P0_pct"], x2["share_P1_pct"]), (98.7, 98.1))
        self.assertEqual(x2["verdict"], "FAIL")

    def test_x3(self):
        x3 = self.h["X3_insourcing"]
        self.assertEqual(x3["recent_share_pct"], 97.5)
        self.assertEqual(x3["base_share_pct"], 6.8)
        self.assertEqual((x3["recent_condition"], x3["base_condition"], x3["verdict"]),
                         ("PASS", "FAIL", "FAIL"))

    def test_series(self):
        s = self.res["exploratory_series"]
        self.assertEqual([s[k]["opened_to_outsiders_pct"] for k in s],
                         [33.6, 23.8, 26.9, 26.7, 30.7, 18.9, 2.3])
        self.assertEqual(s["2026-09..11"]["melvin_on_external_pct"], 94.5)
        self.assertEqual(s["2026-05..08"]["melvin_on_external_pct"], 90.8)
        self.assertEqual(s["2026-01..04"]["melvin_on_external_pct"], 59.6)
        self.assertEqual(s["2025H2"]["melvin_on_external_pct"], 8.6)
        self.assertEqual(s["2024H1"]["opened_to_outsiders_per_month"], 160.17)
        self.assertEqual(s["2026-09..11"]["opened_to_outsiders_per_month"], 7.67)
        self.assertEqual(s["2026-09..11"]["melvin_merged_prs_per_month"], 269.67)
        c = self.res["exploratory_checks"]
        self.assertEqual(c["2026_09_opened_to_outsiders_pct"], 1.7)
        self.assertEqual(c["2024_opened_to_outsiders_pct"], 29.1)

    def test_halves_add_up(self):
        s, c = self.data["series"], self.data["checks"]["2024"]
        self.assertEqual(s["2024H1"]["external"] + s["2024H2"]["external"], c["external_from_halves"])
        self.assertEqual(s["2024H1"]["help_wanted"] + s["2024H2"]["help_wanted"], self.data["graded"]["hw_2024"]["n"])
        self.assertEqual(s["2025H2"]["help_wanted"] + s["2026-01..04"]["help_wanted"] + s["2026-05..08"]["help_wanted"],
                         self.data["graded"]["n_P1"]["n"])

    def test_shipped_results_match(self):
        """Every number in results/expensify-results.json equals the grader's (to 0.051)."""
        with open(RESULTS, encoding="utf-8") as f:
            shipped = json.load(f)

        def walk(a, b, path):
            if isinstance(a, dict):
                self.assertEqual(sorted(a), sorted(b), path)
                for k in a:
                    walk(a[k], b[k], path + "/" + k)
            elif isinstance(a, bool) or not isinstance(a, (int, float)):
                self.assertEqual(a, b, path)
            else:
                self.assertLessEqual(abs(a - b), 0.051, path)

        walk(self.res, shipped, "")


if __name__ == "__main__":
    unittest.main()
