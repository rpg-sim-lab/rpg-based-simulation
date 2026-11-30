---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP
phase: done
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP

## Title
A body at 0 hp stays alive and acts when two non-lethal hits in one tick together take its last hp

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30, "to reproduce", HARD in kind (death authority), on rpg-designer's read (drafts/rpg-designer-held-retreat-ownjob-read.md, sha256 64a40075). Found in the held-retreat own job; not caused by that branch (it changes candidate_selector.py only). Not looked for on BASE.

- EXECUTED (rows, read by the designer and recounted by rpg-planner): BRANCH 05a8f3a2d, newborn 40, /mnt/data2/rpg-measure/held_retreat/out_branch/wrapped.json. hp 18 at state 160; hp 0 and alive True at states 161 and 162 (last_hit_tick 160, attackers [8, 10]); it decided and stepped in tick 160 (to (40,18)) and again in 161 (to (40,19)); dead at 163. Nobody's kill reward is shown.
- INFERRED cause (inspected, main 6d7b8f93c): a non-lethal hit writes alive_set=True (combat.py:237, 312, 409; the class-A repro's DC row executed it); CombatUpdate.merge sums hp_delta and the last alive_set wins (update_models/combat.py:103); the applied patch uses alive_set over new_hp > 0 (patches.py:430). So an actions-phase hit and an opportunity hit in the movement phase, neither lethal alone, together give hp 0 with alive True.
- Divergence 2.61 doesn't explain it (rpg-designer, inspected): it delays `lifecycle.active` and the death record only for a body whose `combat.alive` is already False. The defect is `hp <= 0 and combat.alive`; the repro records hp, combat.alive, lifecycle.active and the death record per state, separately.
- #1025 (2.230) and #1027 (2.231) cover a hit that IS lethal; neither covers two that are only lethal together.

## Scope
1. **Repro first (executed), on current main.** One scripted tick through the real pipeline: a body at hp 18 takes one actions-phase hit and one opportunity hit on its step, neither lethal alone, together at least 18. Plus a living control (together under 18) and a single lethal hit control (dies normally, once). Report per tick hp, alive, active, death record, kill reward count and what the body did in the next ticks. Also the two hits from two actions-phase attackers (no movement), to separate merging from the movement phase.
2. **Count** states with hp <= 0 and alive True in an existing run or dump, and in the gate worlds if a run is ever ordered (no run now).
3. **If it reproduces:** the death must be classified in the same tick, one KILL or DEFEAT, one reward; the fix is ruled by the designer after the repro, never before. Tests for the repro shape; docs (ch01 death attribution, ch02), a divergence and parity in the same change.
4. **If it does not:** close as NOT REPRODUCING citing the repro and the guard.

## Out of Scope
- Any fix before the repro and a ruling.
- Reordering resolution, or dedupe of rewards at apply.

## Acceptance Criteria
- The repro's result is executed and recorded per field, with both controls.
- If fixed: no applied state has a body at hp <= 0 with alive True (hp <= 0 and combat.alive = 0).

## Related Tickets
- TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS (found here)
- TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025), TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN (#1027)
- TCK-20261129-A-HARD-LAW-FLAG-FOR-A-SECOND-DEATH-OR-A-SECOND-KILL-REWARD (a flag would show this class)
- overlap scan: search_docs (hp 0 alive two hits death authority): the same-tick combat plus hazard defect (2.62) and the passive death delay (2.61) are done; nothing open covers two non-lethal hits.

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Death Attribution, same-tick causes), docs/mechanics/02_combat_laws.md, docs/simulation/lifecycle_systems_contract.md, docs/guidelines/intentional_divergences.md 2.61, 2.62, 2.230, 2.231

## Related Stored Artifacts
- /mnt/data2/rpg-measure/held_retreat/out_branch/wrapped.json

## Related Code Areas
- src/core/update_models/combat.py, src/engine/combat.py, src/engine/patches.py, src/engine/movement.py, src/systems/lifecycle_systems/lifecycle.py

## Assumptions / Open Questions
- Cause is inferred until the repro.

## Durable state, lifecycle and clocks
None new: no field, no clock; a death is still classified once by the lifecycle resolver (death_record) from the persisted outcome_kind.
- None new expected.

## Problem
Two hits in one tick that are each non-lethal but together take the last hp left the body at hp 0 with combat.alive True (each non-lethal hit writes alive_set=True; the merge keeps the last): no death record, no reward, still acting for the rest of the generation. Also a hostile killed earlier in the tick (or earlier in the same movement pass) still struck the mover and was paid the kill reward. Executed on main 6d7b8f93c (rows A at hp 9 to 12, E1, E3, E4, E1x); AOE does not reproduce.

## Approach
Fix in the resolution, not the merge or the patch (designer b76411b5, 3727871d; owner #715 7281007424): the movement phase hands resolve_move a SlidingTick (the mover's applied body as `defender`, and a LIVE `dead` set); the opportunity group is resolved against the applied hp (DEFEAT, one reward to the group's primary attacker) and drops hostiles already dead this tick; one read-only hard-law flag LAW-ZERO-HP-NOT-ALIVE (hp <= 0 and combat.alive). Extraction (SlidingTick, _resolve_opportunity_group, three small helpers) so the code-health ceilings hold, no baseline raised. The dead-body-heals defect (H1) is its own ticket and branch.

## Revert Path
Revert the PR: no data, schema, or durable-state change; worlds that reached hp 0 alive on BASE fork on FIX (own job Z1 to Z3).

## Implementation Notes
- 2026-11-30: REPRODUCED on main 6d7b8f93c (executed by lane A, script 809517ff, /mnt/data2/rpg-measure/zero_hp_alive/out_zero_hp.json; 34 rows recounted by rpg-planner). Row A (actions-phase hit plus the opportunity group on the body's own step) at hp 9 to 12: hp 0, combat.alive True, active True, no death record, 0 kill rewards, for all 3 generations, still stepping. All three damage calls judged the tick-start hp; none lethal alone (4 + 8 = 12). A2 (two actions-phase attackers) has no defect; controls clean.
- 2026-11-30: rpg-designer's fix ruling (drafts/rpg-designer-zero-hp-alive-fix-ruling.md, sha256 b76411b5): every hit in a tick is judged against the health left after the hits already resolved, in phase order; hp 0 = dead that tick, by the hit that took it there. Fix in the RESOLUTION only: `resolve_multi_attack`'s `defender` is the mover with its update so far applied; not the merge, not the patch. Class DEFEAT, one reward to the opportunity group's primary attacker. A hard-law flag for `hp <= 0 and combat.alive` is in this ticket. Check the AOE splash row first (expected green). Tests 1-8, own job Z1-Z3 and docs are in the file. No src before the owner's yes and order.
## Test Summary
Red first on a scratch copy of main (6d7b8f93c): the two new files 13 red / 26 pass (the two mutant tests error there by design); on the branch 40 pass incl. the ranged-hitter row; mutants bite (tick-start defender brings back hp 0 + alive; a frozen dead set fails only E4).
Post-merge on 6044f8cf3 (merged main bb1e4a661): tests/unit/movement + observability + combat + test_move_completes_on_arriving_in_its_area + conflict04 + entity_target_navigation + tests/tools/test_generate_registry: 1731 passed, 1 skipped. Full tests/unit (before the merge, after the refactor): 12008 passed, 1 failed = the known live-worker flake test_live_anomaly_worker.py::test_worker_lifecycle_in_process. Integration: 1148 passed, 2 xfailed. Wiring files (-m ""): 2 + 13 passed. Chunk engine+architecture+mechanic_scenarios: branch 2 failed, 2102 passed; main same chunk same order: the SAME 2 failed (test_entity_target_navigation_tracks_live_position_through_kernel.py: tracks_the_opponents_live_position, is_not_frozen_while_the_opponent_moves), order-dependent and red on main too (green alone, TCK-20261130-TWO-NAVIGATION-TRACKING-TESTS-FAIL-ONLY-AFTER-THE-ENGINE-AND-ARCHITECTURE-CHUNK). mypy clean, code-health OK (extraction so the ceilings hold, no baseline raised), import contracts 17 kept.
Own job (joint with the dead-body-heals branch, lane C's kit): v4 under S9 #715 7285981654, 7286377586 and 7286872374; kit c9a3eec2, summary_v4_s1.txt d2f47beb060c (rc 0); designer stage 1 read 81fc74cb. Frontier_living_world s42 5000 t: BASE Z1 = 1 body-state (body 26, tick 906) with hp <= 0 and combat.alive, FIX 0. Crowded_frontier and urban_political: Z1 NOT EXERCISED (BASE 0 there). Z2: one paid reward per death; Z3: PASS. Final state hashes equal on crowded and urban; the frontier pin moved (BASE 1e0d2ccd, FIX d6a6c660) and its per-tick cause read is a BLOCKER for the merge and for any repin (an owner ask), not for the push. One seed; the deaths fork (31 on BASE, 29 on FIX), which is not balance evidence; wall time is not quoted (a lane A compile overlapped the window). Merge order: this branch first (the two death fixes conflict in hard_law_monitor.py and three docs).

## Files Changed
src/engine/movement.py (SlidingTick, _resolve_opportunity_group, resolve_move/_resolve_move_ladder take `sliding`), src/engine/pipeline_phases/movement.py (_applied_this_tick, live dead set, helpers), src/observability/hard_law_monitor.py (LAW-ZERO-HP-NOT-ALIVE), tests/unit/movement/test_opportunity_hit_resolves_on_the_sliding_hp.py, tests/unit/observability/test_hard_law_monitor_zero_hp_alive.py, tests/mechanic_scenarios/test_conflict04_movement_layer.py (spy signature only), docs: 2.255, Bible 01, ch02, parity COMB-363, registries/mechanisms.yaml notes, docs/REGISTRY.yaml.

## Completion Summary
The own job is recorded in the Test Summary above: Z1 1 body-state on BASE and 0 on FIX in frontier, NOT EXERCISED elsewhere; the frontier pin moved and its cause read is a blocker for the merge.
Result: DONE on the branch, not pushed. Every failure: (1) the known live-worker flake; (2)+(3) the two order-dependent navigation tests, red on main in the same chunk. No row moved; no repin. Own job Z1 to Z3 (joint spy with the dead-body branch) is its own S9 after this; the dead-body-heals defect (H1) is TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN. Observation not fixed here: nothing.

