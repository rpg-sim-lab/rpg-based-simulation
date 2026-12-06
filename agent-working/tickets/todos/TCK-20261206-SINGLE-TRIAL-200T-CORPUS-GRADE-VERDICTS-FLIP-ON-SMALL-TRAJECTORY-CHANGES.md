---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES
phase: open
date: 2026-12-06
tags: [testing, corpus, calibration, determinism]
---

# TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES

## Title
Single-trial 200t corpus grade verdicts flip on small trajectory changes: measure the spread and propose a trial count, tolerance or anchor shape per row

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P1

## Request Summary
The escorts gate re-run (rpg-planner-ubuntu, #1045 7453086617; second addendum 7453104380) moved 4 caravan bodies per cell at t0 and nothing else. It flipped 7 of 11 single-trial grade verdicts on the 7 caravan worlds: 5 failures became passes and 1 pass became a failure. Pillars swung widely, for example generated_frontier_3_42 s123 INFORMATION from 0.58 to 3.89. A pass or a fail on these rows therefore says little about whether the row is right, and an anchor taken from one run pins one trajectory.

Since TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE, the stability tests run one trial under `audit_mode`, and two isolated same-sha runs per key were identical (81 of 81; `docs/testing/regression_policy.md` §11b). So the problem is sensitivity to legitimate small changes, not run-to-run noise. Per baseline_change_policy rule 7, a tolerance widened to absorb noise is a measurement problem, so the shape of the guard has to come from measured spread, not a guess.

Ruling for the escorts rows: rpg-planner, #1045 7453327418. testing-planner shaped the proposal with rpg-planner on 2026-12-06.

## Scope
1. **Determinism check first** (rpg-planner's ask, 7453327418). The `test_frontier_living_world_seed42_200t_social_grade_stability` docstring records same-seed trials that differ (16.98/21.31/17.56, then 24.985/20.515/32.53). Establish whether those differences come from the pre-audit-mode throttle (by design, now gone), from per-trial seeds or worker order, or from a determinism leak.
   - Run 2 isolated same-sha processes of that key under `audit_mode` and compare every pillar.
   - Identical: record that the docstring describes pre-§11b behaviour. Its wording is a follow-up for the test file's owner.
   - Different: stop. Report the diff to rpg-planner as an RPG determinism defect, not a tolerance question.
2. **Perturbation spread.** For each of the 11 grade tests on the 7 caravan worlds, on main, measure every pillar under K small perturbations that keep the world's design. Candidates are neighbouring seeds and a one-tick start offset; the plan picks the perturbation and K and states the host cost.
   - Runs go only in a host slot given by rpg-planner or ubuntu, RPG first, under an S9.
3. **Per-row proposal**, from the measured spread. For each row, choose one:
   - one trial as now;
   - a K-seed mean anchor;
   - a tolerance derived from the spread;
   - a grade band.
   State the CI time each option costs. This is an owner ask through lead-planner-u24, with the numbers. No test, anchor or tolerance changes before the owner says yes.
4. **Own the FLW s42 SOCIAL known red** while this ticket is open: `tests.unit.worldassembly.test_corpus_diversity::test_frontier_living_world_seed42_200t_social_grade_stability`, `kind: broken`, owner testing-planner, expiring 2026-12-31. The entry rides the escorts PR as a hunk testing-planner reviews (owner ask (a)).

## Out of Scope
- Re-anchoring any row. rpg-planner and the owner rule on moved values.
- Moving the other 3 rows that fail after the fix away from their owner-approved owners:
  - GF3_42 s123 and urban selfmodel_probe s42 stay under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT;
  - FE s123 stays under TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK, since its PROGRESSION move is a real levelling change (rpg-planner 7453327418).
- Retiring any entry on a single-trial pass (owner ask (b)). The 5 rows that pass after the fix keep their entries until their own tickets close or 2026-12-31.
- Fixing an RPG determinism leak. If one is found it goes to rpg-planner.

## Acceptance Criteria
- [ ] AC1: the determinism check result is recorded, with run ids and a pillar-by-pillar diff. If a leak is found, it is reported to rpg-planner with a ticket id.
- [ ] AC2: a spread table for the 11 rows: every pillar, K perturbations, min/max/mean against the anchor and the current tolerance, under a sealed run with S9 ids.
- [ ] AC3: the per-row proposal and its CI cost, sent to the owner through lead-planner-u24; the answer's comment id is recorded here.
- [ ] AC4: the FLW s42 entry is on main under this ticket (escorts PR), or this ticket records why it is not.
- [ ] AC5: before 2026-12-31, either the owner-approved test changes are dispatched as their own ticket, or the entry's re-date is asked for.

## Related Tickets
- TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD (the escorts fix whose re-run showed this)
- TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE (single trial, audit-mode anchors)
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
- TCK-20261205-THE-FOUR-CORPUS-REDS-FILED-AS-FLAKY-ARE-RE-OWNED-AS-BROKEN
- TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS (urban s123 500t COGNITION: passes after the fix, entry kept)

## Related Docs
- `docs/testing/regression_policy.md` §11b
- `docs/plans/test_architecture/reference/baseline_change_policy.md` (rule 7)
- `docs/simulation_quality/eval_matrix_results.md` (the earlier trial-to-trial conversions)

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE/`

## Related Code Areas
- `tests/unit/worldassembly/test_corpus_diversity.py`
- `tools/test_architecture/slow_known_reds.yaml`
- `tools/test_architecture/simq_reanchor.py`

## Assumptions / Open Questions
- Evidence comes from ubuntu's sealed re-run (seal caafc350…, rerun.md e9b58691…), as relayed by the ubuntu lead. testing-planner has not re-read the raw files.
- K, the perturbation and the host belong to the plan. The cost goes in the S9 ask.

## Durable state, lifecycle and clocks
The FLW s42 entry expires on 2026-12-31. AC5 forces a decision before then.

## Problem
A single 200-tick run per row flips its verdict whenever any small change moves the trajectory. So reds and greens on these rows carry little signal, and anchors pin one trajectory.

## Approach
Rule out a determinism leak, measure the spread under small perturbations, then let the owner pick each row's guard shape from the numbers.

## Revert Path
Doc and ticket only until AC3. A later test change is reverted on its own.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
