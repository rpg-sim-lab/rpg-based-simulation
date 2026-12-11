---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-EVENTS-CARRY-BIRTH-SOURCE-DEATH-CAUSE-MEALS-AND-HUNGER-STAGES
phase: done
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-EVENTS-CARRY-BIRTH-SOURCE-DEATH-CAUSE-MEALS-AND-HUNGER-STAGES

## Title
Births carry their source and parents, deaths their typed cause, and meals and hunger stages are events (not yet scored)

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P1

## Request Summary
Child of TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (PR B). Closes the PR's own scope; the parent stays open for the SURVIVAL pillar, the event-data checks and the report-only rows.

## Scope
`demographic_birth` payload (source, parent_ids, rule, corpse) and `demographic_mortality` payload (typed cause, last attacker, hazard) from one builder shared by the live shaper and the rollback path; `meal_eaten`, `hunger_weakened_entered`, `hunger_starving_entered` in every mode (src/observability/extraction/hunger.py) and `starving_ticks_milestone` from the run ledger; `WEAKENED_LINE` as the one source in core/need_lines.py; the four new events in unscored_events; docs/event_ledger/entity.yaml; the extractor characterization corpus re-recorded (2 rows).

## Out of Scope
Scoring the new events (SURVIVAL pillar rows), gate outcome rows and event-data checks, report-only rows (the parent); making V9 required.

## Acceptance Criteria
A birth and a death carry their declared source and typed cause in both emit paths with the same payload; a meal and the two stage crossings are events in every mode, off when the run has no watch settings; the filtered full-event diff base vs head is empty for both kernel scenarios and the corpus; no SimQ grade moves.

## Related Tickets
- TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (parent)
- TCK-20261211-SIMQ-GATE-ROW-V9-FLAGS-A-BODY-STARVING-WITHOUT-A-MEAL (PR A, merged as #1101)

## Related Docs
- docs/event_ledger/entity.yaml
- docs/observability/starvation_watch.md

## Related Stored Artifacts
- none (hotfix)

## Related Code Areas
- src/observability/{lifecycle_payloads,run_ledger,event_shapers,starvation_watch,event_recorder}.py, src/observability/extraction/{hunger,lifecycle,entity}.py, src/core/need_lines.py, src/engine/starvation.py

## Assumptions / Open Questions
overlap scan: 1 hit, not a duplicate (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS is the weights format this builds on). The new hunger events never fire in the two recorded kernel scenarios (no body crosses a line in 200 ticks); the unit tests are what exercise them.

## Durable state, lifecycle and clocks
None new: payload builders read the add's declared SpawnSource and the removed entity's typed death record; the watch settings holder is run-scoped (set at run start beside the ledger).

## Problem
A body that ate, weakened or starved left no event, and a birth or death carried only its kind: no source, no parents, no cause. SimQ could not tell a starved body from a killed one.

## Approach
One payload builder for births and deaths used by both emit paths; hunger events from the same prior and current entity the extractor holds, using the meal rule V9 uses; a milestone event from the run ledger for a body pinned at a constant hunger (which emits no change event).

## Revert Path
Revert the PR; the new events are unscored, so no grade or baseline depends on them (the two re-recorded corpus rows revert with it).

## Implementation Notes
Re-record per rpg-planner 12-11: documented corpus.regenerate() on a fresh archive at hash seed 0; determinism pair (seed 0 vs 12345) byte-identical; moved rows: 2 of 376 corpus rows (test_event_extractor_simq.py), 0 of 400 kernel rows; filtered full-event diff (lane A's recorder copy with the new event types and payload keys dropped) base 6eea61b4c vs head: EMPTY for both kernel scenarios and the corpus. After the #1102 review (head 13d79722): re-record moved 1 of 376 corpus rows and 2 of 400 kernel rows (body_died, 8 events in each scenario), determinism pair identical, filtered diff (body_died added to the drop list) EMPTY.

#1102 review fixes (rpg-planner, ruled A): body_died (unscored) on every alive-to-dead transition from a pass over all bodies; demographic_mortality stays the entities_remove event and skips a body already dead; hunger events read every body; one cause function shared with the run ledger (the ledger's spelling, not lowercase: the gate reads it); stuck_ticks >= 4 and a ceil(K/4) milestone; spawn enters each line from below; combat guard. Follow-ups in the parent ticket notes.

## Test Summary
Kit v5 on 338f5523 (after the #1102 review fixes): mypy 0 new; code-health OK; unit_observability 1682 passed (+ the 2 pre-existing duckdb reds); gate and integration 157 passed (incl. the real-run body_died test); simulation_quality 593 passed (no grade moved); architecture 273 passed. New tests: payload builders, both emit paths equal, meal and stage events, food-only meal, stand-in entities emit nothing, milestone cadence, reset covers every ledger attribute, two real kernel runs in one process start clean.

## Files Changed
See the PR.

## Completion Summary
SimQ can now see why a body was born or died and when it ate, weakened or reached the starving line: birth and mortality events carry the declared source, parents and typed cause, and meal, hunger-stage and starving-milestone events exist in every mode. All new events are unscored (the SURVIVAL pillar rows follow in the next PR), so no grade moves. The extractor corpus fixture was re-recorded for 2 rows.
