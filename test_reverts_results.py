# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Checks the shipped phase 4 results (ADDENDUM-4-2026-12-29.md).

1. Recomputes every rate, risk ratio, Wilson and Newcombe interval and verdict in
   results/reverts-results.json from its own counts, with the frozen grader's functions
   (grade_reverts.py), and checks the descriptive tables against the per-PR lists.
2. Checks the hand check (results/reverts-handcheck-2026-12-29.json) against the shipped
   per-PR lists: every revert match the grader made for an AGENT or HUMAN fix PR was checked,
   every missed revert is a fix PR the grader did not mark as reverted and comes from a revert
   PR the grader could not match, and the hand-corrected counts and their intervals are as
   reported.

The raw collection (5,018 PRs, over 3 MB) is larger than the 2 MB file limit of the lane
that commits to this repository. A re-collection of the same range, split into half-month
files, is committed with phase 5 (see PREREG-5-replication.md).
"""
import json
import os
import unittest

import grade_reverts as g

HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED = os.path.join(HERE, "results", "reverts-results.json")
HAND = os.path.join(HERE, "results", "reverts-handcheck-2026-12-29.json")
N_AGENT, N_HUMAN = 564, 1770


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def v1(ka, kh):
    lo, hi = g.newcombe(ka, N_AGENT, kh, N_HUMAN)
    rr = (ka / N_AGENT) / (kh / N_HUMAN)
    return rr, lo, hi


class TestShippedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = load(SHIPPED)

    def test_collection(self):
        self.assertTrue(self.res["complete"])
        self.assertEqual(self.res["gaps"], [])
        self.assertEqual(self.res["n_items"], 5018)
        self.assertEqual(self.res["prereg"], "PREREG-4-reverts.md")

    def test_verdicts(self):
        want = {"V1_agent_fixes_reverted_more": "PASS", "V2_parity_within_3_points": "FAIL",
                "V3_agent_regression_rate_higher": "FAIL", "V4_all_prs_reverted_more": "FAIL"}
        for name, verdict in want.items():
            self.assertEqual(self.res["hypotheses"][name]["verdict"], verdict, name)

    def test_statistics_recompute(self):
        for name, h in self.res["hypotheses"].items():
            ka, na, kh, nh = h["k_agent"], h["n_agent"], h["k_human"], h["n_human"]
            c = g.compare([{"group": "AGENT", "x": i < ka} for i in range(na)]
                          + [{"group": "HUMAN", "x": i < kh} for i in range(nh)], "x")
            for key in ("p_agent", "p_human", "rr", "diff", "diff_ci", "wilson_agent", "wilson_human",
                        "fisher_p_agent_greater"):
                self.assertEqual(c[key], h[key], f"{name}.{key}")
            if name.startswith("V2"):
                self.assertEqual(g.parity_verdict(c), h["verdict"], name)
            else:
                self.assertEqual(g.excess_verdict(c), h["verdict"], name)

    def test_tables_match_lists(self):
        fix = self.res["descriptive"]["groups"]["fix"]
        rev = self.res["reverted_targets"]
        for grp in ("AGENT", "HUMAN"):
            self.assertEqual(fix[grp]["reverted"], sum(1 for r in rev if r["fix"] and r["group"] == grp), grp)
            self.assertEqual(fix[grp]["regression_ref"],
                             sum(1 for r in self.res["regression_ref_targets"] if r["fix"] and r["group"] == grp), grp)
        self.assertEqual(fix["AGENT"]["n"], N_AGENT)
        self.assertEqual(fix["HUMAN"]["n"], N_HUMAN)
        log = self.res["revert_log"]
        self.assertEqual(self.res["descriptive"]["revert_prs"], len(log))
        self.assertEqual(self.res["descriptive"]["revert_prs_unmatched"], sum(1 for x in log if not x["targets"]))


class TestHandCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = load(SHIPPED)
        cls.hand = load(HAND)
        cls.rev = {r["number"]: r for r in cls.res["reverted_targets"]}

    def test_every_fix_match_was_checked(self):
        graded = {n: r["group"] for n, r in self.rev.items() if r["fix"] and r["group"] in ("AGENT", "HUMAN")}
        checked = {m["target"]: m["group"] for m in self.hand["r1_matches"]}
        self.assertEqual(checked, graded)
        for m in self.hand["r1_matches"]:
            self.assertEqual(sorted(m["revert"]), self.rev[m["target"]]["reverted_by"], m["target"])
            self.assertIn(m["verdict"], ("true", "partial", "false"))

    def test_missed_reverts_were_unmatched(self):
        unmatched = {x["revert"] for x in self.res["revert_log"] if not x["targets"]}
        for m in self.hand["r1_missed"]:
            self.assertNotIn(m["target"], self.rev, m["target"])
            self.assertIn(m["revert"], unmatched, m["revert"])
        self.assertEqual({x["revert"] for x in self.hand["unmatched_reverts"]}, unmatched)

    def test_summary_tallies(self):
        s = self.hand["summary"]
        verdicts = [m["verdict"] for m in self.hand["r1_matches"]]
        self.assertEqual(len(verdicts), s["r1_fix_matches_checked"])
        self.assertEqual(verdicts.count("true"), s["r1_true"])
        self.assertEqual(verdicts.count("partial"), s["r1_partial"])
        self.assertEqual(verdicts.count("false"), s["r1_false"])
        self.assertEqual(len(self.hand["r1_missed"]), s["r1_missed_in_unmatched_reverts"])
        r2 = [m["verdict"] for m in self.hand["r2_sample"]]
        self.assertEqual(r2.count("true"), s["r2_sample_true"])
        self.assertEqual(r2.count("false"), s["r2_sample_false"])

    def corrected(self, group, drop_partial=False):
        frozen = sum(1 for m in self.hand["r1_matches"] if m["group"] == group)
        false = sum(1 for m in self.hand["r1_matches"] if m["group"] == group and m["verdict"] == "false")
        partial = sum(1 for m in self.hand["r1_matches"]
                      if m["group"] == group and m["verdict"] == "partial"
                      and m["target"] in (93317, 103900))
        missed = sum(1 for m in self.hand["r1_missed"] if m["group"] == group)
        return frozen - false + missed - (partial if drop_partial else 0)

    def test_corrected_counts(self):
        s = self.hand["summary"]
        self.assertEqual(self.corrected("AGENT"), s["corrected_v1"]["k_agent"])
        self.assertEqual(self.corrected("HUMAN"), s["corrected_v1"]["k_human"])
        self.assertEqual(self.corrected("AGENT", True), s["strict_v1"]["k_agent"])
        self.assertEqual(self.corrected("HUMAN", True), s["strict_v1"]["k_human"])
        self.assertEqual((s["frozen_v1"]["k_agent"], s["frozen_v1"]["k_human"]), (18, 31))
        self.assertEqual((s["corrected_v1"]["k_agent"], s["corrected_v1"]["k_human"]), (20, 35))

    def test_v1_under_each_count(self):
        # frozen counts: PASS, lower end about +0.0007
        rr, lo, hi = v1(18, 31)
        self.assertGreaterEqual(rr, 1.5)
        self.assertAlmostEqual(lo, 0.0007, delta=0.0001)
        # only the false match removed: lower end below zero (FAIL)
        rr, lo, hi = v1(17, 31)
        self.assertAlmostEqual(lo, -0.0007, delta=0.0001)
        self.assertLess(lo, 0)
        # hand-corrected: PASS, lower end about +0.00115
        rr, lo, hi = v1(20, 35)
        self.assertAlmostEqual(rr, 1.7933, delta=0.0005)
        self.assertAlmostEqual(lo, 0.00115, delta=0.0001)
        self.assertGreater(lo, 0)
        self.assertGreater(hi, g.PARITY_BAND)   # V2 still FAIL
        # hand-corrected with one agent revert fewer: FAIL
        rr, lo, hi = v1(19, 35)
        self.assertLess(lo, 0)
        # strict (two non-failure human reverts dropped): PASS
        rr, lo, hi = v1(20, 33)
        self.assertAlmostEqual(rr, 1.9020, delta=0.0005)
        self.assertGreater(lo, 0)

    def test_v4_corrected_still_below_bar(self):
        h = self.res["hypotheses"]["V4_all_prs_reverted_more"]
        ka = h["k_agent"] - 1 + 3
        kh = h["k_human"] + 4
        self.assertLess((ka / h["n_agent"]) / (kh / h["n_human"]), g.RR_BAR)


if __name__ == "__main__":
    unittest.main()
