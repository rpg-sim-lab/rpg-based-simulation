---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE
phase: done
date: 2026-12-27
tags: [testing]
---

# TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE

## Title
The test of a newborn's inherited traits waits for a birth by chance

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
`test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range` checks that a newborn's traits are a blend of its parents'. To get a newborn it runs one world (frontier_living_world, seed 42) for 3000 ticks and hopes for a birth. It fails with "frontier_living_world must produce at least one real two-parent birth within 3000 ticks".

Two things make its answer chance:
- one seed: any change of the world can move the births of that seed past tick 3000 or to none;
- the kernel runs with the live load governor, so the speed of the host can change the run.

Measured 2026-12-27 with the governor pinned, main 64421f78f against the branch of TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE (4ac831eb9), two-parent births within 3000 ticks:

| seed | main | branch |
|---|---|---|
| 42 (the test's) | 0 | 0 |
| 43 | 11 | 14 |
| 44 | 11 | 10 |
| 45 | 8 | 15 |
| 46 | 9 | 4 |
| 47 | 4 | 0 |
| all | 43 | 43 |

So the test would be red on main too with the governor pinned. Without the pin it was red twice on that branch and green once with the branch's rules switched off; main itself was not run without the pin.

2027-01-01 (testing-planner, agreed with rpg-planner): testing takes this ticket. The checks of the young were restated by #1529 (a birth gift, its rank the young's own roll or what a parent can hand on) and stay as they are. `tests/mechanic_scenarios/test_a_child_takes_after_a_parent.py` already bears young from a staged pregnancy, so this test covers what comes before it: a pair conceives, carries and bears through the real kernel.

## Scope
1. Stage the birth: two grown, fed, healthy bodies of one kind beside each other through the real kernel, pinned governor, until the young is born; at least two kinds, one of them not a person. Then the same checks of the inherited traits as today.
2. Control: two bodies that cannot have young (one of them a child) give none in the same time.
3. Take the test's row out of `tools/test_architecture/slow_known_reds.yaml`.

## Out of Scope
- Another seed or a longer run to turn the test green.
- Any change of the birth rules or rates.

## Acceptance Criteria
- [x] The test does not depend on a birth by chance or on the speed of the host.
- [x] The checks of the inherited traits are unchanged.

## Related Tickets
- TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE (found there)
- TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE (the same fault in another test)

## Related Docs
- docs/mechanics/05_world_evolution.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE/plan.md

## Related Code Areas
- tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py
- tests/helpers/scenario.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A red says nothing about inheritance, and a green needs luck.

## Approach
One staged scene instead of a long run of a whole world.

The new scene is its own file, `tests/mechanic_scenarios/test_a_staged_pair_conceives_and_bears_young.py`, built with `run_scenario` or `run_with_control` (`tests/helpers/scenario.py`: pinned governor, sequential executor). The old slow test leaves its file; the migration threshold test there stays.

- **Conception without luck and without a changed rate.** The draw of a conception check depends only on seed, tick and the mother's number. The scene asks that same draw for the first check, after a fixed start, at which the staged mother passes the chance of her kind, and starts the world shortly before it. A later change of the rate in the data then only moves the start.
- **The pair**: grown, past any birth interval, fed, healthy, a few tiles apart, no enemy near. People also need the bond their mate gate asks for. Each parent has a birth gift with a rank.
- **What is asserted**: the pregnancy is on the mother after that check, names the father and ends after the kind's own time; then the young are born, with both parents named; then the checks of the gift as the old test has them.
- **Control**: the same pair, same start, but the mate is a child: no pregnancy and no young in the same time.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
- One scene per kind (`human` with a bond, `wolf` with none), built with `run_with_control`. The start is one tick before the first births check from tick 600 at which the mother's own draw (`births.BIRTH_DRAW_SUB_ID`) passes the chance in the catalog. No chance, rate or time is patched.
- The pair has no food placed: starving takes 6000 ticks from the starving line (`src/engine/starvation.py`), longer than the carrying time.
- Added beyond the old test: every young of the litter is checked, not only the first; the litter size and the birth tick are asserted.
- The corpus test file no longer has an `extra_slow` test; its migration threshold test gained a return annotation and a docstring for ruff.
- `search_docs` failed in this run (its lock file is on a read-only file system), so the context scan used file reads and grep.

## Test Summary
- Queued check q1448 on 2e5f74b0d9: tests 338 passed, mypy passed. Paths: the new scene, `test_a_child_takes_after_a_parent.py`, the corpus test file, `test_slow_regression_report.py` and `tests/static`.
- The first run (q1447, on 348e953aa2) passed the same 338 tests and failed mypy on four typing errors in the new file; they are fixed.
- ruff passed on the changed test files.
- Final check q1457 on a44dd356cc, both tickets together: 342 passed, mypy clean on the two test files.

## Files Changed
- `tests/mechanic_scenarios/test_a_staged_pair_conceives_and_bears_young.py` (new)
- `tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py` (old birth test removed)
- `tools/test_architecture/slow_known_reds.yaml` (its row removed)

## Completion Summary
The long wait for a birth by chance is replaced by a staged scene: a human and a wolf pair conceive, carry and bear through the real kernel, with a child as the mate for the control. The start is found from the mother's own draw, so neither luck nor the speed of the host decides. The checks of the young's birth gift are the ones of the old test. No game rule or rate changed.

Known limit: a played world no longer has a test that asks for at least one birth; the stability score of the daily world report weighs births against deaths.
