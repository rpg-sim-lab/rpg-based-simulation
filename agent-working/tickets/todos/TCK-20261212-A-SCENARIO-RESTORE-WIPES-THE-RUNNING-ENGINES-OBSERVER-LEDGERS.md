---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261212-A-SCENARIO-RESTORE-WIPES-THE-RUNNING-ENGINES-OBSERVER-LEDGERS
phase: open
date: 2026-12-12
tags: []
---

# TCK-20261212-A-SCENARIO-RESTORE-WIPES-THE-RUNNING-ENGINES-OBSERVER-LEDGERS

## Title
A scenario restore wipes the running engine's observer ledgers and watch settings

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Observer ledgers are class-level, so process-wide. `Kernel.__init__` calls `reset_run_state` (src/observability/event_recorder.py). In the API process the engine manager's kernel runs in its own thread, and `POST /api/v1/scenarios/{id}/restore/{checkpoint}` builds a second kernel (src/engine/scenario_checkpoint.py), which resets the running one's RunLedger, StarvationRecorder, DeathLedger and shaper state and replaces its live and watch settings. Found by inspection (TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS), not run. Observer state only as far as inspected, not simulation state.

## Scope
1. Reproduce: build a kernel, tick it, build a second one, read the first one's tally.
2. Stop a second kernel's construction from resetting a running kernel's observer state (design to be decided; per-kernel ledgers were not wanted when this was filed).
3. Cover the reset test gap: the attribute-list test (tests/unit/observability/test_starvation_watch.py) reads `vars(RunLedger)` only, not PayeeMissingCounts, GiveUpDropCounts, HeldTargetAtAnchorCounts or the current-watch holder.

## Out of Scope
Simulation state and determinism changes.

## Acceptance Criteria
- A second kernel built beside a running one leaves the running one's counts as a solo run gives them.
- The reset test covers the classes listed above.

## Related Tickets
- TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS

## Related Docs
- docs/engine/contracts/observability_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/observability/, src/engine/kernel.py, src/api/routes/scenarios.py

## Assumptions / Open Questions
Whether any other state reached by `reset_run_state` matters to the simulation was not checked.

## Durable state, lifecycle and clocks
Per-run observer counters only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
