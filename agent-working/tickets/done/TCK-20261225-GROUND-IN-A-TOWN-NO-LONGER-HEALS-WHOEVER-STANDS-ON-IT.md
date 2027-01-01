---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
phase: done
date: 2026-12-25
tags: [determinism]
---

# TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT

## Title
Ground in a town no longer heals whoever stands on it

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 8; src <60; layers 1

## Request Summary
Found while reading TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME, scope 4. Every living, non-starving body on a town tile regains health on each pass of the town phase: friend or enemy, resting or in a fight, at a speed set by the run profile. rpg-designer ruled on 2026-12-25 (read on main 1937b1fd5, nothing run): the free heal goes, with no replacement, after TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES has landed.

## Scope
1. Delete the town-tile heal (src/engine/town_resolution.py, Part A). Natural healing stays as it is: slow everywhere, twice as fast at rest.
2. If the town branch in src/core/dirty.py served only this heal, it goes too.
3. Text: Mechanics Bible 01, the disclosure in survival-needs.md, the roadmap line (note there that a paid treatment by a healer is the later item). The divergence entry follows at the milestone.

## Out of Scope
- What a recovering body does at an inn: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES, which lands first.
- Level-up healing in a fight: TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH.
- Upkeep and suppression in the same phase: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE.
- A healer's paid treatment.

## Acceptance Criteria
- Real kernel, with main as the control: a hurt body gains on a town tile exactly what it gains outside, awake and resting; the same for a body hostile to the town, for a person and for a non-person kind, and under two run profiles.
- The PR body discloses: fights in towns end sooner, more bodies stay slow longer, the effect on deaths is unknown.

## Related Tickets
- TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES (lands first; not in the same daily run as this one)
- TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
- TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS
- TCK-20261122-TOWN-TILE-HEALING-IGNORES-STARVATION-SO-A-STARVING-BODY-IN-TOWN-NEVER-DIES (done; added the starving line)

## Related Docs
- docs/mechanics/01_entity_anatomy.md (natural healing)
- docs/plans/systemic_world/roadmap.md (healing item: "Decide whether a town tile should heal for free")
- docs/world_rules/life-body/survival-needs.md (discloses the town tile for milestone 3)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT/

## Related Code Areas
- src/engine/town_resolution.py, src/core/dirty.py, src/engine/natural_healing.py

## Assumptions / Open Questions
- A bed does not heal quickly today: 5 HP once per hold, plus the asleep rate (1 HP in 48 ticks at 100 max HP, against 96 awake), and a body on RECOVER gets neither. So the tile is what heals townspeople now; removing it before the recover fix would leave them hurt.
- The governor's policy also carries a town cadence per runtime mode, but the kernel passes the profile's cadence to the pipeline; host load does not change the heal.

## Durable state, lifecycle and clocks
No new state.

## Problem
On main 1937b1fd5:

| run | profile | town pass every | a body that moves or fights on a town tile regains | a still body |
|---|---|---|---|---|
| command line and live server | cli_default, no cadence set (src/config/loader.py:19) | 1 tick | up to 1 HP a tick | 1 HP per 2 ticks |
| daily batch, gates, calibration | PROD_SMALL (src/config/profiles.py:128) | 10 ticks | 1 HP per 10 ticks | 1 HP per 20 ticks |

Natural healing gives a body of 100 HP 1 HP per 96 ticks awake. So a hurt attacker in a town recovers up to ten times faster than outside in measured worlds, up to about a hundred times faster in the live server, and a body that fights there heals faster than one that rests there: between upkeep passes only bodies that changed on that tick are looked at (src/engine/town_resolution.py:90).

## Approach
Order: #1394, then TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES in its own PR, then this in its own small PR; the last two not in one daily run. The owner agreed to the removal, once resting works properly (#1093 8071951008).

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes
Seen on 889ede1ff before the deletion (`tests/mechanic_scenarios/test_town_ground_heals_nobody.py`, real kernel, one still body of 100 max HP alone, 200 ticks; a person and a wolf, friend and enemy of the town, gave the same numbers). All 16 rows failed; after the deletion all 16 pass.

| body starts | on a town tile, pass every tick | on a town tile, every 10 ticks | outside, both |
|---|---|---|---|
| at 75 HP, awake | +25 (to full) | +12 | +2 |
| at 40 HP, resting | +60 (to full; rests 58 ticks) | +14 (rests 182 ticks) | +4 (rests 182 ticks) |

Decided: the town part of `src/core/dirty.py` served only this heal and is gone; the town phase keeps its count of vacated production roles and changes no body. No pin moved.
Changed old tests, all by divergence 2.360: the file of the starving line on a town tile is deleted with the heal it tested; the town row leaves `test_losses_settle_before_heals.py`, with its writer in the closed list; one docstring. The hunger step that file also covered has its own test in `test_biological_needs.py`.
The build run ended at its time limit while it waited for the integration tests; its code was finished and committed. The planner added the hunger step test and merged main.

## Test Summary
- The new scene: 16 rows, all red before the deletion, all green after it.
- All of tests/unit: 8935 passed, 1 skipped (on 9384bf726). tests/architecture, tests/unit/docs and the hunger step test after the merge of main: 438 passed, 2 skipped.
- Integration, certification and the other long groups: by the CI of the PR, not here. No whole world was run.

## Files Changed
- src/engine/town_resolution.py, src/core/dirty.py (the heal and its candidate list go); src/engine/phase_graph.py, src/engine/access_audit/declarations.py (what the phase writes); src/engine/biological_needs.py, src/engine/pipeline_phases/hardening.py (wording)
- tests/mechanic_scenarios/test_town_ground_heals_nobody.py (new), tests/unit/engine/test_biological_needs.py, tests/unit/engine/test_losses_settle_before_heals.py, tests/integration/world/test_town_upkeep_speed.py, tests/architecture/tuning_literal_allowlist.yaml; tests/unit/engine/test_town_heal_starvation_line.py (deleted)
- tests/mechanic_scenarios/test_a_heal_does_not_save_a_body_the_tick_kills.py: its heal was the town's; it is now a paid inn bed, and the second kind is a goblin because a wolf uses no inn. tests/unit/engine/test_near_death_hardening_hit_gate.py: names only
- Mechanics Bible 01 and 04 (04 still said that wounds heal only in a town, at an inn or by a level-up), the pipeline page, world rules, roadmap, divergence 2.360, parity PROG-131, PROG-138, COMB-364

## Completion Summary
A hurt body gains on town ground exactly what it gains outside: natural healing, twice as fast at rest. Friend or enemy makes no difference, nor does the run profile. Fights in towns end sooner and hurt townspeople stay hurt longer; the effect on deaths is unknown.
