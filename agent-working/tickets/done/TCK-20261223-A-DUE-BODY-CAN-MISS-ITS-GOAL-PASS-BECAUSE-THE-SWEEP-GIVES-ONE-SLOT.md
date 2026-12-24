---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT
phase: done
date: 2026-12-23
tags: [strategy]
---

# TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT

## Title
A body whose goal pass is due can miss it many times in a row, because the background sweep gives one slot and does not look at who is due

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src 1-150; layers 1

## Request Summary
Found by the town-defence step A diagnosis (host job q302, 2026-12-23, output `/mnt/data2/rpg-measure/lib/host_runs/q302/console.log`). The integration case with a hungry blacksmith (body 13) gives it no hunger project on the step A head, and does on main.

Measured: body 13's goal pass is due on ticks 7, 27, 47, 67, 87 and 107. On main c43df02e0 it was in the strategic work queue on 3 of those 6 ticks; on head 39f9389fc on 0 of 6. The queue held about 20 urgent bodies against a budget of 10, and the sweep gave exactly one slot on each due tick.

So main has the weakness too, and which body is missed depends on who else is in the queue.

## Scope
- `StrategicWorkQueue.build` (`src/systems/strategic_systems/work_queue.py`), tier 7 only: a body whose goal pass is due this tick is served before one whose pass is not, and the rotation reaches every due body within a stated number of its own due ticks.
- State that bound in the plan, in terms of the number of due bodies and the slots given, and test it.

## Out of Scope
- The urgent tiers 1 to 6b, their order and their thresholds (hunger over 80 included).
- The budget values and the cadence values.
- Any change to the test that is red on step A, or to its expectation.

## Acceptance Criteria
- [x] A unit test builds a queue with more urgent bodies than the budget and several due bodies in the sweep: each due body is served within the stated bound, for sweep sizes that share a factor with the cadence. It fails on the old code.
- [x] With this change merged into the step A branch, the hungry-blacksmith integration case passes unedited. Run it before the long evidence.
- [x] Equal hash on two runs under two `PYTHONHASHSEED` values.
- [x] The PR body says how often a due body misses its goal pass, base against head, and gives the goal-pass count per tick (cost).
- [x] Bible chapter 04, parity STRAT-PERF-001 and a divergence row state the rule; the behaviour evidence for a risk-list PR is in the PR body.

## Related Tickets
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (its step A waits for this)
- TCK-20260518-STRATEGIC-WORK-QUEUE

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/strategic_cognition.yaml
- docs/world_rules/life-body/survival-needs.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT/

## Related Code Areas
- src/systems/strategic_systems/work_queue.py
- src/systems/strategic_systems/intelligence.py
- src/engine/cadence.py

## Assumptions / Open Questions
- By reading, not run: the slot count is `max(budget, urgent)`, checked after an append, so the sweep gives one slot whenever the urgent tiers fill the budget. The start of the rotation is `tick % len(sweep)`. A body's due ticks are 20 apart under the profile used, so when the sweep size shares a factor with 20 the rotation can miss the same body every time.
- A served body that is not due gets no goal choice, so its slot is wasted for this purpose. It can still have concern work due; the plan says what happens to that.
- Which tiers hold the 20 urgent bodies was not measured. If one tier holds bodies that need no pass, that is a separate ticket.
- It is on the trial's risk list (goal scoring every body uses): it needs its own 7,200-tick run and a landing window.

## Durable state, lifecycle and clocks
None wanted. A "last served" field would be durable state and needs a design-fit review; try a rule computed from the tick and the cadence first.

## Problem
A body can go without a goal choice for many of its due ticks while others take the slot. Hunger becomes urgent only over 80, so until then a hungry body may not start looking for food. The rotation started at `tick % len(sweep)` (src/systems/strategic_systems/work_queue.py:123 at b14ebe93e).

## Approach
Serve due bodies first and rotate them by their due pass, not by the raw tick.

## Revert Path
Revert the PR; no stored field changes.

## Implementation Notes
**Note:** the request summary's ticks stand: the pass runs on the profile cadence 20. A first re-read of the diagnosis rows took the probe's `policy.system_cadence` (10) for it; withdrawn.

## Test Summary
Kit `/mnt/data2/rpg-measure/goal-sweep/test_kit_v1.sh` (executed through the host queue).
- q313, head 6e2180bf7: one failure, `tests/architecture/test_phase18_import_boundaries.py::test_systems_do_not_import_engine_outside_pinned_exceptions` (C step 1505 passed, 1 failed). Fixed in fc4432d30: the queue computes due ticks itself.
- q316, head fc4432d30: green. Queue tests 34 passed; importers, mechanic scenarios and parity gate 1506 passed; the hungry-blacksmith case passed merged with c0ae1285a, unedited; mypy and code health steps passed. Outputs `goal-sweep/out_test2`.
- Control (q316, new tests on main b14ebe93e's queue file): 25 failed, 9 passed, so the bound tests fail on the old code.
- q323 sweep probe (executed; kit e7cbf401, evidence 10a08d018, under fc4432d30, base b14ebe93e; 3 worlds x seeds 42-43 x 2,000 ticks): spies read-only, hashseed 0 == 1, head differs from base in every cell, 0 errors, 0 blind.
  No head pass served fewer due bodies than the base queue on the same state (passes_head_due_short 0). Missed due goal passes: base 785/16428 (4.8%), head 148/15277 (1.0%). Goal passes per tick 1.30 -> 1.26.
  Longest run of missed due passes per body: in urban_political s43 base left two bodies 78 and 80 due passes in a row without one; head's longest run in any cell is 2. On head's states the base queue comparison gives due gained 256, due lost 35, not-due lost 228 (concern due 66).
  Limits: that the 35 due lost are swaps is an inference (no pass was short); the two arms' trajectories differ; the concern cost is read from queue membership, not measured; the max(1, N-s+1) bound is proved by the unit test, not by this run (no per-body N recorded).
- No own 7,200-tick run: the risk-list run is one nightly-batch.yml run on the code head (run 51399336349 on c25326c88, 3 worlds x seeds 42-49 x 7,200 ticks, no alarm rule fired; hazard deaths 2 -> 7 crowded_frontier, 90 -> 100 frontier_living_world). SimQ run 51399343220: 399 of 891 cells moved.
- q365 due-pass split, lifecycle_full_coverage seed 42: without a goal competition 155 of 469 (main) -> 63 of 467; cut for lack of a sweep slot 138 -> 37.
- q375 read-only probe, frontier_living_world seed 123: the nine new hazard deaths come from chasing a hazard-immune bandit into old_mine; every goal pass that chose the fight is one main's queue also serves. Owner yes to go on: #1093 8015963503 (this PR only). The long-run hazard rises were counted, not traced.
- q376 final kit on 04bd65ffe: unit 13536 passed, 4 failed (SimQ NARRATIVE grade anchors, no pin edited), 13 skipped; integration 1295; mechanic scenarios 258; architecture 402; queue 34; other 48; mypy and code health clean.

## Files Changed
- src/systems/strategic_systems/work_queue.py, src/systems/strategic_systems/intelligence.py (one argument)
- tests/unit/domains/optimization/test_strategic_work_queue.py
- docs/mechanics/04_strategic_cognition.md, docs/engine/performance_contract.md, docs/guidelines/intentional_divergences.md, docs/parity_ledger/strategic_cognition.yaml

## Completion Summary
Due bodies are served first in the background sweep and rotated by their own due passes. It does not show fewer starvation deaths, and it exposes more of the known hazard defect (H1; TCK-20261020, TCK-20261204) without repairing it. Acceptance criteria met: bound unit test (25 fail on the old code), hungry-blacksmith case (q316), equal hash under two hash seeds (q323), miss rates in the PR body, Bible chapter 04, parity and divergence rows.
