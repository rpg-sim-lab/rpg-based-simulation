---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER
phase: done
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER

## Title
SimQ sees births, deaths by cause, meals, and a living body stuck at max hunger

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
From the SimQ audit (lane B 743c0a2a1, inspected): birth is PARTIAL (demographic_birth carries only kind); hunger and eating is PARTIAL (no meal event; biological_state_changed fires on change only and no scorer reads it); alive-and-starving is a GAP (the S2b-i crowded_frontier orcs sat at hunger 100 for about 3100 ticks with every grade green). Max hunger not killing is BY DESIGN (src/engine/starvation.py death_ticks 6000 from line 95), so the gap is detection, not the rule. Owner decisions #1093 7608097334 and 7608108357 (SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades). Filed by rpg-planner.

## Scope
1. Events: demographic_birth gains parent, source and cause; demographic_mortality gains cause; a meal_eaten event (who, what, hunger before and after).
2. Run-ledger counters: ticks at or above the starving line per body; last-meal tick.
3. Gate row V9: no living body at hunger >= 95 for more than K ticks without an accepted food transfer. K lives in data/. The crowded_frontier S2b-i orcs are its test case.
4. Event-data checks in the E2E/gate reads: births and deaths by cause and kind, meals per body-day.
5. A NEW graded SURVIVAL (need-pressure) pillar (owner #1093 7608586379): hunger, starvation, time stuck at max need, and shelter pressure. It reads the events above, plus lodging and rest events once the inns gap ticket lands. Its weights use the category-default structure from the weights ticket, with no fine-tuning. Its grade band is anchored with the 8-seed method. V9 and the event-data checks stay alongside it.
6. The other new events go into existing pillars by category.
7. Reports only, no grade (same decision): goal variety, and the share of actions that bypass goal scoring (reflexes).

## Out of Scope
Balance tuning of individual weights. Known places, search, work, shops, inns and reflexes (separate gap tickets after #1098 lands).

## Acceptance Criteria
- V9 fires on the S2b-i orc case and is quiet on a fed world; the new fields are in the event ledger docs; the gate and E2E reads assert on event data.
- Every new event has a weight row and an event-ledger doc entry. The PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-GATE-ROW-V9-FLAGS-A-BODY-STARVING-WITHOUT-A-MEAL (child, PR A: V9 and the starving tally)
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- The audit's investigation.md (on landing)

## Related Code Areas
- src/simulation_quality/, src/observability/, config/simulation_quality/

## Assumptions / Open Questions
- Runs after the weights ticket (owner OK'd the order: weights, then this, then combat and levelling).

## Durable state, lifecycle and clocks
None beyond the run-ledger counters (per run, reset at run start).

## Problem
SimQ cannot see these behaviours, or sees them only as grades.

## Approach
Events plus event-data checks, then pillar wiring.

## Revert Path
Revert the slice PR.

## Implementation Notes
Plan rulings (rpg-planner, 2026-12-11, on plan commit 20b2990a1): (1) V9 = a living body at hunger >= 95 for more than K ticks with no meal (an accepted food transfer, or a hunger drop of at least the data-held meal threshold). NOT excused by attempts or search marks: those are reported next to each flagged body (what it tried). V3 stays its own row. K = 1500 in data/, flagged as a planner default. (2) Two hunger-stage event types (hunger_weakened_entered, hunger_starving_entered): OK. (3) Births stay in WORLD, not SURVIVAL. (4) V9 lands first; lane A's starving-body slice then shows the orcs' V9 going from >0 to 0.
PR A rulings (rpg-planner): K stays in config/simulation_quality/ (an observer setting must not change catalog identity); V9 stays OPTIONAL until lane A's starving-body slice shows V9 going from >0 to 0 on crowded_frontier; NEXT STEP then: a small follow-up makes V9 required (kernel_positives entry and the gate re-baseline). Pins unchanged (414/277; no mechanisms.yaml entry covers the ledger). Pre-existing reds (red on base 771d0c525): test_phase9_mining::test_query_service_executes_queries, ::test_pattern_mining_engine, test_duckdb_query_service::test_duckdb_anomaly_summary_query (duckdb OOM / flake); kit v4 allows them.
Fresh-eyes triage (rpg-planner, on ca4a45f9), all fixed: (1) a flagged episode is immutable: each flagged run has its own record, never rewritten by a later run (stuck_count stays per body); (2) a tiny drop is a meal only with an accepted FOOD transfer (EAT_SOURCES: CARRIED_FOOD, CORPSE_FOOD, TOWN_SERVICE, NODE), and only food transfers count as tried; (3) a body missing from the state closes its run as gone; (4) meal_min_drop must be finite and above 0 (NaN and inf refused with the path); (5) search_marks renamed remembered_swept_cells, doc fixed. Kit v4 on 685f473e: mypy 0 new, code-health OK, unit_observability 1597 passed with the 2 pre-existing duckdb reds, gate and integration 155 passed, simulation_quality 593, architecture 273.
Branch log: PR1b merged (#1100); local branch simq-pillars-table deleted on rpg-planner's instruction after checking no non-shard diff against origin/main (tip ddb18c895) and carrying its monitoring shards; this work is on simq-survival-signals off origin/main 1b5df95e0.

MUST SETTLE before the SURVIVAL anchor change (fresh-eyes review of 8dd18b379, rpg-planner triage 2026-12-12): `meal_eaten` and `body_died` are severity INFO, so under PRESSURE or DEGRADED observability the pillar keeps its hunger penalties and loses meals and deaths.

## Test Summary

## Files Changed

## Completion Summary

### PR B (branch simq-events-and-survival), child TCK-20261211-SIMQ-EVENTS-CARRY-BIRTH-SOURCE-DEATH-CAUSE-MEALS-AND-HUNGER-STAGES
- Lands: birth and mortality payloads (one builder, both emit paths), meal_eaten / hunger_weakened_entered / hunger_starving_entered in every mode, starving_ticks_milestone from the run ledger, WEAKENED_LINE as the one source in core/need_lines.py, the four events in unscored_events, event ledger entries, the run-ledger reset test (attribute list) and the two-runs-in-one-process kernel test (lead's question).
- Re-record (rpg-planner 12-11): 2 of 376 corpus rows moved (birth/mortality payload keys), 0 of 400 kernel rows; determinism pair identical; filtered full-event diff base 6eea61b4c vs head EMPTY (kernel x2, corpus). The new hunger events never fire in the two recorded scenarios; only the unit tests exercise them.
- Still to do in this ticket: SURVIVAL pillar rows (scoring the four events), 8-seed anchor, gate outcome rows and event-data checks, report-only rows, V9 required (after lane A's slice).

### #1102 review triage (rpg-planner, on 3a19dc6d), applied
- FIX: demographic_mortality never fired (no producer fills entities_remove; bodies die in place). Ruled A: a new unscored `body_died` on the alive-to-dead transition (once per death, cause = the ledger's), from a pass over every body (extraction/bodies.py); demographic_mortality stays the scored event of an entities_remove removal and skips a body already dead (no grade moves). Hunger events now read every body (no EntityUpdate needed); one cause function (death_cause_name, the ledger's spelling and precedence; UNKNOWN never outranks a real cause); milestone at ceil(K/4), stuck_ticks >= 4; a body appearing at or above a line enters it; a stand-in without `combat` emits nothing.
- FOLLOW-UP (not in #1102): (5) re-entry around the starving line after small meals emits a new "entered" each time (bounded by meals, low priority); (7a) the watch settings are a module-level holder set at run start: pass them explicitly to the extractor later.

Closed on 2026-12-28 without a further build (rpg-planner). Built: the V9 check, the events, and TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS (done). Left over: Into the 89-bodies ticket: making V9 required; low-level events lost under pressure. No code was written and no test was run for this closing.
