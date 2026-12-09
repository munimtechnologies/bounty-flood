# bounty-flood

Did AI coding agents break paid open-source work? This is an open, pre-registered measurement from public GitHub data, in three phases:

- **Phase 1, Algora (graded 2026-11-25):** the bounty issues and claim PRs that Algora's own GitHub App commented on, 2022 to 2026.
- **Phase 2, Expensify (graded 2026-12-02):** Expensify/App's paid `Help Wanted` issues (usually $175-$250 each, paid through Upwork), where Expensify's own AI agent (`MelvinBot`) now also proposes and writes fixes.
- **Phase 3, Expensify payments (graded 2026-12-03):** did the money Expensify pays outsiders keep flowing but move from implementers to reviewers of the agent's fixes?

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

## Related work

Found or re-checked on 2026-12-09. These are the closest public measurements we know of. Each is a snapshot or a tool, not a pre-registered before/after test, but each adds something this repository does not have.

- [sujeito-operator/bounty-trap-scan](https://github.com/sujeito-operator/bounty-trap-scan) (measured 2026-08-08 to 08-29): of 563 open issues labelled `💎 Bounty`, 91 (16.2%) ask the contributor to paste its own system prompt, and 1,055 pull requests filed at 19 priced bounties produced 4 merges. It measures the live label board, farms included in the census, at one point in time. Phase 1 here counts only issues Algora's own app acted on and compares before and after agents; the two agree that much of the apparent bounty flood sits on farms and bait repos.
- [gr8monk3ys/bounty-scout](https://github.com/gr8monk3ys/bounty-scout): across the 60 most recently closed Expensify `Help Wanted` issues on 2026-08-30, 7 carried a payment summary, 5 of those paid a reviewer or C+, and none recorded an outside contributor as owed. That is an earlier, smaller single snapshot pointing the same way as phase 3; phase 3 adds a pre-registered before/after comparison of `Awaiting Payment` issues with every payee coded.
- [Abdukhamid000/expensify-job-watcher](https://github.com/Abdukhamid000/expensify-job-watcher): describes the current Expensify flow (MelvinBot proposes first; `Help Wanted` only after a reviewer rejects it) and counts about 3% of External issues getting `Help Wanted` in November 2026. Phase 2 gives the series from 2024.
- [SWE-Lancer, arXiv 2502.12115](https://arxiv.org/abs/2502.12115): a benchmark built from 1,488 of these same Expensify Upwork tasks. It asks whether models can solve them offline, not what happened to the paid program.
- [arXiv 2606.26289](https://arxiv.org/abs/2606.26289): review depth rises 5.3% in projects that adopt coding agents. It measures activity; phase 3 measures who is paid.

## What was considered next and not done

A monthly time series of who Expensify pays (2024-01 to 2026-11), to date the reviewer shift against the agent's rollout and the September 2026 price cut, was considered on 2026-12-09 and not pre-registered. Expensify's payment comments change format across the period (for example a 2023 summary reads "$250 - @user" with no role named), so an automatic coder would be unreliable, and hand-coding about 280 more issues costs more than it adds. The open item is X4, graded on or after 2027-02-15.

## Run it

Standard library Python 3.10+ only. No token is needed.

```sh
python -m unittest -v
python grade_counts.py results/manual-counts-2026-11-25.json        # phase 1
python grade_expensify.py results/expensify-counts-2026-12-02.json  # phase 2
python grade_payments.py results/payments-sample-2026-12-03.json    # phase 3
python collect.py --out-dir out                                    # phase 1 pre-registered monthly sample (~40 min)
python analyze.py --in-dir out --out-dir out
```
