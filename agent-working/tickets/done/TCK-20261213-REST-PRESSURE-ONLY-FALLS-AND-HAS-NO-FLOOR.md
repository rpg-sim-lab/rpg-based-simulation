---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR
phase: done
date: 2026-12-13
tags: []
---

# TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR

## Title
The third tiredness number that nothing raised is removed

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 6; src 10-60; layers 2

## Request Summary
Seen by rpg-implementer in the orc nap rows of the day/night rerun (2026-12-13, crowded_frontier head s45): `BiologicalComponent.rest_pressure`, declared 0..100 (`src/core/state.py:140`), reads about -111,000. Found by grep, not run:
- It is written in `src/engine/patches.py:137` as value + delta, with no clamp.
- The only deltas in src are negative: `core_actions.py:116` (-10) and `:130` (-30). Every rest or sleep execution lowers it, and nothing found raises it.
- Its readers gate on > 70 or > 80 (`routine.py:45`, `work_queue.py:102`, `perception.py:116`), so those branches are dead in any run past the first rests.

## Scope
1. Confirm by a short run, per kind, the field's range over a run and whether any reader ever sees it above 70.
2. Decide with the designer, as a design question, what rest pressure means next to sleep debt: one source of truth, or a separate pressure with a rise. Do not add a new tuning value without that ruling.
3. Then either derive it, clamp it to its declared range with a defined rise, or retire it and repoint its readers at sleep debt.

## Out of Scope
- Sleep debt, collapse and wake rules (divergences 2.115, 2.267).

## Acceptance Criteria
- The field stays inside its declared range in a test that runs many rests.
- Each reader has a test that reaches its branch, or the field and its dead branches are removed.
- Bible 01 states what the field is, or no longer mentions it; parity ledger updated.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (the rest-loop fix, where it was seen)
- TCK-20260902-ATTRIBUTE-CLAMP-WIRING-GAP (an earlier patch-writer clamp gap)

overlap scan: 2 hits at most, none duplicate (the other need tickets of this batch, or other goals)

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/core/state.py, src/engine/patches.py, src/engine/core_actions.py, routine.py, work_queue.py, perception.py

## Assumptions / Open Questions
- Whether the gated branches ever ran on main: likely only before a body's first rests.

## Durable state, lifecycle and clocks
`rest_pressure` is durable body state; this ticket removes it. An old save still loads; the digest is `flat-sha256-v12`.

## Problem
A 0..100 field only ever falls, without a floor, so the logic that reads it is dead.

## Approach
Measured and ruled: the field and every branch that reads it are removed.

## Revert Path
Revert the one commit; the field comes back as it was.

## Implementation Notes
- Removed: `BiologicalComponent.rest_pressure`, `BiologicalUpdate.rest_pressure_delta`, the builder argument and the five readers (the fatigued mark of the combat estimate, the forced-rest concern, the work queue's emergency line, the needs index, the vitals event). Every reader asked for more than 70 or 80 of a value that only fell; one body stood at -5,370 after 790 ticks.
- A saved world that holds the fields loads and the values are dropped (`REMOVED_FIELDS`). The state digest is `flat-sha256-v12`.
- The vitals event `biological_state_changed` keeps its two real needs.
- Found beside it, no effect in play: `properties.evolved_this_tick` and `levels_gained` (`src/engine/evolution.py`) are written and never read, and go back only when the body's next update is not empty.

## Test Summary
- urban_political 44, 2,400 ticks, with and without the field: the whole state compared every 50 ticks is identical but for the two unread flags above.
- `tests/unit/engine/test_proof_digest_contract.py::test_v12_is_v11_without_the_rest_pressure`: put back at 0 it gives the v11 digest.
- The pinned events of `test_event_extractor_characterization.py` are recorded again: 379 full records of main and of this branch compared, 42 differ, none once the two removed keys `rest_pressure` and `rest_pressure_delta` are dropped.

- Wide run on 6b33bf44a with main 15252e3c7 (tests/unit, integration, mechanic_scenarios, api, visual_assets, architecture, cli, tools, not slow): 33,393 passed, 10 failed. Three were pins of the removed need (repaired, pass); six pass when run alone; `test_bravery_quartile_combat_rate_2x` is red on main.

## Files Changed
- src/core/state.py, src/core/update_models/body.py, src/core/builder.py, src/engine/patches.py, src/engine/checkpoint.py, src/engine/checkpoint_schema.py, src/engine/semantic_entity_index.py, src/engine/domain/core_actions.py, src/domains/combat_engagement/perception.py, src/observability/extraction/vitals.py, src/systems/world_systems/routine.py, src/systems/strategic_systems/work_queue.py, their tests and docs

## Completion Summary
A third need that nothing ever raised is gone, with every branch that waited for it. Nothing in play changes.
