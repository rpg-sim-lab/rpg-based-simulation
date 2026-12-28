---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-GOBLINS-AND-ORCS-HOLD-THEIR-OWN-LAND
phase: done
date: 2026-12-26
tags: [cognition, content]
---

# TCK-20261226-GOBLINS-AND-ORCS-HOLD-THEIR-OWN-LAND

## Title
Goblins and orcs hold their own land

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src none; layers 2

## Request Summary
The own-land rule (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND) applies to any body with a home, a territory drive and a size word. Goblins and orcs have the home and the size word; their drive profiles name no territory.

## Scope
`opportunistic_raider` gets `territory: medium`. The orc warchief gets its own profile, `warband_leader`: the disciplined protector's drives plus `territory: medium`, with safety `low` (rpg-designer 2026-12-26: a warchief is meant to come out at caution 0.60 once compiled bodies carry the profile id; no placed body reads it today).

## Out of Scope
Caution (flee or strike), target choice, any change under `src/`, which profile a compiled body carries (TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE).

## Acceptance Criteria
- Goblins, orc brutes and the orc warchief have a land; a frontier guard and a human bandit do not.
- A goblin walks its rounds in the real kernel; the control without the drive does not.

## Related Tickets
- TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND

## Related Docs
- docs/mechanics/04_strategic_cognition.md, section 15

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-GOBLINS-AND-ORCS-HOLD-THEIR-OWN-LAND/

## Related Code Areas
`data/content/living/drive_profiles.yaml`, `data/content/entities/entity_archetypes.yaml`, `src/engine/own_land.py` (read only)

## Assumptions / Open Questions
The levels are the planner's: "medium" for raiders and the warchief.

## Durable state, lifecycle and clocks
No new field. Goblins and orcs now use the own-land facts that exist: the meal tick, the ended walk records (up to about 240 per body in 30 days, TCK-20261020-TERMINAL-PROJECTS-ARE-RECORDS-WITH-NO-RETENTION-BOUND) and a moved home.

## Problem
Goblins and orcs have a home and no land: nothing keeps them around it.

## Approach
Two content rows; the rule is unchanged.

## Revert Path
Revert the merge commit.

## Implementation Notes
- Rides along in this PR (rpg-planner, from the delta review of #1417, comment 8088137943): divergence 2.136 in `docs/guidelines/intentional_divergences.md` still places `filter_saliency` in `src/engine/cognition.py` (it is in `perceived_neighbours.py`), and the import-chain comments in `known_places.py` and `births.py` still show `perceived_neighbours -> cognition`. Fix after #1417 merges. The parity rows wait for the milestone.

## Test Summary
- An existing expectation changed (rpg-planner ruling): the leftover-town-target scene now allows a walk target equal to the body's own tile without a goal. Evidence: the goblin reaches its rounds point, the goal ends at tick 39, the walk rule clears the target at tick 40, and it never moves. A walk to any other tile without a goal is still red.
- A second existing expectation changed: the fed-body walk scene runs 420 ticks with the body re-fed every 70 (was 600 and 100), still needing 2 points. A fed body now gathers on a node (#1423) and blocks before 600.
- Short kit on 687807ee7 (main 3377b9ea merged): mypy 0, 92 scene rows, unit ai, engine and content green.
- Not regenerated: the resolved `compile_context.json` of `mechanic_scenario_combat_judgement_withdrawal` still names `disciplined_protector` for the warchief. Regenerating compiles the world, which needs a host slot; it is not edited by hand.

## Files Changed
`data/content/living/drive_profiles.yaml`, `data/content/entities/entity_archetypes.yaml`, tests (own land, walk ownership, two scenes), ch04 and divergence 2.136 wording, comments in `known_places.py`, `births.py`, `compiler.py`, `movement.py`.

## Completion Summary
Goblins, orc brutes and the orc warchief have a land and walk its rounds; a guard and a human bandit do not. Watch: goblin and orc kills near camps; wrong if a hungry one stays and starves.
