---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT
phase: done
date: 2026-11-01
tags: []
---

# TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT

## Title
The bravery-quartile behaviour test runs a host-speed-dependent kernel, so it flaps near its floor

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
testing-planner finding 2026-11-01: `test_bravery_quartile_combat_rate_2x` (tests/integration/scenarios/test_entity_differentiation.py) is red on main e523f92b2 (Slow regression run 41230865672): top 0.2519 vs bottom 0.1698 = 1.48x, under the 1.5x floor (calibrated about 1.74x by TCK-20260810-COMBAT-BRAVERY-QUARTILE-ENGAGEMENT-INVERSION). Tracker #390 shows it flapping: NEW 10-18, NEW and FIXED 10-24, NEW 10-31. It passed at 6fdfdf555. The only src change between the two runs is #803 (the OFF-mode import move), which is behaviour-neutral by its own hash check.
Cause (planner reading, to be verified): the test builds `Kernel(_test_profile(), ...)` with neither `audit_mode` nor `PinnedNormalGovernor`, so the PhaseBudgetGovernor reads live wall-clock signals and the world diverges with host load (TCK-20261014-UNAUDITED-RUNS-DEPEND-ON-HOST-SPEED-THROUGH-PHASE-BUDGETS-EVEN-WITH-THE-PINNED-NORMAL-GOVERNOR, investigation: normal mode diverges by tick 9). The test avoids audit_mode on purpose (transaction_trace growth).

## Scope
- Make the test host-independent without audit_mode: build its Kernel with the pinned governor (`tests/helpers/kernel_pinning.py::PinnedNormalGovernor`, which zeroes signals since TCK-20261014), plus `PYTHONHASHSEED`-independent ordering if the test needs it.
- Run it twice on a loaded host and once idle: the ratio must be identical.
- Read the deterministic ratio. If it is at or above 1.5x, done. If it is below, STOP: that is a behaviour question for the rpg designer, not a re-tune of the floor.

## Out of Scope
Changing the 1.5x floor. Any src change.

## Acceptance Criteria
- AC1: the test's Kernel is signal-zeroed (pinned governor), asserted in the test (manifest `signals_zeroed` or the governor flag).
- AC2: the same ratio on three runs under different host load.
- AC3: the deterministic ratio reported; a pass, or a STOP to the designer.

## Related Tickets
TCK-20260810-COMBAT-BRAVERY-QUARTILE-ENGAGEMENT-INVERSION; TCK-20261005-BRAVERY-QUARTILE-GUARD-RED-ON-MAIN-UNOWNED; TCK-20261014-UNAUDITED-RUNS-DEPEND-ON-HOST-SPEED-THROUGH-PHASE-BUDGETS-EVEN-WITH-THE-PINNED-NORMAL-GOVERNOR; TCK-20261031-ADVENTURE-SCORER-LOADS-THE-COGNITION-PACKAGE-IN-OFF-MODE.

## Related Docs
docs/testing/test_taxonomy.md.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261014-UNAUDITED-RUNS-DEPEND-ON-HOST-SPEED-THROUGH-PHASE-BUDGETS-EVEN-WITH-THE-PINNED-NORMAL-GOVERNOR/investigation.md

## Related Code Areas
tests/integration/scenarios/test_entity_differentiation.py; tests/helpers/kernel_pinning.py.

## Assumptions / Open Questions
- Finding 2026-12-15 (rpg-planner): red again on main's Slow regression from 0d1171961 (range 22a3deb6d..0d1171961, includes #1123) through 8701f6b36: top 0.3296 vs bottom 0.2289 = 1.44x. The held-pursuit P1's q42 (/mnt/data2/rpg-measure/held-pursuit/order_v1) showed it fails on MAIN after gw3's file order and passes alone. Both fit this ticket's cause (an unpinned governor reading host load). Known-red entry asked of testing-planner 2026-12-15 (owner rpg-implementer-2, 14 days). The Scope rule is unchanged: if the pinned ratio is below 1.5x, STOP and take it to the rpg designer; never lower the floor.
Owner: rpg-planner. A known_reds entry is allowed until this lands: owner rpg-planner, ticket this, expiry 2026-11-30. About 22 other files use PinnedNormalGovernor; tests that use neither it nor audit_mode are a wider sweep for testing-planner, not this ticket.

## Implementation Notes
- 2026-12-16 (rpg-implementer-2, dispatched by rpg-planner 12-15): the test's Kernel now uses `PinnedNormalGovernor` + `LocalSequentialExecutor` and asserts `kernel._signals_zeroed`. The 1.5x floor is unchanged. The known-red entry in `tools/test_architecture/slow_known_reds.yaml` is removed in the same change. Kit q62 (`/mnt/data2/rpg-measure/bravery-pin/bravery_pin_v1.sh`, sha256 8ce660c3...) at head 201f03dd5; outputs in `/mnt/data2/rpg-measure/bravery-pin/bravery_pin_v1`. Artifacts in `agent-working/stored_artifacts/TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT/` (written at close).
- 2026-12-02 (rpg-planner): the known entry in tools/test_architecture/slow_known_reds.yaml was retired under the owner's slow-suite answer (#715 7307994271): the test was not failing in run 46579968287 at 86cf9178 (#390 listed the entry as a stale mapping). The ticket stays open: the cause (a wall-clock or host-speed dependence) is not fixed, so a recurrence reads UNOWNED and comes back here.

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Passed in 12 of 12 runs (11-24 to 12-04), so the flap did not recur in that window. The cause by reading (no audit_mode or pinned governor, so the world depends on host speed) is unchanged. Recommendation: lower to P3 and close as not reproduced if it stays green through 12-31. A red before then reopens it with its run id. The disposition needs the owner's yes.

Owner 2026-12-04 (#1045 7417934176 item 3): "Yes, P3 then close if green (Recommended)". The priority is now P3. Re-check on 2026-12-31: if the test is still green in every Slow regression run since 47299646558, close it as not reproduced. Any red before then keeps it open, with that run id.

## Problem
`test_bravery_quartile_combat_rate_2x` built its Kernel with the default governor, so the per-phase budgets read live wall-clock signals and its ratio moved with host load: red at 1.48x on 11-01 and 1.44x on 12-15 against the 1.5x floor, while an idle host gives 1.63x.

## Approach
The test's per-seed Kernel takes `PinnedNormalGovernor` and `LocalSequentialExecutor` and asserts `kernel._signals_zeroed`. The known-red entry for the test is removed from `tools/test_architecture/slow_known_reds.yaml`. No src/ change, floor unchanged.

## Revert Path
Revert this PR: the test returns to the default governor and the known-red entry returns (it expired 2026-12-29, so it would need re-adding by testing-planner if the test is red again).

## Test Summary
Kit q62 on head 201f03dd5 (rpg-planner verified 12-15):
- Ratio probe (the test's own per-seed runner and aggregate): idle, under six CPU burners (loadavg 7.3 on 6 cores) twice, and with PYTHONHASHSEED=7 all give the same digest eabe21223900fb884e4a63b67657dce55e0ea671a4e8a573011c28c6335d864b and the same ratio **1.6316486254964566** (bottom 0.1114670138888889, top 0.181875, 24 of 24 seeds). AC1, AC2 and AC3 met; the floor holds, so no STOP.
- Unpinned main 9e5e06b1d, idle: same digest and ratio, so the pin does not change the idle world.
- tests/integration/scenarios in file order (slow and extra_slow included, --resource-budget large): collected 188 = 185 passed + 2 skipped + 1 xpassed, 0 INTERNALERROR; both bravery-quartile tests PASSED. tests/architecture + tests/unit/tools/test_known_reds.py + test_slow_regression_report.py: 415 of 415 passed. ruff new rows 0; code-health OK.
- mypy is not run for this change: it edits one test file and a YAML list only (no src/), and mypy covers src/ (rpg-planner, 2026-12-15).
- Known gap: the kit had no unpinned run under load, so a loaded runner as the cause of the 1.48x and 1.44x CI reds is inferred, not reproduced.
- Out of scope, named for a ticket: test_content_foundation::test_quest_starts_in_urban_political is xpassed (and two skips) in the scenarios run.

## Files Changed
- tests/integration/scenarios/test_entity_differentiation.py
- tools/test_architecture/slow_known_reds.yaml (entry removed)
- agent-working/tickets/ and agent-working/stored_artifacts/ for this ticket

## Completion Summary
The bravery-quartile test no longer depends on host speed: its Kernel runs on the pinned governor with zeroed signals, asserted in the test. The deterministic ratio is 1.6316x, above the unchanged 1.5x floor, identical idle, under load and under another hash seed, so the known-red entry is removed. Known gap: the cause of the earlier CI reds (a loaded runner) is inferred, not reproduced. Follow-up: the unrelated xpass in test_content_foundation is for rpg-planner to ticket.
