---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-GATE-ROW-V9-FLAGS-A-BODY-STARVING-WITHOUT-A-MEAL
phase: done
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-GATE-ROW-V9-FLAGS-A-BODY-STARVING-WITHOUT-A-MEAL

## Title
Gate row V9 flags a living body held at the starving line for more than K ticks without a meal, with the run ledger's starving tally

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P1

## Request Summary
Child of TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (PR A). Closes the PR's own scope; the parent stays open for the events, the SURVIVAL pillar and the report-only rows.

## Scope
Run-ledger starving counters and tally section; gate row V9 (optional in the gate config until lane A's starving-body slice lands); watch settings in config/simulation_quality/starvation_watch.yaml; a real-kernel positive and control; unit tests; docs/observability/starvation_watch.md.

## Out of Scope
Making V9 required in the gate config (follow-up with its kernel_positives entry and the gate re-baseline); the new events, SURVIVAL pillar and report-only rows (the parent).

## Acceptance Criteria
V9 fires through the real kernel for bodies held at the starving line without a meal and is quiet for the control; a tally without the section emits no V9 row (no-data, never zero); a missing or bad settings file never crashes a run.

## Related Tickets
- TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (parent)
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (lane A; its slice should make V9 go quiet on the orcs)

## Related Docs
- docs/observability/starvation_watch.md

## Related Stored Artifacts
- none (hotfix)

## Related Code Areas
- src/observability/run_ledger.py, rpg_gate_metrics.py, starvation_watch.py, event_recorder.py

## Assumptions / Open Questions
K = 1500 is a planner default (a quarter of death_ticks).

## Durable state, lifecycle and clocks
None: run-scoped observer counters, reset at run start, no authoritative state.

## Problem
A body at maximum hunger for thousands of ticks without eating or dying (the S2b-i crowded_frontier orcs, about 3100 ticks) emitted no event and every grade stayed green.

## Approach
A run-ledger counter of consecutive ticks at the starving line with no meal; V9 counts the bodies past K; what each tried is reported beside it, not an excuse.

## Revert Path
Revert the PR; V9 is optional in the gate config, so no baseline depends on it.

## Implementation Notes
Plan rulings (rpg-planner): V9 = no meal (an accepted transfer, or a hunger drop of at least meal_min_drop); attempts and search marks are reported next to each flagged body; K in config/simulation_quality (an observer setting must not change the run's catalog identity); V9 optional now, required in a small follow-up with its kernel_positives entry and the re-baseline after lane A's slice shows V9 going from >0 to 0 on crowded_frontier. Pins unchanged (scope 414, unbound 277; no mechanisms.yaml entry covers the ledger). Pre-existing reds, also red on base 771d0c525: test_phase9_mining::test_query_service_executes_queries and ::test_pattern_mining_engine (duckdb out of memory), and test_duckdb_query_service::test_duckdb_anomaly_summary_query (flakes). Kit v4 (a795c44c) allows those three.

## Test Summary
Fresh-eyes triage (rpg-planner, on ca4a45f9), all fixed: (1) a flagged episode is immutable: each flagged run has its own record, never rewritten by a later run (stuck_count stays per body); (2) a tiny drop is a meal only with an accepted FOOD transfer (EAT_SOURCES: CARRIED_FOOD, CORPSE_FOOD, TOWN_SERVICE, NODE), and only food transfers count as tried; (3) a body missing from the state closes its run as gone; (4) meal_min_drop must be finite and above 0 (NaN and inf refused with the path); (5) search_marks renamed remembered_swept_cells, doc fixed. Kit v4 on 685f473e: mypy 0 new, code-health OK, unit_observability 1597 passed with the 2 pre-existing duckdb reds, gate and integration 155 passed, simulation_quality 593, architecture 273.
Kit v4 on 1524556f: mypy 0 new; code-health OK; unit_observability 1591 passed, 2 pre-existing reds; gate and integration observability 155 passed (V9 positive and control included); simulation_quality 593 passed; architecture 273 passed.

## Files Changed
config/simulation_quality/starvation_watch.yaml; src/observability/{starvation_watch,run_ledger,rpg_gate_metrics,event_recorder}.py; tests (integration V9, unit watch, unit gate metrics); docs/observability/starvation_watch.md.

## Completion Summary
Lands with PR A.
