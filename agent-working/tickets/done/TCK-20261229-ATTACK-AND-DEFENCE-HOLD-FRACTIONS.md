---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS

## Title
Attack and defence may hold fractions

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 40; src 100-250; layers 3

## Request Summary
Approved by the owner on 2026-12-29 (#1093 8171585807): attack and defence may hold fractions; the final damage is still cut down to a whole number. First of the changes that must land before the level-up points (#1093 8170315719).

## Scope
1. The attack, the defence and their two base terms hold fractions. A point of strength gives half a point of attack, a point of vitality 0.3 of defence, each time.
2. Nothing on the way cuts them: attribute terms, spawn, class growth, gear, traits, wounds.
3. The damage is cut down to a whole number at the end, at least 1, as today (3.9 becomes 3).
4. Pages and exports show one decimal at most.

## Out of Scope
New attribute uses, health in fractions (health stays whole), any change of a formula or a number in data.

## Acceptance Criteria
- One point of strength more gives exactly 0.5 more attack, one of vitality 0.3 more defence, at every height.
- A body spawned from a profile has exactly the profile's attack and defence, also after its stats are derived again.
- Ten times the same derivation gives the same number, bit for bit; the sum in another order of bodies too.
- Damage is a whole number, at least 1.
- An old save loads.
- Real kernel, default flags, two kinds or more, a final result and a control.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- Builds on TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST.
- TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE builds on this.
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
Mechanics Bible 01 (derived combat stats) and 02 (damage formula), the damage formula contract, the attribute progression contract.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS/`

## Related Code Areas
The derivation of combat stats, the blow choice, the damage sum, the builder.

## Assumptions / Open Questions
No new version of the state hash: no field is added or removed. The hashes of worlds move because the numbers do.

## Durable state, lifecycle and clocks
The four numbers exist already and are saved; only their kind of number changes. No new state, no clock.

## Problem
Half a point of attack from strength and 0.3 of defence from vitality are cut away, so four of ten points of strength and two of three of vitality show nothing.

## Approach
Let the four numbers hold fractions from the derivation to the damage sum and cut only the damage.

## Revert Path
Revert the PR. A save made with it holds fractions, which the older code reads too.

## Implementation Notes
Run 1 (code) of the plan.
- Attack, defence and their base terms are floats. `without_float_noise` (six decimals) in `src/core/derived_stats.py` is used by the residual, the build of a body and the end of the derivation.
- `V2EntityBuilder.build` writes floats for every body, with or without final spawn stats.
- A save is a pickle: its whole numbers stay whole until the body's first derivation, so a loaded state hashes as it was saved. No new version.
- No cut of attack or defence exists in class growth (tier and breakthrough bonuses add whole attribute points).
- Left as they are: `int()` on the wound penalties (whole numbers where made), `int()` in attribute gains at level-up and on health (attributes and health stay whole), `atk_delta`/`def_delta` (whole amounts added), content schema fields (whole numbers).

- Run 2: the kernel scene and the words. No `src/` change.

Fresh review, 2026-12-29 (planner took these in): a derived 0 could come out as a negative zero, whose saved text differs from a plain 0, for a body with defence 0 at some heights of vitality; the one rounding now ends in a plain zero and the round-trip test compares the written form. Two more old expectations of cut numbers (tier 5 guardian 17.5 defence, level 3 body 17.5 attack), one type, one doc table and the words about where one decimal is shown. The scene's blow counts were worked out again by hand and hold.

## Test Summary
Checks on the host, in two halves: 5,019 passed on the engine, world building, quest and content tests, type check clean; five failures there were the recorded digests of one sample state (attack 10 is written 10.0). The newest digest was recorded again, and the older four are still reproduced from the same state with whole numbers, so nothing else in the saved form moved. Second half on the final head with main merged: 2,274 passed, type check clean.

New file `tests/unit/progression/test_attack_and_defence_hold_fractions.py`, by acceptance criterion:
- 0.5 attack per strength and 0.3 defence per vitality: the two `test_a_point_of_...` tests.
- Spawned value exact after derivation: `test_every_profile_comes_back_exactly...`, `test_a_built_body_holds_floats...`, `test_a_generated_body_keeps_the_fraction...`.
- Damage a whole number, at least 1: `test_the_damage_alone_is_cut_down...`; splash and magic skill uncut: their two tests.
- Old save loads and its body strikes: `test_a_save_with_whole_numbers...`.
- Also: wounds, page and hit report.
- Real kernel, two kinds, final result and control: `tests/mechanic_scenarios/test_half_a_point_of_attack_saves_a_blow_through_kernel.py` (human and orc, strength 5 as control against strength 6). Target: 39 health, defence 4, walled in. Attack 12 does 144/21 = 6.86, cut to 6, seven blows; 12.5 does 156.25/21.5 = 7.27, cut to 7, six blows. If the attack were cut to a whole number, 12.5 would be 12 and take seven blows, so the scene fails. With the old cut of the strength term, strength 6 gave 13 (also six blows); the scene fails there on the attack value 12.5.
- Not covered by a test: the same sum in another order of bodies (the sum is made per body, in a fixed order). The PR lines are the planner's.

Expected numbers changed (each follows from the rule):
| Test | Old | New | Why |
|---|---|---|---|
| `test_difficulty_scaling`, tier 4 hero defence | 12 | 12.5 | 5 x 2.5, no longer cut |
| `test_difficulty_scaling`, tier 3 goblin defence | 3 | 3.6 | 2 x 1.8 |
| `test_species_base_stats_preserved`, goblin base attack, defence | 6, 1 | 5.5, 0.5 | attribute terms 2.5 and 1.5 |
| same file, worker base defence | -1 | -1.5 | term 1.5 |
| same file, residual for attack, defence | computed from whole terms | 13.5, 2.1 | rounded residual |
| `test_progression_lifecycle`, attack | 12 | 12.5 | strength 5 |
| `test_campaign_orchestrator`, survivor attack, defence | 12, 6 | 12.5, 6.5 | strength 5, vitality 5 |

## Files Changed
`tests/unit/engine/test_proof_digest_contract.py`, `src/core/derived_stats.py`, `src/core/state.py`, `src/core/builder.py`, `src/progression/leveling.py`, `src/engine/rpg_depth.py`, `src/engine/combat.py`, `src/systems/world_systems/generator.py`, `src/api/presenters/state_presenter.py`, `src/observability/hit_events.py`, `tests/mechanic_scenarios/test_half_a_point_of_attack_saves_a_blow_through_kernel.py`, and the test files named above. Docs: Bible 01, 02 and 04, the damage formula, attribute progression, combat and progression domain contracts, divergence 2.339.

## Completion Summary
Attack and defence hold fractions from the derivation to the damage sum; only the damage is cut to a whole number.
