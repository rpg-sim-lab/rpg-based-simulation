---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
date: 2026-12-17
tags: []
---

# Plan: stage R1, option C (DRAFT; waits for the owner's answer, no code before it)

Option C: no body is tethered. rpg-planner 2026-12-17; rpg-designer agrees; the owner ask is out via the lead (A is the alternative). If the owner picks A or B this plan is void.

## Fact base (read/grep at 3699fa408, nothing run)
- `leash_radius > 0` is written only at `systems/world_systems/generator.py:178, :209, :237`; `entities/archetype_factory.py:241` copies the mother's.
- Those three are reached only with `ENABLE_WORLD_BOSS_SPAWN`, `ENABLE_CREATURE_TERRITORY_LIFECYCLE` or `ENABLE_REPRODUCTION_MAGICAL_DEMONIC_PATH` (all OFF), by certification goblins (`certification/scenarios.py:75`), or by tests.
- So gate worlds have no tethered body and their state must not move.

## Changes
1. `generator.py`: the three calls pass `home_position` only; no `leash_radius` literal (R1-01..03, count R1a = 0).
2. `worldbuilding/camp_food.py`: still used by its corpus test and report only. Keep the figure 8 as "a food node this near the camp"; rename `CAMP_SPAWN_RANGE` to `CAMP_FOOD_RADIUS` and drop the leash wording. No sim reader, so no data setting.
3. Unchanged: the `leash_radius` field (in the state hash; removal is refused by the checkpoint schema), `species.home_range` (declared, validated), and the dormant leash code (`LeashService`, `leash_return_update`, `LEASH_RETURN`, `way_in_range`).
4. Docs: one divergence entry (number taken at branch time), `docs/mechanics/04_strategic_cognition.md` where it says spawns are leashed, kernel spec R1 wording (rpg-designer's text), parity rows that name a spawned leash, `known_limitations.md` line: no body keeps to a range in M1; the leash code is unused and RETURN_TO_RANGE is after M1. `make docs-registry`.
5. Probe allowlist: no row expected to change (the literals are not name compares).

## Not in scope
R1b, R1c, RETURN_TO_RANGE, home at the camp position (designer (d)): all leave M1 under C. Deleting the dormant leash code.

## Order, clock, settings, overlap
- Branch after #1154 merges; merge main in; small single PR.
- Clock: no new field, timer or cadence. Settings: no new number.
- #1154: none of the two source files is in its list; divergences and ch04 will need a textual merge. Item 8: no shared file.

## Bars (set before data)
- B1: final state hash of base and head is equal on every gate world and seed run.
- B2: positive control: one run through a spawn path with a leash (certification goblin scenario) gives a DIFFERENT hash, base against head. If equal, the comparison proves nothing: stop.
- B3: `leash_radius=` with a literal above 0 in `src/`: 0.

## Measurement
Hash-equal kit, one host slot: crowded_frontier, frontier_living_world, urban_political, seeds 42/123/456, 1000 ticks, base and head, plus the B2 control. No hunger per-day rows: eaters do not move if B1 holds. If B1 fails, stop and report; do not explain it away. The kit script is written when the code exists and goes to rpg-planner before any run.
