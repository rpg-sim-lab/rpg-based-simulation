---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261120-BIRTHS-KIT-COUNTS-ERROR-LOG-LINES-PER-ARM
phase: open
date: 2026-11-20
tags: []
---

# TCK-20261120-BIRTHS-KIT-COUNTS-ERROR-LOG-LINES-PER-ARM

## Title
The births measurement kit counts ERROR-and-above log lines and keeps child stderr for every arm

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P2

## Request Summary
The births re-check at d3401ba43 (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND) could not fully answer rpg-designer's recount item (3), "per-cell logging_errors or child-stderr counts". `tools/rpg_measure/births_run.py` runs each arm child (spied, plain, plain_r2, control, main, main_r2) and keeps only its result JSON: the arm JSONs carry no `logging_errors` field and child stderr is not saved. Only the coin/boss counter (`coin_boss_spy.py`) records `logging_errors` and its stderr tail.

rpg-designer accepted the gap for that one cell only. Lead-planner ruled that the births kit must count ERROR+ per arm before the next births run (lead-planner relay, 2026-11-20, #715 thread for the births re-check).

## Scope
- Each births_run arm child records the count of ERROR-and-above log records it emitted (root-handler capture, the same shape as coin_boss_spy's `logging_errors`) in its arm JSON.
- births_run saves each child's stderr tail (or full stderr to a file next to the arm JSON) and its exit code.
- births_run's summary reports a per-arm ERROR+ count, and a non-zero count is a reported finding.
- A positive control: a child that logs one ERROR shows count 1 in its arm JSON.

## Out of Scope
- Any change to what the births arms measure or to their final hashes.
- The coin/boss counter (already records logging_errors).

## Acceptance Criteria
- Every births_run arm JSON carries an ERROR+ count field and the child's exit code; stderr is kept.
- The positive control passes; a clean run shows 0 for every arm.
- The kit change goes to rpg-designer for approval at its new sha before the next births run (the kit is approved by sha).

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (found during its re-check; COVERAGE.md item 3)
- TCK-20261120-KIT-PREFLIGHT-GATE-VISIBILITY-CHECK-FAILS-ON-EVERY-UBUNTU-KIT (the other kit-tooling finding from the same run)

## Related Docs
- none

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND/coin_boss_controls_record_set_2026-11-19.md (the counter's logging_errors shape)

## Related Code Areas
- tools/rpg_measure/births_run.py
- tools/rpg_measure/births_child.py
- tools/rpg_measure/births_cost_child.py

## Assumptions / Open Questions
- Whether stderr is kept whole or as a tail: implementer proposes, rpg-designer approves with the kit sha.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
