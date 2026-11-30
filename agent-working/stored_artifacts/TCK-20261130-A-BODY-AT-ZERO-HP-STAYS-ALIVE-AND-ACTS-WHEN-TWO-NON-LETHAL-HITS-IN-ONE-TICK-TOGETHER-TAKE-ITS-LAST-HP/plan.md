---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP
artifact_type: plan
tags: [combat, lifecycle]
---

# Plan

By rpg-implementer, 2026-11-30, before code. Source: fix plan text (sha256 17aba0cb8cc42ec0b3de68bcfa556d42d9f33e11c1aa0ef59570d925fc09c033, accepted by rpg-planner), designer rulings b76411b5 and 3727871d, owner yes #715 7281007424. Revert path: revert the PR; no data, no schema.

Per the designer's rulings b76411b5 (section 2: resolve the opportunity attack against the mover's sliding combat; section 5: tests 1 to 8) and 3727871d (section 1: both sides, the attackers list too). It waits for the owner's yes.

## 1. The exact change sites
1. src/engine/pipeline_phases/movement.py:65-77 `_killed_this_tick(entity, ent_upd)`: today it applies `ApplyPath._apply_entity_update(entity, ent_upd)` into a local `after` and returns only a bool. Split the body out: a helper `_applied_this_tick(entity, ent_upd) -> EntityState` returning `after` (with the same short-circuit: no combat and no lifecycle part returns `entity` itself), and `_killed_this_tick` becomes `not after.combat.alive or not after.lifecycle.active` over it. Computed ONCE per mover.
2. src/engine/pipeline_phases/movement.py:261-266 (the loop): `entity = state.entities.get(e_id)` stays the tick-start body; replace the call `_killed_this_tick(entity, ent_upd)` at :265 by `applied = _applied_this_tick(entity, ent_upd)` and the same skip test on it, so the applied body exists once per mover with no second apply. The set is LIVE, not frozen: a `dead_this_tick: set[int]` created before the loop (near :258) and seeded with the ids of every body whose merged update (in `refined_entity_updates`) leaves it dead (same helper, only entries with a combat or lifecycle part), and then ADDED TO inside the loop whenever a mover's resolved step kills a body in this same pass (the mover itself, when `applied` is dead after its own opportunity group, and any other body the group's result kills). It is read when each mover's group is resolved, so a mover DEFEATed earlier in the pass (E4: M1 dies, adjacent M2 steps later in the pass) no longer strikes. A set computed once before the loop would miss exactly that case (E4 on main: M1 hp 1 dies, M2 takes 4, hp 96, last_hit_attackers [1]); mutant below. Passed to `resolve_move` as a read-only view (frozenset copy) per call.
3. src/engine/pipeline_phases/movement.py:303: `MovementSystem.resolve_move(state, entity, nav_target, mode=mode)` gains two keyword arguments: `defender=applied` (None when `applied is entity`, i.e. nothing merged) and `dead_this_tick=frozenset(dead_this_tick)` (the live set's current value at that mover).
4. src/engine/movement.py:375 `resolve_move(...)` and :393 `_resolve_move_ladder(...)`: both gain `defender: Optional[EntityState] = None, dead_this_tick: frozenset = frozenset()`; `resolve_move` passes them on at :384. Defaults keep every other caller (tests, other phases) byte-identical.
5. src/engine/movement.py:536-544 (the opportunity block): (a) the attackers list drops a body in `dead_this_tick` (`if attacker and attacker.id not in dead_this_tick`); (b) the call becomes `resolve_multi_attack(attackers, defender if defender is not None else entity, state_or_context, is_opportunity_attack=True, is_lethal=False)`. When every attacker was dropped, `if attackers:` is false and no hit is resolved (E1). The `engaged_hostiles` list at :516 itself is NOT changed (it is also read by the evasive flight and the felt-lethal hold, which stay tick-start).
6. src/engine/combat.py:322-419 `resolve_multi_attack`: NO change. It already judges `defender.combat.hp` (combat.py:352 for each attacker) and `alive_set = not is_kill`; handed the applied body, it classifies against the sliding hp, with DEFEAT (`is_lethal=False`) and the group's primary attacker credited. The reward attribution (`combat_update.attacker_id`, movement.py:545-560) is unchanged.
7. The hard-law flag: src/observability/hard_law_monitor.py `HardLawMonitor.check_entities` (:85): a read-only check that flags an applied entity with `combat.hp <= 0 and combat.alive` ONLY (the designer's rule: the second flag, a dead body with hp > 0, is class B and would fire today on every H-type body, so it is not added); same dirty-set scoping as the existing checks. It only reads and returns `HardLawViolation` rows like the lodger check (:43).
8. Docs in the same change: ch02 (the one-sentence law and the covered-phase line), Bible 01 Death Attribution (one clause), divergence 2.231's list, a new divergence (Bug Fix), the parity row for the 2.230/2.231 family.

## 2. What stays tick-start (deliberately)
- The `entity` the rest of `resolve_move` reads: the felt-lethal hold (`_held_by_felt_lethal_swing`), the evasive style (`live_action_style`, `is_evasive_flight`), navigation, position, readiness: feeding them this tick's hit would change when bodies step (designer: a separate question).
- The attackers' own atk, position and readiness (only a body its merged update leaves dead is dropped).
- `engaged_hostiles` (movement.py:516) and `LegalityServiceV2.get_engaged_hostiles` (legality.py:548-580): unchanged; the dead-attacker filter is applied at :536-541 instead, so the evasive skip logic keeps its input.
- `CombatUpdate.merge` (`alive_set` last wins) and `patches.py:430` (`alive_set` over `new_hp > 0`): not touched (designer section 2: not the merge, not the patch).
- Not this ticket: an attacker that already acted, moved or lost reach this tick; the healing writers: the H1 row (a dead body left at hp > 0 heals and reads alive True again) reproduced and is its own ticket, TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN. No third change site in this plan.

## 3. Tests 1 to 8 (designer section 5) mapped to files; each fails on main where it is the changed behaviour
New file tests/unit/movement/test_opportunity_hit_resolves_on_the_sliding_hp.py (sibling of tests/unit/movement/test_body_killed_this_tick_does_not_move.py), built like it (`MovementPhase.route_movement_intent` plus a merged actions-phase update) AND a pipeline-level class (`AuthoritativeApplyPipeline.refine` plus `ApplyPath.apply_generation`, as in my repro rows):
1. row A at hp 9 to 12 (parametrized): DEFEAT in the same generation, alive False, one death record, one corpse, one KILL_REWARD to the group's primary, and the body's position equal to what the hp 5 to 8 rows give today.
2. boundary rows hp 8 (DEFEAT) and hp 13 (lives at hp 1); hp 12 totals 4 + 8 exactly.
3. control: no actions hit: the opportunity rows are byte-identical to main (a golden compare against the main run's rows).
4. control: A2 unchanged (two actions-phase attackers; in tests/unit/combat or the same new file), and a lethal actions hit still takes no step (#1027's own test file stays green).
5. evasive flight: no opportunity attack; unchanged (the `is_evasive_flight` path).
6. the hard-law flag: tests/unit/observability/test_hard_law_monitor_zero_hp_alive.py (a new file; the existing tests/unit/observability/test_observability_hardening.py is the neighbour to read first): fires on a hand-made `hp 0, alive True` state, silent on every row above after the fix, and red-first on main's row A.
7. the AOE row, only if it reproduces: tests/unit/combat/ (a file next to the actions-phase AOE tests), with its own KILL expectation (AOE is lethal by default).
8. mutant: hand the tick-start entity again (`defender=None`): tests 1 and 2 fail (a mutant test inside the new file).
9. the sibling rows as tests in the same new file (all four reproduce on main, so each is red-first): E1 (H killed by X, then M steps: M is not hit by H, M.last_hit_attackers has no 3); E2 control (H alive: M is hit, unchanged); E3 (H killed by X, H2 alive: only H2 strikes); E4 (M1 is DEFEATed by its own step earlier in the pass, adjacent M2 steps later: M2 is not struck by M1, hp 100 and last_hit_attackers empty; E4c control: M1 alive still strikes M2 lawfully (hp 96, [1]); E4n control: M2 stays, untouched).
10. mutant for E4: freeze `dead_this_tick` before the loop (never add inside it): test 9's E4 row fails (M2 hp 96, [1]); E1 to E3 stay green under that mutant, which is what proves E4 is the row that needs the live set.
11. E1x, reward recipient (on main the reward for the M kill goes to the DEAD H: intent at engine/combat.py:386 source_id 1, 10 xp, and H's evolution_points go 0 -> 10 while dead). After the fix: a dead H neither strikes nor receives anything: M (hp 4) is not hit by H, no KILL_REWARD intent has the dead H as its killer, H's evolution_points stay 0, M lives with hp 4. Red-first on main in the same new file.
The H rows (a dead body at hp > 0 healing back to alive True) are NOT in this plan: they are TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN.
A kernel-level scenario: tests/mechanic_scenarios/test_zero_hp_alive_through_the_kernel.py (the newborn case of the held-retreat read, if it can be built with a short scripted setup).

## 4. Order and gates
A short branch of its own, after the held-retreat PR and before item 4's slice 1 (designer). Gates as for the closing-step PR: unit, integration, architecture, mechanic_scenarios, checkpoint/digest by name, mypy, code health, import contracts, and the registry no-drift check; the own job (Z1 to Z3) is its own S9 after the build: Z1 = the bodies with `hp <= 0 and combat.alive` in applied states, Z2 = one death record and one kill reward per death, Z3 (as amended by the designer) = the flag is checked on dirty bodies only, so every body counted in Z1 is flagged at least once and no body outside Z1 is flagged (the flag set equals the Z1 set).
