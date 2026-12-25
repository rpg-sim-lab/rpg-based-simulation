---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN
artifact_type: plan
date: 2026-12-25
tags: []
---

# Plan: a carrier with no goal stays

## Goals that already send a carrier to town (by reading, nothing run)
| Goal | When a carrier gets it | Where | Goods on arrival |
|---|---|---|---|
| TOWN_RETURN | (sleep debt + hunger)/2 + 40 x stacks/max slots + low-HP bonus >= 20: a fed, healthy body needs half its slots used | town centre | nothing is sold or stored |
| RESOLVE_BLOCKER | only after an inventory-full result raised a bag blocker | town centre if no other point | nothing by itself |
| COMBAT_RETREAT | a present threat, hurt | town centre | none |
| HUNGER sell step | hungry, no inn in reach, keeps coin, spare goods, knows a shop in its leash | that shop | sold: the only walk-to-sell |

Inn, rest, search, adventure, guild, occupation and social routes move no goods. There is no deposit or home-storage walk (the deposit action has no caller).
So a fed, rested, healthy carrier with a bag under half full has no goal that takes its goods anywhere. Standing on a town tile sells and stores nothing (only the town heal and shops seen on the way).

## Change
1. intelligence.py: delete the fast path's town block and the bridge's town block, with the imports and the now unused `has_nav_update` uses that only fed them.
2. redirection.py: delete step 3 (return to town).
3. Delete town_targeting.py and `regroup_to_town_update` (no caller left).
4. Docs: the town walk sentences in ch04 section 1 and kernel.md; known_limitations line for TCK-20261201 if closed.

## Tests that change
- test_fused_strategic_pass_fast_path_characterisation: the REGROUP_HOME rows become "no target".
- test_strategic_regroup_keeps_the_step_time: subject removed with the write; delete the file.
- test_pursuit_objective_survives_the_off_cadence_strategic_pass: the control that expects REGROUP expects no target.
- test_redirection (nearest town tile) and test_intelligence_routine_blockers (nearest town tile): delete those cases.
- test_propose_target, test_held_move_mode_overwrite: drop the builder cases; keep the held-move rule tested through another writer.
- Static allowlists: test_true_map_place_lookups_have_an_allowlist, test_target_purpose_static, test_propose_target_single_path, test_hold_mode_reset: remove the rows of the deleted writers.
- New: a suppressed destination sets no target and the body decides again.

## Scenario (real kernel, shared runner, default flags)
Control: the same scene on the main tree (and the earlier traces).
1. Goblin with goods, no goal: does not walk to town.
2. Worker with a bag past half: still goes by TOWN_RETURN (run long enough for a need to win; report what it does with goods and no goal).
3. Carrier with a need: keeps the need's target.
4. Townsperson with goods and no goal: count goods sold or stored with and without the fallback, split by whether a hunger goal was held (sell-step sales do not count for the fallback). A drop is disclosed; stop only if a body then goes hungry for lack of coin.
Count ticks with no goal per body, before and after.

## Not done here
No new goal, no weight change, STRAT-260, the held-move row and divergence 2.272 (milestone).
