# bounty-flood

Did AI coding agents break paid open-source work? This is an open, pre-registered measurement from public GitHub data, in three phases:

- **Phase 1, Algora (graded 2026-11-25):** the bounty issues and claim PRs that Algora's own GitHub App commented on, 2022 to 2026.
- **Phase 2, Expensify (graded 2026-12-02):** Expensify/App's paid `Help Wanted` issues (usually $175-$250 each, paid through Upwork), where Expensify's own AI agent (`MelvinBot`) now also proposes and writes fixes.
- **Phase 3, Expensify payments (pre-registered 2026-12-02, not yet graded):** did the money Expensify pays outsiders keep flowing but move from implementers to reviewers of the agent's fixes?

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

## Phase 3: from paid implementers to paid reviewers? (pre-registered 2026-12-02)

Pre-registration: [PREREG-3-payments.md](PREREG-3-payments.md). Grader, frozen with it: [grade_payments.py](grade_payments.py) (tests on synthetic data: [test_grade_payments.py](test_grade_payments.py)).

Issues labelled `Awaiting Payment` closed in Sep-Nov 2024 and Sep-Nov 2026. Counts from GitHub search, plus a fixed sample of 10 issues a month read by hand and coded by who was paid: implementer, reviewer (Contributor+) or reporter. Four tests: M1 reviewer-only payments become the majority (+30 points), M2 paid issues per month stay at ≥ 50% of 2024, M3 paid implementation falls to ≤ 25% of 2024, M4 most paid fixes in 2026 were written by MelvinBot. Not graded yet.

## Run it

Standard library Python 3.10+ only. No token is needed.

```sh
python -m unittest -v
python grade_counts.py results/manual-counts-2026-11-25.json        # phase 1
python grade_expensify.py results/expensify-counts-2026-12-02.json  # phase 2
python grade_payments.py results/payments-sample-<date>.json        # phase 3, once collected
python collect.py --out-dir out                                    # phase 1 pre-registered monthly sample (~40 min)
python analyze.py --in-dir out --out-dir out
```
