---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
date: 2027-01-01
tags: [determinism]
---

# Plan: ground in a town no longer heals whoever stands on it
Ticket TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT. Owner: #1093 8071951008, after resting works (#1463, merged). Divergence 2.360. Own branch from main, own PR, one worker run, after the refused-visit batch and the heir ticket. NOT in the same daily run as rpg-planner's work-costs-stamina ticket: who is ready first goes first, the other waits one daily run. Read on main 14ed16c06.

## The rule
A hurt body gains on a town tile exactly what it gains anywhere else: natural healing, slow, twice as fast at rest. No replacement. A healer's paid treatment is a later item.

## Code
1. `src/engine/town_resolution.py`: delete `PASSIVE_HEAL_AMT`, `_town_heal_update`, `_hunger_when_applied`, the entity loop, the full-scan pass and every import only they used. `resolve` then only counts vacated production roles by region, on the same ticks as now: no town or region check changes its count. Its docstring says so.
2. `src/core/dirty.py`: the branch `domain == "town"` of `get_relevant_entity_ids` goes; town_resolution was its only caller. All other tracking of town bodies stays: the phase graph skips shop, blacksmith, sabotage and upkeep by it.
3. `src/engine/access_audit/declarations.py`, entry `town_resolution`: reads and writes as the new function has them (the derive test says). `src/engine/phase_graph.py`: only if the entry's domains are no longer true.
4. Comments that name the heal: `src/engine/biological_needs.py` l.125, `src/engine/pipeline_phases/hardening.py` l.24. Behaviour there stays.
No saved field, hash version, random draw or setting changes. No design-fit review: a removal, no new mechanism.

## Not touched
engine apply (rpg-planner's stamina ticket edits it), observed_acts, hostility, interruption, scheduler, pipeline_phases/actions, upkeep, natural_healing itself. Needed after all: stop and report.

## Docs (by me, before the run)
ch01 natural healing (not its stamina part); engine/authoritative_pipeline.md row 21; world_rules survival-needs.md l.194 and environment.md l.422; roadmap.md l.1240 (answered: no; a paid treatment by a healer is the later item); divergence 2.360, which ends 2.221 and the town-tile notes in 2.116 and 2.268; parity progression.yaml l.1731, l.1794 (the town-heal row is retired), l.1802, combat_movement.yaml l.5174.

## Tests
Scene on the real kernel, `tests/mechanic_scenarios/test_town_ground_heals_nobody.py`: a hurt body on a town tile and its twin outside gain the same hit points over the same ticks. Rows: a person and a non-person kind; awake and resting; friend and enemy of the town; two cadences of the town phase (1 and 10).
Control: the same file, written FIRST and run before the deletion; it must fail there. The numbers seen go into the ticket, they replace the table of 1937b1fd5.
The vacancy counter counts the same before and after (`test_economic_vacancy_signal.py` stays green).
Old tests: `tests/unit/engine/test_town_heal_starvation_line.py` goes with its rule; the town row in `test_losses_settle_before_heals.py` and `test_true_map_place_lookups_have_an_allowlist.py`, the literal lists in tests/architecture, and the town parts of `test_interaction_recovery.py` and `test_biological_needs.py` change for divergence 2.360. Any other old failure is a finding.
Pins: most worlds with a town move. For each: the first differing tick must be a hurt body on a town tile; then re-record it in its own commit with that tick named.

## What changes in play, for the PR
Fights in towns end sooner, a wounded attacker no longer recovers by standing there, more townspeople stay hurt and slow for longer and go to rest. The effect on deaths is unknown. Watch in the daily run: deaths in towns, hurt bodies over time, share of time at rest. Wrong if a town's people die out in worlds where they did not. SimQ coverage: adds none; hit points are already recorded.

## Revert
Revert the PR. Nothing saved differs.
