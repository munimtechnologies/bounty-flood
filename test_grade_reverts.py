# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Tests for the frozen phase 4 grader and collector helpers, on synthetic data only."""
import unittest
from datetime import date

import collect_reverts as c
import grade_reverts as g

FIXED = "### Fixed Issues\n$ https://github.com/Expensify/App/issues/1\nPROPOSAL: n/a\n"


def pr(n, merged, title="Fix thing", body=FIXED, login="alice", user_type="User", app=None):
    return {"number": n, "title": title, "body": body, "login": login, "user_type": user_type,
            "app": app, "created_at": merged, "merged_at": merged}


def query(total, fetched=None, incomplete=False):
    return {"q": "synthetic", "total_count": total, "fetched": total if fetched is None else fetched,
            "incomplete_results": incomplete}


def main_synthetic():
    t0 = "2026-09-10T12:00:00Z"
    items = []
    items += [pr(1000 + i, t0, login="MelvinBot") for i in range(200)]
    items += [pr(2000 + i, t0) for i in range(400)]
    items[200 + 10]["title"] = "Unique human title"          # PR 2010
    # agent reverts: 1000..1019 within 5 days; the first via a staging cherry-pick
    for i in range(20):
        title = '[CP Staging] Revert "x"' if i == 0 else 'Revert "x"'
        items.append(pr(5000 + i, "2026-09-15T12:00:00Z", title=title,
                        body=f"Reverts Expensify/App#{1000 + i}\r\n\r\nDeploy blocker", login="bob"))
    # human reverts: 2000..2009, plus 2010 matched by its title only
    for i in range(10):
        items.append(pr(6000 + i, "2026-09-15T12:00:00Z", title=f'Revert "x{i}"',
                        body=f"Reverts https://github.com/Expensify/App/pull/{2000 + i}", login="carol"))
    items.append(pr(6100, "2026-09-12T12:00:00Z", title='Revert "Unique human title"', body="", login="carol"))
    # a revert 40 days later does not count
    items.append(pr(5100, "2026-10-20T12:00:00Z", title='Revert "x"', body="Reverts Expensify/App#1020"))
    # a [No QA] agent PR, reverted: counts in all PRs, not in fixes
    items.append(pr(1500, t0, title="[No QA] Update docs", login="MelvinBot"))
    items.append(pr(5200, "2026-09-11T12:00:00Z", title='Revert "[No QA] Update docs"',
                    body="Reverts Expensify/App#1500"))
    # a human fix naming agent PR 1030 as the cause of a regression
    items.append(pr(7000, "2026-09-20T12:00:00Z", body=FIXED + "This fixes a regression caused by #1030\n"))
    # other bots and an agent-assisted human account
    items.append(pr(8000, t0, login="OSBotify"))
    items.append(pr(8001, t0, app="chatgpt-codex-connector"))
    # merged after the window
    items.append(pr(9000, "2026-12-05T12:00:00Z"))
    return {"queries": [query(len(items))], "items": items}


def rate_synthetic(n_agent, k_agent, n_human, k_human):
    t0 = "2026-10-01T12:00:00Z"
    items = [pr(100000 + i, t0, login="MelvinBot") for i in range(n_agent)]
    items += [pr(200000 + i, t0) for i in range(n_human)]
    for i in range(k_agent):
        items.append(pr(300000 + i, "2026-10-03T12:00:00Z", title="Revert it",
                        body=f"Reverts Expensify/App#{100000 + i}"))
    for i in range(k_human):
        items.append(pr(400000 + i, "2026-10-03T12:00:00Z", title="Revert it",
                        body=f"Reverts Expensify/App#{200000 + i}"))
    return {"queries": [query(len(items))], "items": items}


class TestRules(unittest.TestCase):
    def test_revert_and_reland(self):
        self.assertTrue(g.is_revert('Revert "Fix x"'))
        self.assertTrue(g.is_revert("[CP Staging] Revert #97005"))
        self.assertFalse(g.is_revert('Revert "Revert "Fix x""'))
        self.assertTrue(g.is_reland('Revert "Revert "Fix x""'))
        self.assertFalse(g.is_revert("Unrevert the change"))
        self.assertFalse(g.is_revert("Fix the thing"))

    def test_revert_numbers(self):
        self.assertEqual(g.revert_numbers("Revert 97896 and 97521", ""), {97896, 97521})
        self.assertEqual(g.revert_numbers("[CP Staging] Revert #97005", ""), {97005})
        self.assertEqual(g.revert_numbers('Revert "x"', "Reverts Expensify/App#98422\r\n\r\nWe are testing"), {98422})
        self.assertEqual(g.revert_numbers('Revert "x"', "This reverts [PR #96772](https://github.com/Expensify/App/pull/96772), which"),
                         {96772})
        self.assertEqual(g.revert_numbers('[CP Staging] Revert "Fix landscape"',
                                          "Fixes issues\n$ https://github.com/Expensify/App/issues/99137\nsee #12345"), set())
        self.assertEqual(g.revert_numbers("Revert build 9.5.8-3", ""), set())

    def test_regression_numbers(self):
        self.assertEqual(g.regression_numbers("Fix", "This fixes a regression from #100735"), {100735})
        self.assertEqual(g.regression_numbers("Fix", "Caused by https://github.com/Expensify/App/pull/99001"), {99001})
        self.assertEqual(g.regression_numbers("Fix", "Follow-up to #100735"), set())

    def test_groups(self):
        self.assertEqual(g.group_of({"login": "MelvinBot"}), "AGENT")
        self.assertEqual(g.group_of({"login": "OSBotify"}), "BOT")
        self.assertEqual(g.group_of({"login": "melvin-bot"}), "BOT")
        self.assertEqual(g.group_of({"login": "github-actions[bot]"}), "BOT")
        self.assertEqual(g.group_of({"login": "x", "user_type": "Bot"}), "BOT")
        self.assertEqual(g.group_of({"login": "alice", "app": "chatgpt-codex-connector"}), "ASSIST")
        self.assertEqual(g.group_of({"login": "alice", "body": "Generated with [Claude Code](https://claude.com)"}), "ASSIST")
        self.assertEqual(g.group_of({"login": "alice", "body": FIXED}), "HUMAN")

    def test_fix(self):
        self.assertTrue(g.is_fix(pr(1, "2026-09-02T00:00:00Z")))
        self.assertFalse(g.is_fix(pr(1, "2026-09-02T00:00:00Z", title="[No QA] Fix docs")))
        self.assertFalse(g.is_fix(pr(1, "2026-09-02T00:00:00Z", body="no fixed issues line")))
        self.assertFalse(g.is_fix(pr(1, "2026-09-02T00:00:00Z", title='Revert "Fix x"')))
        self.assertTrue(g.is_fix(pr(1, "2026-09-02T00:00:00Z",
                                    body="$ First part of https://github.com/Expensify/Expensify/issues/668723")))


class TestStats(unittest.TestCase):
    def test_wilson(self):
        lo, hi = g.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, delta=0.001)
        self.assertAlmostEqual(hi, 0.7634, delta=0.001)
        self.assertIsNone(g.wilson(0, 0))

    def test_newcombe_published_example(self):
        lo, hi = g.newcombe(56, 70, 48, 80)   # Newcombe 1998, method 10: 0.0524 to 0.3339
        self.assertAlmostEqual(lo, 0.0524, delta=0.001)
        self.assertAlmostEqual(hi, 0.3339, delta=0.001)

    def test_fisher(self):
        self.assertAlmostEqual(g.fisher_greater(3, 3, 0, 3), 0.05, places=6)
        self.assertAlmostEqual(g.fisher_greater(0, 3, 3, 3), 1.0, places=6)


class TestGrade(unittest.TestCase):
    def setUp(self):
        self.res = g.grade(main_synthetic())
        self.h = self.res["hypotheses"]
        self.fixg = self.res["descriptive"]["groups"]["fix"]
        self.allg = self.res["descriptive"]["groups"]["all"]

    def test_counts(self):
        self.assertTrue(self.res["complete"])
        self.assertEqual(self.fixg["AGENT"]["n"], 200)
        self.assertEqual(self.fixg["AGENT"]["reverted"], 20)
        self.assertEqual(self.fixg["AGENT"]["regressed"], 21)
        self.assertEqual(self.fixg["HUMAN"]["n"], 401)
        self.assertEqual(self.fixg["HUMAN"]["reverted"], 11)
        self.assertEqual(self.allg["AGENT"]["n"], 201)
        self.assertEqual(self.allg["AGENT"]["reverted"], 21)
        self.assertEqual(self.allg["BOT"]["n"], 1)
        self.assertEqual(self.allg["ASSIST"]["n"], 1)
        self.assertEqual(self.fixg["AGENT"]["staging_reverts"], 1)
        self.assertEqual(self.fixg["AGENT"]["median_days_to_revert"], 5.0)

    def test_late_revert_and_title_match(self):
        rev = {r["number"] for r in self.res["reverted_targets"]}
        self.assertNotIn(1020, rev)
        self.assertIn(2010, rev)
        self.assertNotIn(9000, rev)
        self.assertEqual(self.res["descriptive"]["revert_prs_matched_by_title"], 1)
        self.assertEqual([r["number"] for r in self.res["regression_ref_targets"]], [1030])

    def test_verdicts(self):
        v1 = self.h["V1_agent_fixes_reverted_more"]
        self.assertEqual(v1["p_agent"], 0.1)
        self.assertEqual(v1["p_human"], 0.0274)
        self.assertEqual(v1["rr"], 3.6455)
        self.assertGreater(v1["diff_ci"][0], 0)
        self.assertEqual(v1["verdict"], "PASS")
        self.assertEqual(self.h["V2_parity_within_3_points"]["verdict"], "FAIL")
        self.assertEqual(self.h["V3_agent_regression_rate_higher"]["k_agent"], 21)
        self.assertEqual(self.h["V3_agent_regression_rate_higher"]["verdict"], "PASS")
        self.assertEqual(self.h["V4_all_prs_reverted_more"]["n_agent"], 201)
        self.assertEqual(self.h["V4_all_prs_reverted_more"]["verdict"], "PASS")

    def test_month_table(self):
        self.assertEqual(self.res["descriptive"]["fix_by_month"]["2026-09"]["AGENT"],
                         {"n": 200, "reverted": 20, "regressed": 21})

    def test_parity(self):
        res = g.grade(rate_synthetic(500, 10, 1000, 20))
        self.assertEqual(res["hypotheses"]["V1_agent_fixes_reverted_more"]["rr"], 1.0)
        self.assertEqual(res["hypotheses"]["V1_agent_fixes_reverted_more"]["verdict"], "FAIL")
        self.assertEqual(res["hypotheses"]["V2_parity_within_3_points"]["verdict"], "PASS")

    def test_small_groups_inconclusive(self):
        res = g.grade(rate_synthetic(50, 5, 1000, 20))
        self.assertEqual(res["hypotheses"]["V1_agent_fixes_reverted_more"]["verdict"], "INCONCLUSIVE")
        self.assertEqual(res["hypotheses"]["V2_parity_within_3_points"]["verdict"], "INCONCLUSIVE")

    def test_few_events_inconclusive(self):
        res = g.grade(rate_synthetic(500, 2, 1000, 3))
        self.assertEqual(res["hypotheses"]["V1_agent_fixes_reverted_more"]["verdict"], "INCONCLUSIVE")

    def test_incomplete_collection(self):
        data = main_synthetic()
        data["queries"].append(query(300, fetched=290))
        res = g.grade(data)
        self.assertFalse(res["complete"])
        for h in res["hypotheses"].values():
            self.assertEqual(h["verdict"], "INCONCLUSIVE")


class TestCollectorHelpers(unittest.TestCase):
    def test_chunks_cover_range(self):
        ch = c.date_chunks(date(2026, 9, 1), date(2026, 12, 29), 7)
        self.assertEqual(ch[0], (date(2026, 9, 1), date(2026, 9, 7)))
        self.assertEqual(ch[-1][1], date(2026, 12, 29))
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
        it["performed_via_github_app"] = {"slug": "chatgpt-codex-connector", "name": "ChatGPT Codex Connector"}
        self.assertEqual(c.slim(it)["app"], "chatgpt-codex-connector")


if __name__ == "__main__":
    unittest.main()
