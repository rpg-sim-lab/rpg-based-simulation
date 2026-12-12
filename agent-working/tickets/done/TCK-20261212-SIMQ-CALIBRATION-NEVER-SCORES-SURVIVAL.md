---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-CALIBRATION-NEVER-SCORES-SURVIVAL
phase: done
date: 2026-12-12
tags: [simulation-quality, bug, calibration]
---

# TCK-20261212-SIMQ-CALIBRATION-NEVER-SCORES-SURVIVAL

## Title
Calibration builds its own list of ten scorers, so no calibration run scores SURVIVAL; and its two INFO events can be shed

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 11; src <=30 lines; layers 2

## Request Summary
`tools/calibrate_simq.py::_build_hub` hand-lists ten scorer classes. PR #1104 added SURVIVAL as a table pillar, which `build_all_scorers` builds and the hand list does not. The live path (`wiring.py`, `worker.py`) scores eleven pillars; every calibration run (corpus, anchors, `evaluate_simq`, long-run observation) scored ten and reported SURVIVAL no-data with 0 events. #1104 shipped it. Ruled by rpg-planner (2026-12-12): its own small PR off main, together with the two event-loss guards written for the SURVIVAL anchor ticket; the re-anchor is held.

## Scope
1. `_build_hub` uses `build_all_scorers(weights)`.
2. A test that the calibration hub scores every `PillarId` and counts a `meal_eaten` for SURVIVAL.
3. Search for other hand-written scorer or pillar lists and report them.
4. `meal_eaten` and `body_died` are not sampled or dropped by PRESSURE or DEGRADED observability.
5. A calibration run that lost any event to a mode fails its integrity check.

## Out of Scope
Any grade anchor, the SURVIVAL overall weight (stays 0) and the add-pillar re-anchor tool; the pillar list in `tools/simq_audit_gaps.py`; other pillars' differences from the current anchors.

## Acceptance Criteria
- The calibration hub's scorers cover every `PillarId`.
- The test fails on the old hand list.
- A recorder test drives PRESSURE and DEGRADED and every `meal_eaten` and `body_died` reaches the queue.
- A calibration run with a mode drop fails its integrity check.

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

## Problem
Since #1104, calibration scored ten pillars and reported SURVIVAL as no-data with 0 events. Under PRESSURE or DEGRADED observability, meal_eaten and body_died could also be lost, and a run that lost events still passed its integrity check.

## Approach
Build the calibration scorers with build_all_scorers; exempt the two event types from sampling and DEGRADED drop; fail the integrity check on any event lost to a mode.

## Revert Path
Revert the PR. No fixture, anchor or weight depends on it.

## Implementation Notes
Shipped by #1104 (the calibration defect). Guards ported from 03773ec9c and aba0cfcef of the parked branch `simq-survival-anchor`, without the weight change. `evaluate_simq` and `simq_pillar_compare.compare_report` iterate the anchored pillars only, so a SURVIVAL entry in a report that the fixture does not hold is ignored (read, not run).

At 55f37f799 (81-pair audit run 1212-181535 on the parked branch): SURVIVAL has data on 21 of 81 anchor keys and is not anchored; the grade anchors fail on 70 of 81 keys (cause not investigated).

Found by comparing run logs with state on the 18 longest anchor keys (pairs at head 3e6fa92d4): the hunger and meal events were in `simulation_events.jsonl`, the report counted 0.

Other lists, searched in tools/, tests/ and src/:
- `tools/simq_audit_gaps.py::_PILLAR_NAMES`: nine names (no PROGRESSION, no SURVIVAL); used only for ledger search terms, not for scoring. Left unchanged.
- `tools/simq_ceiling.py`: partial tables of time gates and flag ceilings by design.
- `scorers/__init__.py::BUILD_ORDER`: ten hand-written classes; table pillars are appended from `pillars.yaml`.
- `tests/simulation_quality/test_scorer_pillar_binding.py`, `test_scenario_coverage.py`, `fixtures/legacy_scoring_weights_step1.yaml`: per-class or legacy by design.
- `tests/simulation_quality/test_grade_regression.py`: `len(entry) == 10`; changes with the SURVIVAL anchors.

## Test Summary
After the PR review fixes (refused runs no longer hide the drift table; docs and docstrings): no local test run, CI is the proof for those.

On head 65dbb640f (base eb424007a). mypy gate 0 new; calibrate/evaluate/backpressure files 78 passed; negative control (base src and tool files) exactly the 11 expected failures; code-health ok (2 new, 2 worse, report-only). The first broad run (-n 4) ran out of memory and aborted. Rerun: main directories 2674 passed, 2 failed; changed-module tool-tree files 119 passed; the 6 ids from the first run 6 passed. The 2 failures are in test_phase9_mining (DuckDB out of memory under -n 2; the pattern-mining one passes alone on this head; the query-service one passed in the first run and was run alone only on main, so CI is its proof); accepted by rpg-planner. 5 slow corpus grade tests in test_corpus_diversity.py fail on the branch and the same 5 on origin/main.

## Files Changed
tools/calibrate_simq.py, tools/evaluate_simq.py, tests/simulation_quality/test_evaluate_harness.py, src/observability/event_recorder.py, src/simulation_quality/run_health.py, tests/simulation_quality/test_calibrate_simq.py, tests/unit/observability/test_obs_backpressure.py, docs/engine/contracts/observability_contract.md, docs/guides/observability.md, docs/simulation_quality/quality_scoring_contract.md, docs/parity_ledger/infrastructure.yaml

## Completion Summary
Calibration scores every pillar; meal_eaten and body_died are not shed by PRESSURE or DEGRADED; a run that lost events to a mode is refused. SURVIVAL stays at overall weight 0 and unanchored (re-anchor held).
