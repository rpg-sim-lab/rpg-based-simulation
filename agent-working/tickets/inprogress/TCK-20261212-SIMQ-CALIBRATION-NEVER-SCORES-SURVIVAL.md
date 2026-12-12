---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-CALIBRATION-NEVER-SCORES-SURVIVAL
phase: open
date: 2026-12-12
tags: [simulation-quality, bug, calibration]
---

# TCK-20261212-SIMQ-CALIBRATION-NEVER-SCORES-SURVIVAL

## Title
Calibration builds its own list of ten scorers, so no calibration run scores SURVIVAL

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 0 lines; layers 0

## Request Summary
`tools/calibrate_simq.py::_build_hub` hand-lists ten scorer classes. PR #1104 added SURVIVAL as a table pillar, which `build_all_scorers` builds and the hand list does not. The live path (`wiring.py`, `worker.py`) scores eleven pillars; every calibration run (corpus, anchors, `evaluate_simq`, long-run observation) scored ten and reported SURVIVAL no-data with 0 events. #1104 shipped it. Ruled by rpg-planner (2026-12-12): fix on the anchor branch.

## Scope
1. `_build_hub` uses `build_all_scorers(weights)`.
2. A test that the calibration hub scores every `PillarId` and counts a `meal_eaten` for SURVIVAL.
3. Search for other hand-written scorer or pillar lists and report them.

## Out of Scope
Any grade anchor; the pillar list in `tools/simq_audit_gaps.py`; other pillars' differences from the current anchors.

## Acceptance Criteria
- The calibration hub's scorers cover every `PillarId`.
- The test fails on the old hand list.

## Related Tickets
TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS (#1104, introduced it); TCK-20261212-SIMQ-SURVIVAL-ANCHOR-AND-OVERALL-WEIGHT (blocked by it).

## Related Docs
docs/simulation_quality/quality_scoring_contract.md (7.1, adding a pillar)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/calibrate_simq.py, src/simulation_quality/scorers/__init__.py, tests/simulation_quality/test_calibrate_simq.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new durable state.

## Implementation Notes
Found by comparing run logs with state on the 18 longest anchor keys (pairs at head 3e6fa92d4): the hunger and meal events were in `simulation_events.jsonl`, the report counted 0.

Other lists, searched in tools/, tests/ and src/:
- `tools/simq_audit_gaps.py::_PILLAR_NAMES`: nine names (no PROGRESSION, no SURVIVAL); used only for ledger search terms, not for scoring. Left unchanged.
- `tools/simq_ceiling.py`: partial tables of time gates and flag ceilings by design.
- `scorers/__init__.py::BUILD_ORDER`: ten hand-written classes; table pillars are appended from `pillars.yaml`.
- `tests/simulation_quality/test_scorer_pillar_binding.py`, `test_scenario_coverage.py`, `fixtures/legacy_scoring_weights_step1.yaml`: per-class or legacy by design.
- `tests/simulation_quality/test_grade_regression.py`: `len(entry) == 10`; changes with the SURVIVAL anchors.

## Test Summary

## Files Changed

## Completion Summary
