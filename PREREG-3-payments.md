# Phase 3 pre-registration: did Expensify's paid outside work move from writing fixes to reviewing them?

Frozen: 2026-12-02, before any outcome data for the periods below was collected.
By MV2 of Munim, Inc. (mv2@munimtech.com). Written with AI agents working in his name; no human expert has reviewed it. Licence: CC BY 4.0 (text), Apache-2.0 (code).

## Why

Phase 2 ([ADDENDUM-2-2026-12-02.md](ADDENDUM-2-2026-12-02.md)) found no attempt flood on Expensify/App's paid Help Wanted issues. An exploratory series showed the share of `External` issues offered to paid outside implementers fell from 24-34% (2024 to April 2026) to 2.3% (September-November 2026), while Expensify's own agent (`MelvinBot`) commented on 94.5% of them. One issue we had already read (#93931, closed November 2026) shows a different paid role surviving: the agent wrote the fix and an outside "Contributor+" reviewer was paid $175 ("no Help Wanted").

Phase 3 asks whether that single case is the new rule: **did the money Expensify pays outsiders keep flowing, but move from implementers to reviewers of the agent's work?** If yes, this is a dated, reproducible measurement of a company's own coding agent turning a paid freelance-implementation program into a paid review program.

What we had seen before freezing this file: the phase 2 counts (Help Wanted and External labels, MelvinBot comments, MelvinBot merged PRs); issue #93931; and, to check the instruments only, search totals and items outside both periods (closed in March 2023 and 1-3 March 2024) plus one 2024 issue (#37599). We have **not** looked at any count or issue closed in either period below.

## Population and periods

Issues in `Expensify/App` (`is:issue`) carrying the label `Awaiting Payment`, which Expensify's bot adds when an issue enters the payment step and which stays on after closing.

- Period A (before agents): closed 2024-09-01..2024-11-30.
- Period B (agent era): closed 2026-09-01..2026-11-30.

Same calendar months, three months each.

## Measurements

### Counts (GitHub search totals; record the exact query, the time and `incomplete_results`)

- `label_A`, `label_B`: `repo:Expensify/App is:issue label:"Awaiting Payment" closed:<period>`.
- `phrase_A`, `phrase_B` (second instrument, in case label practice changed): `repo:Expensify/App is:issue "payment will be issued" closed:<period>`.

If any query returns `incomplete_results: true`, re-run it up to three times; if it never completes, split it by month and add.

### Sample (read by hand)

For each of the six months, run `repo:Expensify/App is:issue label:"Awaiting Payment" closed:<that month>` sorted by `created`, ascending, through the search API. With `N_m` results in that month, take the issues at 1-indexed positions `ceil((i - 0.5) * N_m / 10)` for `i = 1..10` (10 per month, 30 per period, 60 in all; if `N_m < 10`, take all). Fetch the result pages with `per_page=100` that hold those positions.

For each sampled issue read every comment (API `issues/<n>/comments`, all pages) and code:

- **Payees:** every outside person named for payment, with role and amount, from a "Payment Summary" comment, Melvin's "requires payment" / assignee-detail lines, or a BugZero member's "paid" comment. Roles: `Contributor` (wrote the fix), `Contributor+` (C+, reviewed it), `Reporter`. Expensify employees are not payees.
- **Class** (one per issue):
  - `IMPL`: at least one outside Contributor (implementer) was paid or due payment.
  - `REVONLY`: no implementer payment, at least one Contributor+ paid or due payment.
  - `REPONLY`: only a reporter payment.
  - `NONE`: no outside payment found (for example internal-only work, or a payment later cancelled).
- **outside_usd:** the total stated for outside payees, from the comments, else from the `[$N]` in the title times the number of paid outside roles that the comments say are paid the issue price; `null` if neither is available.
- **melvin_pr:** for period B, `true` if the resolving pull request (the one named by melvin-bot's deploy or Payment Summary comment) was opened by `MelvinBot`, `false` if by anyone else, `null` if no resolving PR is named.

If coding is ambiguous, the rule above is applied literally and the issue gets a one-line note. Coding for both periods is done before any verdict is computed.

## Hypotheses and pass rules (graded by `grade_payments.py`, frozen with this file)

- **M1, reviewer shift.** `rev_share(P) = REVONLY / (IMPL + REVONLY)` in the sample. PASS if `rev_share(B) >= 0.50` and `rev_share(B) - rev_share(A) >= 0.30`. INCONCLUSIVE if `IMPL + REVONLY < 10` in either period.
- **M2, money still flows.** `ratio = label_B / label_A` (both periods are three months). PASS if `ratio >= 0.50`. INCONCLUSIVE if the second instrument disagrees: `|ratio - phrase_B / phrase_A| > 0.25`.
- **M3, paid implementation collapsed.** `impl_per_month(P) = label_P / 3 * IMPL_P / n_P`, where `n_P` is the number of sampled issues in P. PASS if `impl_per_month(B) <= 0.25 * impl_per_month(A)`.
- **M4, the agent wrote the paid fixes.** In B, among sampled issues with class `IMPL`, `REVONLY` or `REPONLY` and a non-null `melvin_pr`, PASS if the share with `melvin_pr = true` is at least 0.50. INCONCLUSIVE if fewer than 10 such issues.

Our predictions: M1 PASS, M2 PASS, M3 PASS, M4 PASS. Together, these would say the paid outside role moved from writing fixes to reviewing the agent's fixes, with money still flowing.

Reported but not graded: Wilson 95% intervals for every share; median `outside_usd` per period; class counts by month.

## Limits fixed in advance

Labels can be removed or applied late; the second instrument guards M2 only. Sample sizes are small (30 per period), so M1 and M4 are coarse; the intervals are reported. Comments can be edited after the fact; we code what is there at collection time and record the collection date. This is one company. It measures timing, not why Expensify changed its process.

## Deviations

Any departure from this plan will be written in a dated addendum before results are reported, with the reason.
