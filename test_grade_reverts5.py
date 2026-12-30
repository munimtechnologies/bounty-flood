# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Tests for the frozen phase 5 grader and collector helpers, on synthetic data only."""
import json
import os
import shutil
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

import collect_reverts5 as c
import grade_reverts5 as g

FIXED = "### Fixed Issues\n$ https://github.com/Expensify/App/issues/1\nPROPOSAL: n/a\n"
UTC = timezone.utc


def pr(n, merged, title="Fix thing", body=FIXED, login="alice", user_type="User", app=None, head_ref=None):
    it = {"number": n, "title": title, "body": body, "login": login, "user_type": user_type,
          "app": app, "created_at": merged, "merged_at": merged}
    if head_ref is not None:
        it["head_ref"] = head_ref
    return it


def query(total, fetched=None, incomplete=False):
    return {"q": "synthetic", "total_count": total, "fetched": total if fetched is None else fetched,
            "incomplete_results": incomplete}


def nums(item):
    return set(g.revert_numbers(item))


def main_synthetic():
    t0 = "2027-01-10T12:00:00Z"
    rev_t = "2027-01-15T12:00:00Z"
    items = []
    items += [pr(1000 + i, t0, login="MelvinBot") for i in range(200)]
    items += [pr(2000 + i, t0) for i in range(400)]
    items[200 + 10]["title"] = "Unique human title"      # PR 2010
    items[200 + 11]["title"] = "Another unique title"    # PR 2011
    # agent reverts 1000..1004: branch name only
    for i in range(5):
        items.append(pr(5000 + i, rev_t, title=f"Revert: agent change {i}", body="", login="bob",
                        head_ref=f"revert-{1000 + i}-branch"))
    # agent reverts 1005..1009: one revert PR listing them under a 'Reverts these:' line
    items.append(pr(5005, rev_t, title="Revert five agent fixes", login="bob",
                    body="Reverts these:\r\n\r\n- #1005\r\n- #1006\r\n- #1007\r\n- #1008\r\n- #1009\r\n"))
    # agent reverts 1010..1019: body line (phase 4 rule); the first is a staging cherry-pick
    for i in range(10):
        title = '[CP Staging] Revert "x"' if i == 0 else 'Revert "x"'
        items.append(pr(5010 + i, rev_t, title=title, body=f"Reverts Expensify/App#{1010 + i}", login="bob"))
    # human reverts 2000..2009 by URL; 2010 by quoted title; 2011 by unquoted 'Revert:' title
    for i in range(10):
        items.append(pr(6000 + i, rev_t, title=f'Revert "x{i}"',
                        body=f"Reverts https://github.com/Expensify/App/pull/{2000 + i}", login="carol"))
    items.append(pr(6100, "2027-01-12T12:00:00Z", title='Revert "Unique human title"', body="", login="carol"))
    items.append(pr(6101, "2027-01-12T12:00:00Z", title="Revert: Another unique title", body="", login="carol"))
    # a revert of human 2012 that says agent PR 1020 is NOT being reverted
    items.append(pr(6200, rev_t, title='Revert "y"', login="carol",
                    body="Reverts #2012.\n\n- File.tsx: The revert wanted to restore it, but #1020 later "
                         "replaced that, and that PR is not being reverted."))
    # a revert 46 days later does not count
    items.append(pr(5200, "2027-02-25T12:00:00Z", title='Revert "x"', body="Reverts Expensify/App#1021"))
    # a [No QA] agent PR, reverted: counts in all PRs, not in fixes
    items.append(pr(1500, t0, title="[No QA] Update docs", login="MelvinBot"))
    items.append(pr(5300, "2027-01-11T12:00:00Z", title='Revert "[No QA] Update docs"',
                    body="Reverts Expensify/App#1500"))
    # regression references: one real, one negated, one from a [No QA] docs PR
    items.append(pr(7000, "2027-01-20T12:00:00Z", body=FIXED + "This fixes a regression caused by #1030\n"))
    items.append(pr(7001, "2027-01-20T12:00:00Z", body=FIXED + "This bug was not introduced by #1031\n"))
    items.append(pr(7002, "2027-01-20T12:00:00Z", title="[No QA] Docs updates for E/A#1032",
                    body="New feature introduced by #1032", login="MelvinBot"))
    # an agent re-land of reverted 1010, itself reverted
    items.append(pr(1600, "2027-01-20T12:00:00Z", title="Reapply agent change", login="MelvinBot",
                    body=FIXED + "Reapplies #1010 with a fix\n"))
    items.append(pr(5400, "2027-01-25T12:00:00Z", title='Revert "Reapply agent change"',
                    body="Reverts Expensify/App#1600"))
    # other bots and an agent-assisted human account
    items.append(pr(8000, t0, login="OSBotify"))
    items.append(pr(8001, t0, app="chatgpt-codex-connector"))
    # merged after the window
    items.append(pr(9000, "2027-03-05T12:00:00Z"))
    # prior window (phase 4 months): agent 300 fixes, 6 reverted; human 900 fixes, 9 reverted
    p0, prev = "2026-10-05T12:00:00Z", "2026-10-08T12:00:00Z"
    items += [pr(100000 + i, p0, login="MelvinBot") for i in range(300)]
    items += [pr(200000 + i, p0) for i in range(900)]
    for i in range(6):
        items.append(pr(300000 + i, prev, title="Revert it", body=f"Reverts Expensify/App#{100000 + i}"))
    for i in range(9):
        items.append(pr(400000 + i, prev, title="Revert it", body=f"Reverts Expensify/App#{200000 + i}"))
    return {"queries": [query(len(items))], "items": items}


def rate_synthetic(n_agent, k_agent, n_human, k_human):
    t0, tr = "2027-01-20T12:00:00Z", "2027-01-22T12:00:00Z"
    items = [pr(100000 + i, t0, login="MelvinBot") for i in range(n_agent)]
    items += [pr(200000 + i, t0) for i in range(n_human)]
    for i in range(k_agent):
        items.append(pr(300000 + i, tr, title="Revert it", body=f"Reverts Expensify/App#{100000 + i}"))
    for i in range(k_human):
        items.append(pr(400000 + i, tr, title="Revert it", body=f"Reverts Expensify/App#{200000 + i}"))
    return {"queries": [query(len(items))], "items": items}


class TestRevertRules(unittest.TestCase):
    def test_revert_and_reland(self):
        self.assertTrue(g.is_revert({"title": 'Revert "Fix x"'}))
        self.assertTrue(g.is_revert({"title": "[CP Staging] Revert #97005"}))
        self.assertFalse(g.is_revert({"title": 'Revert "Revert "Fix x""'}))
        self.assertTrue(g.is_reland({"title": 'Revert "Revert "Fix x""'}))
        self.assertFalse(g.is_revert({"title": "Unrevert the change"}))
        self.assertFalse(g.is_revert({"title": "Fix the thing"}))
        # branch rules
        self.assertTrue(g.is_revert({"title": "Undo report fields", "head_ref": "revert-100735-x"}))
        self.assertFalse(g.is_revert({"title": "Fix", "head_ref": "alice/revert-thing"}))
        self.assertTrue(g.is_reland({"title": "Bring back X", "head_ref": "revert-5000-revert-4000-x"}))
        self.assertFalse(g.is_revert({"title": "Bring back X", "head_ref": "revert-5000-revert-4000-x"}))

    def test_phase4_cases_still_hold(self):
        self.assertEqual(nums({"title": "Revert 97896 and 97521"}), {97896, 97521})
        self.assertEqual(nums({"title": "[CP Staging] Revert #97005"}), {97005})
        self.assertEqual(nums({"title": 'Revert "x"', "body": "Reverts Expensify/App#98422\r\n\r\nWe are testing"}),
                         {98422})
        self.assertEqual(nums({"title": 'Revert "x"',
                               "body": "This reverts [PR #96772](https://github.com/Expensify/App/pull/96772), which"}),
                         {96772})
        self.assertEqual(nums({"title": '[CP Staging] Revert "Fix landscape"',
                               "body": "Fixes issues\n$ https://github.com/Expensify/App/issues/99137\nsee #12345"}),
                         set())
        self.assertEqual(nums({"title": "Revert build 9.5.8-3"}), set())

    def test_negation(self):
        body = ("Reverts #104155, which added rules.\n\n"
                "- `File.tsx`: The revert wanted to restore the block, but #105575 later replaced that "
                "with the hook, and that PR is not being reverted.")
        self.assertEqual(nums({"title": 'Revert "x"', "body": body}), {104155})
        self.assertEqual(nums({"title": 'Revert "x"', "body": "This does not revert #105575"}), set())
        self.assertEqual(nums({"title": 'Revert "x"', "body": "Reverts #104155. #105575 isn't being reverted."}),
                         {104155})
        # a negation elsewhere in the sentence does not hide a real revert
        self.assertEqual(nums({"title": 'Revert "x"', "body": "We can't fix forward, so this reverts #104155"}),
                         {104155})

    def test_list_lines_under_a_revert_line(self):
        body = ("<!-- Explain what your change does -->\n\n"
                "Directly reverts the merge commits for the feature and three follow-ups, newest first:\n\n"
                "- https://github.com/Expensify/App/pull/103550\n"
                "- https://github.com/Expensify/App/pull/99833\n\n"
                "The blocker still reproduces.\n\n### Tests\n1. See https://github.com/Expensify/App/pull/12345\n")
        self.assertEqual(nums({"title": "Revert onboarding changes", "body": body}), {103550, 99833})
        found = g.revert_numbers({"title": "Revert x", "body": body})
        self.assertEqual(found[103550], {"list"})
        self.assertEqual(nums({"title": "Revert x", "body": "Reverts:\n- https://github.com/Expensify/App/pull/106097\n"
                                                         "- https://github.com/Expensify/App/pull/100590\n"}),
                         {106097, 100590})
        self.assertEqual(nums({"title": "Revert x", "body": "Related:\n- #100001\n"}), set())

    def test_branch_names(self):
        self.assertEqual(g.revert_numbers({"title": "Revert: Show report fields", "body": "",
                                           "head_ref": "revert/100735"}), {100735: {"branch"}})
        self.assertEqual(nums({"title": "Revert x", "head_ref": "krishna2323/revert-104155-expense-defaults"}),
                         {104155})
        self.assertEqual(nums({"title": "Revert x", "head_ref": "revert-107872-fix/107299"}), {107872})
        self.assertEqual(nums({"title": "Revert x", "head_ref": "@OlGierd03/Revert-BootSplash-Cover"}), set())

    def test_title_target(self):
        self.assertEqual(g.title_target('Revert "Unique human title"'), "Unique human title")
        self.assertEqual(g.title_target("Revert: Another unique title"), "Another unique title")
        self.assertEqual(g.title_target("[CP Staging] Revert: Another unique title"), "Another unique title")


class TestRegressionRules(unittest.TestCase):
    def rn(self, body, title="Fix"):
        return g.regression_numbers({"title": title, "body": body})

    def test_phase4_cases(self):
        self.assertEqual(self.rn("This fixes a regression from #100735"), {100735})
        self.assertEqual(self.rn("Caused by https://github.com/Expensify/App/pull/99001"), {99001})
        self.assertEqual(self.rn("Follow-up to #100735"), set())
        self.assertEqual(self.rn("Fixes two regressions from #97874"), {97874})

    def test_new_exclusions(self):
        self.assertEqual(self.rn("This bug was not introduced by #100584"), set())
        self.assertEqual(self.rn("New feature introduced by #106369", title="[No QA] Docs updates for E/A#106369"),
                         set())
        self.assertEqual(self.rn("Adds regression coverage for #103652"), set())


class TestGroupsAndFix(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(g.group_of({"login": "MelvinBot"}), "AGENT")
        self.assertEqual(g.group_of({"login": "OSBotify"}), "BOT")
        self.assertEqual(g.group_of({"login": "github-actions[bot]"}), "BOT")
        self.assertEqual(g.group_of({"login": "alice", "app": "chatgpt-codex-connector"}), "ASSIST")
        self.assertEqual(g.group_of({"login": "alice", "body": FIXED}), "HUMAN")

    def test_fix(self):
        self.assertTrue(g.is_fix(pr(1, "2027-01-02T00:00:00Z")))
        self.assertFalse(g.is_fix(pr(1, "2027-01-02T00:00:00Z", title="[No QA] Fix docs")))
        self.assertFalse(g.is_fix(pr(1, "2027-01-02T00:00:00Z", body="no fixed issues line")))
        self.assertFalse(g.is_fix(pr(1, "2027-01-02T00:00:00Z", title='Revert "Fix x"')))
        self.assertFalse(g.is_fix(pr(1, "2027-01-02T00:00:00Z", title="Undo x", head_ref="revert-12345-x")))


class TestStats(unittest.TestCase):
    def test_wilson(self):
        lo, hi = g.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, delta=0.001)
        self.assertAlmostEqual(hi, 0.7634, delta=0.001)
        self.assertIsNone(g.wilson(0, 0))

    def test_newcombe(self):
        lo, hi = g.newcombe(56, 70, 48, 80)   # Newcombe 1998, method 10: 0.0524 to 0.3339
        self.assertAlmostEqual(lo, 0.0524, delta=0.001)
        self.assertAlmostEqual(hi, 0.3339, delta=0.001)
        lo90, hi90 = g.newcombe(56, 70, 48, 80, g.Z90)
        self.assertGreater(lo90, lo)
        self.assertLess(hi90, hi)

    def test_phase4_counts_under_both_rules(self):
        # phase 4 hand-corrected counts: two-sided 95% lower end about +0.00115 (ADDENDUM-4: +0.12 points)
        lo, _ = g.newcombe(20, 564, 35, 1770)
        self.assertAlmostEqual(lo, 0.00115, delta=0.0001)
        lo90, _ = g.newcombe(20, 564, 35, 1770, g.Z90)
        self.assertGreater(lo90, lo)

    def test_fisher(self):
        self.assertAlmostEqual(g.fisher_greater(3, 3, 0, 3), 0.05, places=6)
        self.assertAlmostEqual(g.fisher_greater(0, 3, 3, 3), 1.0, places=6)


class TestGrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = g.grade(main_synthetic())
        cls.h = cls.res["hypotheses"]
        cls.fixg = cls.res["descriptive"]["replication_fix"]
        cls.allg = cls.res["descriptive"]["replication_all"]

    def test_counts(self):
        self.assertTrue(self.res["complete"])
        self.assertEqual(self.fixg["AGENT"]["n"], 201)
        self.assertEqual(self.fixg["AGENT"]["reverted"], 21)
        self.assertEqual(self.fixg["AGENT"]["regressed"], 22)
        self.assertEqual(self.fixg["AGENT"]["reverted_chain_collapsed"], 20)
        self.assertEqual(self.fixg["AGENT"]["revert_events"], 17)
        self.assertEqual(self.fixg["AGENT"]["staging_reverts"], 1)
        self.assertEqual(self.fixg["HUMAN"]["n"], 402)
        self.assertEqual(self.fixg["HUMAN"]["reverted"], 13)
        self.assertEqual(self.fixg["HUMAN"]["regressed"], 13)
        self.assertEqual(self.allg["AGENT"]["n"], 203)
        self.assertEqual(self.allg["AGENT"]["reverted"], 22)
        self.assertEqual(self.allg["BOT"]["n"], 1)
        self.assertEqual(self.allg["ASSIST"]["n"], 1)
        self.assertEqual(self.res["descriptive"]["prior_fix"]["AGENT"]["n"], 300)
        self.assertEqual(self.res["descriptive"]["prior_fix"]["HUMAN"]["reverted"], 9)

    def test_matches(self):
        rev = {r["number"] for r in self.res["reverted_targets"]}
        for n in list(range(1000, 1020)) + list(range(2000, 2013)) + [1600, 1500]:
            self.assertIn(n, rev, n)
        for n in (1020, 1021, 9000, 1031, 1032):
            self.assertNotIn(n, rev, n)
        self.assertEqual([r["number"] for r in self.res["regression_ref_targets"]], [1030])
        log = {x["revert"]: x for x in self.res["revert_log"]}
        self.assertEqual(log[5000]["matched_by"], {"1000": ["branch"]})
        self.assertEqual(log[5005]["matched_by"]["1007"], ["list"])
        self.assertEqual(log[6100]["matched_by"], {"2010": ["title"]})
        self.assertEqual(log[6101]["matched_by"], {"2011": ["title"]})
        self.assertEqual(log[6200]["targets"], [2012])
        relanded = {r["number"]: r["reland_of"] for r in self.res["reverted_targets"]}
        self.assertEqual(relanded[1600], [1010])

    def test_verdicts(self):
        w1 = self.h["W1_replication_one_sided"]
        self.assertEqual((w1["n_agent"], w1["k_agent"], w1["n_human"], w1["k_human"]), (201, 21, 402, 13))
        self.assertEqual(w1["p_agent"], 0.1045)
        self.assertEqual(w1["p_human"], 0.0323)
        self.assertEqual(w1["rr"], 3.2308)
        self.assertGreater(w1["diff_ci90"][0], w1["diff_ci95"][0])
        self.assertGreater(w1["diff_ci95"][0], 0)
        self.assertEqual(w1["verdict"], "PASS")
        self.assertEqual(self.h["W2_replication_phase4_rule"]["verdict"], "PASS")
        w3 = self.h["W3_pooled_phase4_rule"]
        self.assertEqual((w3["n_agent"], w3["k_agent"], w3["n_human"], w3["k_human"]), (501, 27, 1302, 22))
        self.assertEqual(w3["verdict"], "PASS")
        self.assertEqual(self.h["W4_regression_rate"]["k_agent"], 22)
        self.assertEqual(self.h["W4_regression_rate"]["verdict"], "PASS")
        self.assertEqual(self.res["reading"], "replicated")
        self.assertEqual(self.res["reported"]["parity_within_3_points"]["verdict"], "FAIL")
        self.assertEqual(self.res["reported"]["chain_collapsed_fixes_reverted"]["k_agent"], 20)
        self.assertEqual(self.res["reported"]["prior_window_new_matcher"]["k_agent"], 6)

    def test_month_table(self):
        self.assertEqual(self.res["descriptive"]["fix_by_month"]["2027-01"]["AGENT"],
                         {"n": 201, "reverted": 21, "regressed": 22})
        self.assertEqual(self.res["descriptive"]["fix_by_month"]["2026-10"]["HUMAN"],
                         {"n": 900, "reverted": 9, "regressed": 9})

    def test_parity_and_direction(self):
        res = g.grade(rate_synthetic(500, 10, 1000, 20))
        self.assertEqual(res["hypotheses"]["W1_replication_one_sided"]["rr"], 1.0)
        self.assertEqual(res["hypotheses"]["W1_replication_one_sided"]["verdict"], "FAIL")
        self.assertEqual(res["hypotheses"]["W2_replication_phase4_rule"]["verdict"], "FAIL")
        self.assertEqual(res["reported"]["parity_within_3_points"]["verdict"], "PASS")
        self.assertEqual(res["reading"], "not replicated")
        res = g.grade(rate_synthetic(400, 12, 1200, 30))
        self.assertEqual(res["hypotheses"]["W1_replication_one_sided"]["verdict"], "FAIL")
        self.assertEqual(res["reading"], "direction only")

    def test_small_groups_and_few_events_inconclusive(self):
        res = g.grade(rate_synthetic(50, 5, 1000, 20))
        self.assertEqual(res["hypotheses"]["W1_replication_one_sided"]["verdict"], "INCONCLUSIVE")
        self.assertEqual(res["reading"], "inconclusive")
        res = g.grade(rate_synthetic(500, 2, 1000, 3))
        self.assertEqual(res["hypotheses"]["W1_replication_one_sided"]["verdict"], "INCONCLUSIVE")

    def test_incomplete_collection(self):
        data = main_synthetic()
        data["queries"].append(query(300, fetched=290))
        res = g.grade(data)
        self.assertFalse(res["complete"])
        for h in res["hypotheses"].values():
            self.assertEqual(h["verdict"], "INCONCLUSIVE")
        data = main_synthetic()
        data["head_ref_missing"] = [5000]
        self.assertFalse(g.grade(data)["complete"])
        data = main_synthetic()
        data["queries"].append({"q": "head search", "kind": "head:revert", "error": "422"})
        self.assertTrue(g.grade(data)["complete"])


class TestInstrumentCheck(unittest.TestCase):
    def data(self):
        t0, tr = "2026-10-01T12:00:00Z", "2026-10-03T12:00:00Z"
        items = [pr(100001, t0, login="MelvinBot"), pr(100002, t0, login="MelvinBot"),
                 pr(100003, t0, login="MelvinBot"), pr(200001, t0)]
        items.append(pr(300001, tr, title='Revert "a"', body="Reverts Expensify/App#100001"))
        items.append(pr(300002, tr, title='Revert "b"',
                        body="Reverts #200001.\n\n- The revert wanted to restore it, but #100002 later "
                             "replaced that, and that PR is not being reverted."))
        items.append(pr(300003, tr, title="Revert: thing", body="", head_ref="revert/100003"))
        return {"queries": [query(len(items))], "items": items}

    def test_passes_on_the_phase4_errors(self):
        hand = {"r1_matches": [{"target": 100001, "group": "AGENT", "verdict": "true"},
                               {"target": 200001, "group": "HUMAN", "verdict": "true"},
                               {"target": 100002, "group": "AGENT", "verdict": "false"}],
                "r1_missed": [{"target": 100003, "group": "AGENT", "revert": 300003}]}
        res = g.instrument_check(self.data(), hand)
        ck = res["check"]
        self.assertTrue(ck["passed"])
        self.assertEqual(ck["kept"], [100001, 200001])
        self.assertEqual(ck["false_dropped"], [100002])
        self.assertEqual(ck["recovered"], [100003])
        self.assertEqual(ck["new_matches_to_hand_check"], [])
        self.assertEqual(res["prior_window_v1_new_matcher"]["k_agent"], 2)

    def test_fails_when_a_match_is_lost(self):
        hand = {"r1_matches": [{"target": 100002, "group": "AGENT", "verdict": "true"}], "r1_missed": []}
        ck = g.instrument_check(self.data(), hand)["check"]
        self.assertFalse(ck["passed"])
        self.assertEqual(ck["lost"], [100002])
        self.assertEqual([x["number"] for x in ck["new_matches_to_hand_check"]], [100001, 100003, 200001])


class TestCollectorHelpers(unittest.TestCase):
    def test_windows_and_ranges_agree(self):
        end_follow = g.parse_time(g.REPL_END) + timedelta(days=g.FOLLOW_DAYS)
        self.assertEqual(end_follow, datetime(2027, 3, 29, tzinfo=UTC))
        self.assertEqual(c.LAST_DAY, (end_follow - timedelta(days=1)).date())
        self.assertEqual(c.FIRST_DAY, g.parse_time(g.PRIOR_START).date())
        self.assertEqual(c.FROZEN, ("PREREG-5-replication.md", "grade_reverts5.py"))

    def test_too_early(self):
        self.assertTrue(c.too_early(datetime(2027, 3, 29, 23, 0, tzinfo=UTC)))
        self.assertFalse(c.too_early(datetime(2027, 3, 30, 1, 0, tzinfo=UTC)))

    def test_chunks_cover_range(self):
        ch = c.date_chunks(date(2026, 9, 1), date(2027, 3, 28), 7)
        self.assertEqual(ch[0], (date(2026, 9, 1), date(2026, 9, 7)))
        self.assertEqual(ch[-1][1], date(2027, 3, 28))
        for (a, b), (a2, _) in zip(ch, ch[1:]):
            self.assertEqual((a2 - b).days, 1)

    def test_split(self):
        self.assertEqual(c.split((date(2026, 9, 1), date(2026, 9, 7))),
                         [(date(2026, 9, 1), date(2026, 9, 4)), (date(2026, 9, 5), date(2026, 9, 7))])
        self.assertIsNone(c.split((date(2026, 9, 1), date(2026, 9, 1))))

    def test_hash_ignores_line_endings(self):
        self.assertEqual(c.sha256(b"a\r\nb\n"), c.sha256(b"a\nb"))

    def test_slim(self):
        it = {"number": 5, "title": "t", "body": None, "user": {"login": "MelvinBot", "type": "User"},
              "performed_via_github_app": None, "created_at": "x", "pull_request": {"merged_at": "y"}}
        s = c.slim(it)
        self.assertEqual((s["login"], s["user_type"], s["app"], s["merged_at"]), ("MelvinBot", "User", None, "y"))

    def test_revert_candidates(self):
        items = {1: {"title": "Revert x"}, 2: {"title": "Fix"}, 3: {"title": "Fix"}}
        self.assertEqual(c.revert_candidates(items, {3, 99}), [1, 3])

    def test_fetch_head_refs(self):
        def fake(url, raw=False, tries=8):
            if url.endswith("/pulls/1"):
                return {"head": {"ref": "revert-5-x"}}
            raise RuntimeError("boom")
        old, old_pause = c.http_get, c.CORE_PAUSE
        c.http_get, c.CORE_PAUSE = fake, 0
        try:
            items = {1: {}, 2: {}}
            missing = c.fetch_head_refs(items, [1, 2])
        finally:
            c.http_get, c.CORE_PAUSE = old, old_pause
        self.assertEqual(missing, [2])
        self.assertEqual(items[1]["head_ref"], "revert-5-x")

    def test_half_month(self):
        self.assertEqual(c.half_month("2027-01-15T23:59:59Z"), "2027-01a")
        self.assertEqual(c.half_month("2027-01-16T00:00:00Z"), "2027-01b")
        self.assertEqual(c.half_month(None), "unmerged")

    def test_split_round_trip(self):
        data = main_synthetic()
        data["collected_at"] = "now"
        tmp = tempfile.mkdtemp()
        try:
            names = c.write_split(data, os.path.join(tmp, "split"))
            self.assertIn("2027-01a", names)
            self.assertIn("2026-10a", names)
            back = g.load_raw(os.path.join(tmp, "split"))
            path = os.path.join(tmp, "one.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            one = g.load_raw(path)
        finally:
            shutil.rmtree(tmp)
        self.assertEqual(back["collected_at"], "now")
        self.assertEqual(sorted(it["number"] for it in back["items"]),
                         sorted(it["number"] for it in data["items"]))
        self.assertEqual(g.grade(back)["hypotheses"], g.grade(one)["hypotheses"])


if __name__ == "__main__":
    unittest.main()
