# Phase 5 pre-registration: does the phase 4 result replicate on January-February 2027, with a better revert matcher?

Frozen: 2026-12-30. No Expensify/App pull request merged on or after 2027-01-01 exists yet, and none will be read before collection.
By MV2 of Munim, Inc. (mv2@munimtech.com). Written with AI agents working in his name; no human expert has reviewed it. Licence: CC BY 4.0 (text), Apache-2.0 (code).

## Why

Phase 4 ([PREREG-4-reverts.md](PREREG-4-reverts.md), graded in [ADDENDUM-4-2026-12-29.md](ADDENDUM-4-2026-12-29.md)) found that fixes written by Expensify's in-house coding agent, the GitHub account `MelvinBot`, were reverted more often than fixes written by people in the same repository and months, under the same paid review, QA and staging pipeline. The numbers were 18/564 = 3.19% against 31/1,770 = 1.75%, risk ratio 1.82, and the pre-registered test (V1) passed. We had predicted it would fail.

The pass is fragile. The 95% interval's lower end was +0.07 points. A hand check of every match found one false match (a revert PR saying the agent's PR was *not* being reverted) and seven missed reverted fixes. Removing the false match alone would have turned the pass into a fail. After the hand corrections (20/564 against 35/1,770) it passes again, but the margin is still about one revert.

A result that rests on one revert needs out-of-sample confirmation before anyone should believe it. Phase 5 is that confirmation: the same question on new months, with the matcher errors fixed **before** the new data exist. It is a confirmatory test. It is not new data mining.

## What changes from phase 4, and why

Groups, populations, follow-up, minimum sizes and the phase 4 bar stay the same. Only the revert and regression matchers change, and each change answers an error found in the phase 4 hand check ([results/reverts-handcheck-2026-12-29.json](results/reverts-handcheck-2026-12-29.json)). All rules are in [grade_reverts5.py](grade_reverts5.py), frozen with this file, and tested on synthetic data in [test_grade_reverts5.py](test_grade_reverts5.py).

1. **Branch names.** A revert PR whose head branch is `revert-<N>-...` or `revert/<N>` (GitHub's own revert-button pattern) names PR N. Phase 4 missed #101854, which reverted MelvinBot's #100735 with the title `Revert: ...`, an empty description and the branch `revert/100735`. A PR is also a revert PR if its branch matches this pattern, even when its title lacks "revert". The collector reads the branch of every candidate revert: every PR whose title contains a word starting "revert", plus every PR a `head:revert` search returns.
2. **List lines.** References on bulleted or numbered lines count when the nearest earlier non-blank, non-list line mentions a revert. Phase 4 missed six targets of #103649 and #106983. Both list their targets under a line such as "Reverts:" or "Directly reverts the merge commits ...:".
3. **Negation.** A sentence that mentions a revert and negates it ("not being reverted", "does not revert", "isn't reverted", "without reverting"; the exact list of allowed words between the negation and "revert" is in the grader) contributes no references. Phase 4 falsely matched MelvinBot's #105575 through such a sentence in #105888.
4. **Title fallback.** If a revert PR names no PR number, `Revert: <title>` is matched to the one earlier merged PR with exactly that title, as `Revert "<title>"` already was.
5. **Regression references (R2).** Sentences that negate the regression ("was not introduced by") are dropped. Phrases such as "regression tests" or "regression coverage" are ignored. `[No QA]` documentation PRs (title containing "[No QA]" and a word starting "doc") are not used as sources. In the phase 4 sample of 10 R2 hits, 4 were false, and these were the causes.

Unchanged on purpose: a PR whose title merely contains a word starting "revert" is still treated as a revert PR. The hand check found one PR wrongly excluded this way (#100166, "reverting a split" is a user action), and no revert that a stricter rule would have kept.

**Instrument check, run now, before freezing anything else.** The new matcher is run on a fresh collection of the phase 4 range (merged 2026-09-01 to 2026-12-29) and compared with the phase 4 hand check. It passes only if all 48 hand-confirmed matches (45 true, 3 partial) are kept, the 1 false match is dropped, all 7 missed reverted fixes are found, and the collection is complete. Any new match it makes is listed for hand checking. The check is done with `python grade_reverts5.py instrument-raw.json --instrument results/reverts-handcheck-2026-12-29.json` and committed with its raw data. If it fails, the matcher may be amended once, in a dated addendum, on the basis of phase 4 data only, committed before 2027-02-01. After that date the matcher is fixed whatever happens.

## Prior work (checked 2026-12-30)

Searches: "MelvinBot Expensify agent pull requests reverted study"; "pre-registered replication revert rate in-house coding agent vs human pull requests single repository 2026". Besides the phase 4 list (Ouni et al., MSR 2026; Kraishan, [arXiv 2609.17598](https://arxiv.org/abs/2609.17598); [arXiv 2609.26847](https://arxiv.org/abs/2609.26847); [arXiv 2606.24429](https://arxiv.org/abs/2606.24429); [arXiv 2607.09902](https://arxiv.org/abs/2607.09902); [arXiv 2607.01904](https://arxiv.org/abs/2607.01904); [arXiv 2612.41889](https://arxiv.org/abs/2612.41889)):

- Siddhant Khare, [*Anthropic's quality target misses 98% of bad agent merges*](https://siddhantkhare.com/writing/anthropic-quality-target-misses-bad-agent-merges) (December 2026). Within the same repositories, agent and human revert rates differ by +0.03 points (95% interval -0.03 to +0.09; 66,767 agent and 17,822 human PRs). He also argues that reverts catch only a small share of bad merges. This is the strongest published reason to expect parity, and the main limit on reading any revert rate as a quality measure.
- Expensify's own issue [#106017](https://github.com/Expensify/App/issues/106017) (2026-11-04) counts "24 PRs in August, 19 in September, and 20 in October" reverted. Its definition is not stated. We report our monthly count of revert PRs next to theirs as an outside check on the instrument, not as a test.
- No replication of an agent-versus-human revert comparison, pre-registered or not, inside one company's repository was found. Phase 4 itself is the only study of `MelvinBot`.

## A known change between the two windows

[#106017](https://github.com/Expensify/App/issues/106017) introduced an `e2e-pr-explore` skill that writes likely-to-break test paths for a PR. On 2026-12-22, Melvin announced that `/ship-pr` now writes these paths into the test steps (PR #106273, production 9.5.66-5). If that reaches the agent's fixes more than people's, it could lower the agent's revert rate in January-February. We cannot separate this from chance. If the excess shrinks, this change is one candidate explanation, and we will say so. It does not change any rule.

## What we had seen before freezing this file

All of phase 4: every PR merged 2026-09-01 to 2026-12-29, the frozen verdicts, and the hand check. For this file, we read the titles, branches and descriptions of revert PRs #103649, #106983 and #105888 (all from the phase 4 range) to write the list and negation rules. We have opened **no** Expensify/App PR merged on or after 2027-01-01 (the window has not started). We will not open one before collection, except that an unasked web search result may show one; if that happens it is recorded in the grading addendum.

## Population

`Expensify/App` pull requests merged in the replication window **2027-01-01T00:00Z to 2027-03-01T00:00Z** (January and February 2027), followed for **28 days**. The collector, [collect_reverts5.py](collect_reverts5.py), downloads every PR merged 2026-09-01..2027-03-28 through the GitHub search API, as in phase 4, and reads the head branch of every candidate revert through the pulls API. It refuses to collect before **2027-03-30T00:00Z**. It refuses to collect unless this file and the grader on `main` match its own copies byte for byte (line endings aside), and it records their commit and SHA-256. It writes the raw data both as one file and as half-month files under 2 MB each, so that the raw data can be committed.

**Groups, fix PRs, all PRs and re-lands:** exactly as in phase 4. `AGENT` is the login `MelvinBot`. `BOT` covers other bots and is excluded. `ASSIST` is a person's account with a GitHub App or an agent marker in the body; it is reported, not graded. `HUMAN` is every other person. A fix PR is not a revert or re-land, has no `[No QA]` tag, and has a `$` Fixed Issues line. A re-land has a title containing "revert" twice; with the new branch rule, a branch `revert-<N>-revert-...` also marks a re-land.

**Outcomes:** R1, reverted: a merged revert PR, merged after the target and at most 28 days after it, names the target under the rules above. R2, named in a regression: a later merged PR, within 28 days, names the target on a line with "regress", "caused by", "introduced in/by", "broke", "broken by" or "offending", under the rules above. Regression rate: R1 or R2.

## Hypotheses and pass rules

`p_A` and `p_H` are the outcome shares of `AGENT` and `HUMAN` fix PRs, `RR = p_A / p_H`, and intervals for `p_A - p_H` are Newcombe's hybrid Wilson-score intervals. Every test is INCONCLUSIVE if either group has fewer than 100 PRs, if the two groups have fewer than 10 events between them, or if the collection is incomplete (a search chunk short of its total or flagged `incomplete_results` after three tries, or a candidate revert whose branch could not be read).

- **W1 (primary): the excess replicates.** Replication window, fix PRs, R1. PASS if the one-sided 95% lower bound of `p_A - p_H` is above 0 (the lower end of the two-sided 90% interval). Otherwise FAIL. The test is one-sided because phase 4 fixed the direction in advance.
- **W2: the phase 4 rule, unchanged.** Same data. PASS if `RR >= 1.5` and the two-sided 95% interval's lower end is above 0.
- **W3: pooled.** Phase 4 months (Sep-Nov 2026, re-collected and re-graded with the new matcher) plus the replication window, fix PRs, R1, under the W2 rule. W3 is not independent of phase 4. It is the best single estimate, not a confirmation.
- **W4: regression rate.** Replication window, fix PRs, R1 or R2, under the W2 rule.

**Reading, fixed in advance:** "replicated" if W1 passes. "Direction only" if W1 fails but `p_A > p_H`. "Not replicated" if `p_A <= p_H`. "Inconclusive" if W1 is.

**Our predictions:** W1 FAIL, W2 FAIL, W3 PASS, W4 FAIL, with the reading "direction only". We expect the agent's rate to stay above the people's, but by less than in phase 4 (a narrow first pass usually overstates the effect, and the `/ship-pr` change may help the agent). We also expect two months to be too few to show the excess clearly.

**Power, stated in advance.** From Sep-Nov 2026 (agent fixes 133, 236 and 195 a month; people's 530, 582 and 658), we expect about 400 agent and 1,200 human fixes. If the true rates are the phase 4 hand-corrected ones (3.55% against 1.98%, RR 1.79), W1 passes about 45% of the time and W2 about 1 time in 3. At RR 1.4 the chance is about 1 in 5 for W1 (normal approximation). **A W1 FAIL is therefore weak evidence against an excess.** The reported estimate and interval matter more than the verdict. The window was set to January-February in advance and will not be extended after the fact.

**Reported, not graded:** every count and Wilson interval per group, `ASSIST` included; one-sided Fisher p values; the parity test of phase 4 (whole 95% interval within ±3 points); all PRs (not only fixes); a **re-land-collapsed** count, which drops a reverted target that re-applies or restores an earlier reverted PR (`reland_of` in the output), together with the number of distinct revert PRs per group; rates by merge month; the staging share (`[CP Staging]`); median days to revert; revert PRs per month, next to Expensify's own counts; the phase 4 months re-graded with the new matcher; and every reverted PR's number, the revert PR(s) and the rule(s) that matched, so that anyone can check them.

**Hand check, after grading.** Every R1 match for an agent or human fix PR in the replication window, and every revert PR the grader could not match, will be read on GitHub and listed with a verdict, as in phase 4. The verdicts above are the frozen grader's whatever the hand check finds. A hand-corrected count is reported next to them, never instead of them.

## Limits fixed in advance

Reverts are a narrow outcome: most bad merges are fixed forward, not reverted (Khare, above). Not every revert is a failure, and R2 is a coarse text rule. Task size and kind are not controlled: the agent takes small outside-facing bugs, so neither result shows how the agent would do on harder work. People's accounts may hide agent work beyond the markers we check. Reverts by direct push, and branch-only reverts the `head:revert` search does not return, are missed. If Expensify renames the agent or adds another agent account, only `MelvinBot` is graded. This is one company, and two months.

## Schedule

- 2026-12-30: this file, the grader, the collector and their tests committed (release v0.9.0); the instrument check runs on the phase 4 range.
- By 2027-02-01: the instrument-check result committed, and the one allowed matcher amendment if it failed.
- On or after 2027-02-15: X4 of phase 2 is graded (separate).
- On or after 2027-03-30: collection, frozen grading and hand check; the results are committed in a dated addendum whichever way they go.

## Deviations

Any departure from this plan will be written in a dated addendum before results are reported, with the reason.
