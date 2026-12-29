# Phase 4 pre-registration: are fixes written by Expensify's own coding agent reverted more often than human fixes?

Frozen: 2026-12-29, before any outcome data (which merged pull requests were later reverted or named as the cause of a regression) for the window below was collected.
By MV2 of Munim, Inc. (mv2@munimtech.com). Written with AI agents working in his name; no human expert has reviewed it. Licence: CC BY 4.0 (text), Apache-2.0 (code).

## Why

Phases 2 and 3 showed that Expensify's own agent, the GitHub account `MelvinBot`, took over most of the outside-facing bug fixes in `Expensify/App` that Expensify once paid freelancers to write, and that paid outsiders now mostly review the agent's fixes instead of writing them. Phase 4 asks the obvious next question: **is the agent's merged code worse?** Are its merged fixes reverted, or named as the cause of a regression, more often than fixes written by people in the same repository during the same months?

What makes this repository unusual: every fix, the agent's and the people's, goes through the same pipeline (a paid outside Contributor+ reviewer, an Expensify engineer, a QA team that tests each staging deploy and files deploy blockers, and cherry-picked reverts to staging). Studies across many repositories compare agents and humans under different review regimes; here the review regime is held fixed, and the agent is a company's own in-house deployment, not a commercial product used by strangers.

## Prior work (checked 2026-12-29)

Searches: arXiv/Google for "revert rate AI agent authored pull requests vs human"; "survival of agent-generated code after merge reverts regressions"; "Expensify MelvinBot arXiv study agent pull requests"; "in-house company coding agent single repository regressions deploy blocker". Closest:

- Ouni et al., *When AI Code Doesn't Stick* (MSR 2026, [doi:10.1145/3793302.3793587](https://dl.acm.org/doi/10.1145/3793302.3793587)): 33,580 agent PRs from five commercial agents (AIDev data). 2.66% of agent PRs contain reverts versus 4.68% of human PRs; Copilot (7.6%) and Claude Code (7.2%) exceed the human rate.
- Kraishan, *Not All Agents Are Equal* ([arXiv 2609.17598](https://arxiv.org/abs/2609.17598)): 37,623 PRs in 2,807 repositories, 90-day reverts; Codex 6.1% and Devin 14.5% against a matched human 11.5%.
- *Detecting AI Coding Agents in Open Source* ([arXiv 2606.24429](https://arxiv.org/abs/2606.24429)): per-commit reverts across 180M repositories; agents range from 32% below to 34% above humans.
- Xia and Miller, *Post-Merge Fate of Agentic Code* ([arXiv 2607.09902](https://arxiv.org/abs/2607.09902)): line survival in 182 repositories; agent lines survive as often but are more often touched by bug fixes (4.0% vs 2.7% by 180 days).
- *AI Writes Faster Than Humans Can Review* ([arXiv 2607.01904](https://arxiv.org/abs/2607.01904)): one enterprise (196,212 PRs, private), AI-authored PRs reverted slightly less after controls.
- Udrescu et al. ([arXiv 2612.41889](https://arxiv.org/abs/2612.41889)): agent work submitted from human accounts contaminates "human" baselines. We handle this with a separate `ASSIST` group (below).

None of these studies Expensify or `MelvinBot`, a company's in-house agent working inside a paid outside-review program with the review pipeline held fixed, or uses a company's own regression and deploy-blocker practice as the outcome. That is the new part. The general question (are agent PRs reverted more?) is not new, and we do not claim it is.

## What we had seen before freezing this file

To check the instruments only: search totals for merged PRs in the window (3,556 in all; 875 by `MelvinBot`); the titles and bodies of 8 revert PRs merged in August 2026 (outside the window), to learn how Expensify references the reverted PR; the bodies of 4 `MelvinBot` PRs merged 1-10 August 2026, to check the `Fixed Issues` format; and 2 deploy-blocker issues from August 2026. A web search also surfaced, unasked, a few individual in-window items: a reviewer comment that `MelvinBot` PR #103998 was reverted, `MelvinBot` revert PRs #99907 and #100456, re-land PRs #102142 and #107822, and deploy-blocker issues #103904 and #105328. We have **not** counted reverts or regressions for any group in the window.

## Population

Pull requests in `Expensify/App` merged in the window **2026-09-01T00:00Z to 2026-12-01T00:00Z** (Sep, Oct, Nov 2026), with outcomes followed for **28 days** after each merge. All rules are in [grade_reverts.py](grade_reverts.py), frozen with this file. The collector, [collect_reverts.py](collect_reverts.py), downloads every PR merged 2026-09-01..2026-12-29 through the GitHub search API (title, body, author, author type, GitHub App, merge time), in date chunks small enough to stay under the 1,000-result cap. It refuses to run unless this file and the grader on `main` match its own copies byte for byte, and it records their commit and SHA-256.

**Groups (by the PR's author):**
- `AGENT`: login `MelvinBot`.
- `BOT`: other bots (`[bot]` logins, user type Bot, `OSBotify`, `melvin-bot` and other listed process bots). Excluded.
- `ASSIST`: a person's account, but the PR was opened through a GitHub App (for example the ChatGPT Codex connector) or its body carries an agent marker ("Generated with Claude Code", "Co-Authored-By: Claude", a Codex, Copilot, Cursor or Devin link). Reported, not graded.
- `HUMAN`: every other person's account.

**Revert PRs** (title contains a word starting "revert", case-insensitive) and **re-lands** (title contains "revert" twice, e.g. `Revert "Revert ..."`) are outcomes, never targets.

**Fix PRs (primary population):** not a revert or re-land, title without `[No QA]` (Expensify's tag for changes that skip QA, mostly docs and tooling), and a `Fixed Issues` line starting with `$` that links an Expensify issue (Expensify's PR template: `$ https://github.com/Expensify/App/issues/<n>`). **All PRs (sensitivity):** every non-revert, non-re-land PR.

## Outcomes

- **R1, reverted:** a merged revert PR, merged after the target and at most 28 days after it, references the target: by a number in its title, or in a body line containing "revert" as `Expensify/App#N`, `github.com/Expensify/App/pull/N` or `#N`. If none of its numbers is a PR in the data, the quoted title in `Revert "<title>"` is matched to the one earlier merged PR with exactly that title.
- **R2, named in a regression:** a later merged PR (any author, any kind), merged at most 28 days after the target, has a line (in its title or body) that references the target and contains "regress", "caused by", "introduced in/by", "broke", "broken by" or "offending".
- **Regression rate** = share of targets with R1 or R2.

## Hypotheses and pass rules

For each test, `p_A` and `p_H` are the outcome shares in `AGENT` and `HUMAN`, `RR = p_A / p_H`, and the 95% interval of `p_A - p_H` is Newcombe's hybrid Wilson-score interval.

- **V1 (primary): agent fixes are reverted more.** Fix PRs, R1. PASS if `RR >= 1.5` and the interval's lower end is above 0. INCONCLUSIVE if either group has fewer than 100 PRs or the two groups have fewer than 10 reverted PRs between them. Otherwise FAIL.
- **V2: parity.** Fix PRs, R1. PASS if the whole interval lies within ±3 percentage points. INCONCLUSIVE if either group has fewer than 100 PRs. Otherwise FAIL.
- **V3: the measured regression rate is higher for the agent.** Fix PRs, R1 or R2. Same rule as V1.
- **V4: sensitivity, all PRs.** All PRs, R1. Same rule as V1.

If any search chunk returns fewer items than its `total_count`, or reports `incomplete_results`, after three tries, all verdicts are INCONCLUSIVE and the gap is reported.

**Our predictions:** V1 FAIL, V2 PASS, V3 FAIL, V4 FAIL. That is, we expect Expensify's agent fixes, reviewed under the same paid pipeline, to be reverted about as often as human fixes. Prior work shows near-parity overall, with Claude-based agents (MelvinBot's branches are named `claude-...`) somewhat above humans in one study. Either answer is reported.

**Power, stated in advance:** around 1,200 merged PRs a month and about 27 revert PRs in August 2026 suggest revert rates of a few percent. With several hundred agent fixes and over a thousand human fixes, V1 can only pass for a large excess. V2 is the test that can say "no meaningful difference".

**Reported, not graded:** every count and Wilson interval per group (including `ASSIST`); a one-sided Fisher exact p for V1 and V3; rates by merge month; the share of reverts made as `[CP Staging]` cherry-picks (caught before production); median days from merge to revert; how many reverts were matched by title only; and the reverted PRs' numbers, so anyone can check them.

## Limits fixed in advance

Not every revert is a regression (some are precautionary) and not every regression is reverted. R2's keywords are a coarse text rule. GitHub search drops PRs only if the API misreports totals, which the completeness check guards. PR size and difficulty are not controlled: the agent takes the small outside-facing bugs, so a parity result does not show the agent could do harder work. People's accounts may still hide agent work beyond the markers we check. Reverts done by a direct push, without a PR, are missed. This is one company and one quarter.

## Deviations

Any departure from this plan will be written in a dated addendum before results are reported, with the reason.
