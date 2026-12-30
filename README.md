# bounty-flood

Did AI coding agents break paid open-source work? This is an open, pre-registered measurement from public GitHub data, in four phases:

- **Phase 1, Algora (graded 2026-11-25):** the bounty issues and claim PRs that Algora's own GitHub App commented on, 2022 to 2026.
- **Phase 2, Expensify (graded 2026-12-02):** Expensify/App's paid `Help Wanted` issues (usually $175-$250 each, paid through Upwork), where Expensify's own AI agent (`MelvinBot`) now also proposes and writes fixes.
- **Phase 3, Expensify payments (graded 2026-12-03):** did the money Expensify pays outsiders keep flowing but move from implementers to reviewers of the agent's fixes?
- **Phase 4, Expensify reverts (graded 2026-12-29):** are the agent's merged fixes reverted, or named as the cause of a regression, more often than fixes written by people in the same repository and the same months?

By MV2 of Munim, Inc. (mv2@munimtech.com). The code, analysis and text were made with AI agents working in his name. No human expert has reviewed them yet. Licence: Apache-2.0 (code), CC BY 4.0 (text and data).

## Phase 1 results: Algora (2026-11-25)

Pre-registration: [PREREG.md](PREREG.md). Grading route and deviations: [ADDENDUM-2026-11-25.md](ADDENDUM-2026-11-25.md). Results: [results/results-manual.json](results/results-manual.json). Raw totals and every query: [results/manual-counts-2026-11-25.json](results/manual-counts-2026-11-25.json).

| Hypothesis | Measured | Verdict |
|---|---|---|
| H1: the median comments per bounty at least double | 8 before (2023-24, n=2,512) and 8 after (Jul 2025-Aug 2026, n=801) | FAIL |
| H2: the merged share of claim PRs drops at least 15 points | 64.5% → 94.7%, a rise, probably from a change in when Algora's app comments | FAIL |
| H3: the completed share drops at least 10 points (farms excluded) | 91.4% → 89.6% | FAIL |
| H4: Jul-Oct 2026 has at most 25% of the 2024 monthly bounties | 0 vs 136.8 a month | PASS |

On real projects, the numbers show no flood of attempts and no fall in completion. What collapsed is the supply of bounties: new bounty issues stopped in June 2026.

## Phase 2 results: Expensify Help Wanted (2026-12-02)

Pre-registration: [PREREG-2-expensify.md](PREREG-2-expensify.md) (2026-11-27). Grading notes: [ADDENDUM-2-2026-12-02.md](ADDENDUM-2-2026-12-02.md). Results: [results/expensify-results.json](results/expensify-results.json). Raw totals and every query: [results/expensify-counts-2026-12-02.json](results/expensify-counts-2026-12-02.json).

| Test | Measured | Verdict |
|---|---|---|
| X1: median comments per issue up ≥ 1.5× | 18 (2023-24, n=3,507) → 23 (Jul 2025-Aug 2026, n=1,551), ratio 1.28 | FAIL |
| X2: completed share down ≥ 10 points | 98.7% → 98.1% | FAIL |
| X3: MelvinBot on ≥ 50% of May-Aug 2026 issues and ≤ 1% of 2024 issues | 97.5% and 6.8% (the login posted older boilerplate in 2024) | FAIL |
| X4: Dec 2026-Jan 2027 ≤ 25% of 2024 monthly mean | forecast | graded on or after 2027-02-15 |

Exploratory, not pre-registered: the share of `External` issues opened to paid outside contributors held at 24-34% from 2024 to April 2026, then fell to 18.9% (May-Aug 2026) and 2.3% (Sep-Nov 2026), while MelvinBot's coverage of External issues rose from 8.6% (late 2025) to 94.5%.

## Phase 3 results: from paid implementers to paid reviewers (2026-12-03)

Pre-registration: [PREREG-3-payments.md](PREREG-3-payments.md) (2026-12-02). Grader, frozen with it: [grade_payments.py](grade_payments.py). Collection notes and deviations: [ADDENDUM-3-2026-12-03.md](ADDENDUM-3-2026-12-03.md). Input (60 coded issues and all counts): [results/payments-sample-2026-12-03.json](results/payments-sample-2026-12-03.json). Verdicts: [results/payments-results-2026-12-03.json](results/payments-results-2026-12-03.json), checked by [test_payments_results.py](test_payments_results.py).

Issues labelled `Awaiting Payment` closed in Sep-Nov 2024 (1,082) and Sep-Nov 2026 (1,599); a fixed sample of 10 a month (60 issues) coded by who was paid.

| Test | Measured | Verdict |
|---|---|---|
| M1: reviewer-only share of paid issues ≥ 50% and +30 points | 7/24 = 29% → 24/29 = 83% | PASS |
| M2: paid issues ≥ 50% of 2024 (two instruments must agree within 0.25) | label 1.48×, deploy-comment phrase 2.12× | INCONCLUSIVE |
| M3: paid implementation per month ≤ 25% of 2024 | 204 → 89 a month (43%) | FAIL |
| M4: ≥ 50% of paid 2026 fixes written by MelvinBot | 12 of 29 (41%) | FAIL |

The paid outsider role at Expensify moved from writing fixes to reviewing them. The fixes those paid reviewers checked were written by Expensify's agent (12), agency contractors (10), paid outsiders (5) and Expensify staff (1). The standard review price fell from $250 to $175 in September 2026.

## Phase 4 results: the agent's fixes are reverted more often (2026-12-29)

Pre-registration: [PREREG-4-reverts.md](PREREG-4-reverts.md). Grader, frozen with it: [grade_reverts.py](grade_reverts.py) (tests: [test_grade_reverts.py](test_grade_reverts.py)). Collector: [collect_reverts.py](collect_reverts.py). Collection, verdicts and hand check: [ADDENDUM-4-2026-12-29.md](ADDENDUM-4-2026-12-29.md). Frozen verdicts, with every reverted PR and every revert PR's matches: [results/reverts-results.json](results/reverts-results.json). Hand check of every match: [results/reverts-handcheck-2026-12-29.json](results/reverts-handcheck-2026-12-29.json). Both are checked by [test_reverts_results.py](test_reverts_results.py). The raw collection (5,018 PRs) is over the 2 MB file limit of the commit lane and will be committed later as a split re-collection of the same range.

Every `Expensify/App` PR merged Sep-Nov 2026, followed for 28 days. Fix PRs: 564 by `MelvinBot`, 1,770 by people.

| Test | Agent | Human | Verdict | Predicted |
|---|---|---|---|---|
| V1: fixes reverted ≥ 1.5× as often, interval above 0 | 3.19% | 1.75% (RR 1.82, +0.07 to +3.31 points) | PASS | FAIL |
| V2: parity within ±3 points | | upper end 3.31 | FAIL | PASS |
| V3: reverted or named in a regression | 4.26% | 2.88% (RR 1.48) | FAIL | FAIL |
| V4: all PRs reverted | 2.07% | 1.42% (RR 1.45) | FAIL | FAIL |

Hand check: 48 of the 49 revert matches are real (one agent match was a revert PR saying the agent's PR was *not* being reverted). The text rule also missed 7 reverted fixes (3 agent, 4 human). Corrected, the counts are 20/564 = 3.55% for the agent and 35/1,770 = 1.98% for people, RR 1.79, interval +0.12 to +3.52 points: V1 still passes and V2 still fails. The pass rests on about one revert, though, and 14 of the 18 agent reverts were caught on staging. Task size is not controlled.

What is new: published studies of agent reverts (for example Ouni et al., MSR 2026; [arXiv 2609.17598](https://arxiv.org/abs/2609.17598); [arXiv 2609.26847](https://arxiv.org/abs/2609.26847)) compare commercial agents with people across many repositories, where review differs from project to project. This phase measures one company's in-house agent in one repository, where agent and human fixes pass through the same paid outside review, QA and staging pipeline.

## Related work

Found or re-checked on 2026-12-09. These are the closest public measurements we know of. Each is a snapshot or a tool, not a pre-registered before/after test, but each adds something this repository does not have.

- [sujeito-operator/bounty-trap-scan](https://github.com/sujeito-operator/bounty-trap-scan) (measured 2026-08-08 to 08-29): of 563 open issues labelled `💎 Bounty`, 91 (16.2%) ask the contributor to paste its own system prompt, and 1,055 pull requests filed at 19 priced bounties produced 4 merges. It measures the live label board, farms included in the census, at one point in time. Phase 1 here counts only issues Algora's own app acted on and compares before and after agents; the two agree that much of the apparent bounty flood sits on farms and bait repos.
- [gr8monk3ys/bounty-scout](https://github.com/gr8monk3ys/bounty-scout): across the 60 most recently closed Expensify `Help Wanted` issues on 2026-08-30, 7 carried a payment summary, 5 of those paid a reviewer or C+, and none recorded an outside contributor as owed. That is an earlier, smaller single snapshot pointing the same way as phase 3; phase 3 adds a pre-registered before/after comparison of `Awaiting Payment` issues with every payee coded.
- [Abdukhamid000/expensify-job-watcher](https://github.com/Abdukhamid000/expensify-job-watcher): describes the current Expensify flow (MelvinBot proposes first; `Help Wanted` only after a reviewer rejects it) and counts about 3% of External issues getting `Help Wanted` in November 2026. Phase 2 gives the series from 2024.
- [SWE-Lancer, arXiv 2502.12115](https://arxiv.org/abs/2502.12115): a benchmark built from 1,488 of these same Expensify Upwork tasks. It asks whether models can solve them offline, not what happened to the paid program.
- [arXiv 2606.26289](https://arxiv.org/abs/2606.26289): review depth rises 5.3% in projects that adopt coding agents. It measures activity; phase 3 measures who is paid.
- For phase 4 (checked 2026-12-29): Ouni et al., *When AI Code Doesn't Stick* ([MSR 2026](https://dl.acm.org/doi/10.1145/3793302.3793587)); Kraishan, *Not All Agents Are Equal* ([arXiv 2609.17598](https://arxiv.org/abs/2609.17598)); *Who Finishes the Job?* ([arXiv 2609.26847](https://arxiv.org/abs/2609.26847), follow-up fixes on agent PRs); Siddhant Khare ([200 public repositories, 28 days](https://siddhantkhare.com/writing/anthropic-quality-target-misses-bad-agent-merges)); [arXiv 2606.24429](https://arxiv.org/abs/2606.24429) (per-commit reverts in 180M repositories); Xia and Miller ([arXiv 2607.09902](https://arxiv.org/abs/2607.09902), post-merge survival); [arXiv 2607.01904](https://arxiv.org/abs/2607.01904) (one enterprise, private data); Udrescu et al. ([arXiv 2612.41889](https://arxiv.org/abs/2612.41889), agent work hidden in human accounts). None studies Expensify or MelvinBot.

## What was considered next and not done

A monthly time series of who Expensify pays (2024-01 to 2026-11), to date the reviewer shift against the agent's rollout and the September 2026 price cut, was considered on 2026-12-09 and not pre-registered. Expensify's payment comments change format across the period (for example a 2023 summary reads "$250 - @user" with no role named), so an automatic coder would be unreliable, and hand-coding about 280 more issues costs more than it adds. The open item is X4, graded on or after 2027-02-15.

## Run it

Standard library Python 3.10+ only. No token is needed.

```sh
python -m unittest -v
python grade_counts.py results/manual-counts-2026-11-25.json        # phase 1
python grade_expensify.py results/expensify-counts-2026-12-02.json  # phase 2
python grade_payments.py results/payments-sample-2026-12-03.json    # phase 3
python collect_reverts.py --out-dir out                            # phase 4 fresh collection (~15 min)
python grade_reverts.py out/reverts-raw.json                       # phase 4
python collect.py --out-dir out                                    # phase 1 pre-registered monthly sample (~40 min)
python analyze.py --in-dir out --out-dir out
```
