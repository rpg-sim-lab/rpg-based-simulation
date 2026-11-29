---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN
phase: done
date: 2026-11-29
tags: [combat, lifecycle]
---

# TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN

## Title
A body killed in the actions phase still takes its move in the same tick, so an opportunity attack kills it a second time and the killer is paid twice

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-29. HARD (death authority and the XP law). The defect is in main's code (inspected) but hasn't been seen on main; PERC-02b (3b, #1024) exposes it.

Found by: the 2 remaining #1024 reds after #1025 merged in: tests/mechanic_scenarios/test_evolution_xp_reward_value_differential.py, test_baseline_kill_grants_the_documented_level_1_xp_reward (expected 10, got 20) and test_defender_evolution_level_scales_the_xp_reward_proportionally (expected 50, got 0, which is 100 XP = one level-up with remainder 0).

Probe (lane A, executed): /mnt/data2/rpg-measure/perc02b_merge2/probe_xp*.py, archives of main 937a8af59 and head 83e77603b.

| arm | goblin XP |
|---|---|
| main, fixture as staged | 10, one KILL_REWARD merged at actions.py:365 |
| head, fixture as staged | 20 |
| head, orc's act stubbed to HOLD | 10 |
| head, orc scripted ATTACK | 10 |
| main, orc scripted ATTACK | 10 |
| main, orc scripted ENTITY_MOVE away | 10 (main's movement layer refuses the step: is_engaged read the goblin's task) |

On the head, the second KILL_REWARD is merged into the goblin's update at src/engine/pipeline_phases/movement.py:297 (`_merge_move_update`):
- The orc is killed in the actions phase.
- Then it decides PANIC_RETREAT the same tick.
- The movement loop's liveness guard reads the tick-start snapshot: `entity = state.entities.get(e_id)`; `if not entity or not entity.lifecycle.active` (movement.py:245-247, inspected on main).
- So the dead orc steps, and MovementSystem.resolve_move's opportunity attack (src/engine/movement.py:543-545, resolve_multi_attack, is_opportunity_attack=True) kills it again and pays the goblin a second time.
- No dedup by (source_id, KILL_REWARD) exists at apply (src/core/conservation.py:205-216, inspected).

Why main doesn't show it: main's engagement hold reads the hitter's task, so the orc neither flees nor is allowed to step. 3b removed that task read (by design, divergence 2.211). The latent path is inspected on main, not executed.

Same family as TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025): a later phase reads the tick-start snapshot instead of the bodies already resolved in that tick.

Overlap scan:
- search_docs and graphify (same-tick kill, movement liveness, opportunity attack, KILL_REWARD dedup) found the death-authority siblings (TCK-20261001, TCK-20260928, #1025), all done.
- Divergence 2.33 (opportunity-attack kill reward orphaned on the victim) is a different reward bug.
- Nothing open covers it.

## Scope
1. A body killed earlier in the same tick (its merged update says not alive / not active) takes no move in the movement phase. Read the live merged update or working entity, not the tick-start snapshot.
2. Designer rule before code: does the same rule belong in every later phase (a body dead this tick does nothing more this tick)? Or only movement now, with the others listed? Default: movement only, plus an inspected list of other phases with the same snapshot read, named in the ticket.
3. Tests:
   - a body killed in the actions phase that has a move queued doesn't move;
   - it's not attacked again;
   - its killer gets the kill reward exactly once;
   - a negative control: a living body with the same move still moves and pays its opportunity attack.
4. Bible and parity: docs/mechanics/02_combat_laws.md, next to "A Kill Is Final Within The Tick" (§2.230). Add a divergence entry and a combat_movement ledger entry.

## Out of Scope
- Turn order inside the actions phase.
- Deduplicating KILL_REWARD at apply. That's a second defence, and the designer says if it's wanted.
- 3b's own changes.

## Acceptance Criteria
- On main plus this fix, the probe shape gives the killer exactly one reward. After main merges into 3b, both XP tests pass with no test change.
- The tests above, plus tests/unit, tests/integration, tests/architecture and tests/mechanic_scenarios, are green.
- Kernel characterization pins and gate worlds: any moved output is reported with its cause. A repin is an owner ask.

## Related Tickets
- TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025, same family)
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024, which exposed it)
- TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND, TCK-20260928-ENTITY-DEATH-AUTHORITY-BOUNDARY-CHECK

## Related Docs
- docs/mechanics/02_combat_laws.md (Death; A Kill Is Final Within The Tick), docs/mechanics/01_entity_anatomy.md (XP), docs/guidelines/intentional_divergences.md 2.211, 2.230

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc02b_merge2/probe_xp.py, probe_xp2.py, probe_xp3.py (lane A scratch, executed)

## Related Code Areas
- src/engine/pipeline_phases/movement.py (:245-247, :285-297), src/engine/movement.py (:530-550), src/core/conservation.py (:205-216)

## Assumptions / Open Questions
- Scope 2 (every later phase or movement only) is for the designer.

## Durable state, lifecycle and clocks
- No new state. The guard reads the existing merged EntityUpdate or the working entity.

## Implementation Notes
- 2026-11-29 (rpg-implementer-3, owner X1 #715 7256876041): fix in src/engine/pipeline_phases/movement.py: `_killed_this_tick(entity, ent_upd)` mirrors CombatPatch.apply (alive_set, else hp+hp_delta clamped) and the loop skips a body killed this tick. Other phases that run after the first phase that can kill (action_routing, tick order) and read the tick-start liveness, NOT changed; tags per the designer's Q1 (inspected, none executed): (A) can double a death, reward, XP or transfer, a HARD ticket later only on an executed repro; (B) a harmless living-body effect.
  - position_swaps: (B). src/engine/pipeline_phases/movement.py:361-363 reads a/b liveness from the snapshot, so a body dead this tick can trade tiles with a living neighbour; positional only, no reward or transfer.
  - interaction_routing: (A). src/engine/pipeline_phases/interactions.py:29 reads `state.entities`, so a body dead this tick gets interaction progress at a node, ground item or corpse that interaction_enforcement then resolves, which can pay items to a dead body, or loot a corpse twice, next to the death transfer.
  - guild_visit: (B). src/engine/pipeline_phases/guild_visit.py:46 reads the snapshot; a dead-this-tick body gets guild quest project writes, no transfer or reward.
  - paid_information: (A). src/engine/pipeline_phases/paid_information.py:99 reads the snapshot; a dead-this-tick seeker can pay coin to a provider, a transfer from a body whose holdings the death transfer also moves.
  - occupancy: (B). src/engine/pipeline_phases/occupancy.py:69 builds the tile map from the snapshot, so the dead body holds its tile for one more tick.
- 2026-11-29: the owner chose X1, HARD M1 (#715 7256876041). Lane C fixes it on its own branch off main 937a8af59, before 3b merges. The S10 needs full unit, integration, architecture and tests/mechanic_scenarios, and reports the kernel pins and gate-world sensitivity. Scope 2 goes to the designer in parallel; the default is movement only, plus the list of other snapshot readers.

## Test Summary
Executed (rpg-implementer-3, 2026-11-30), S10 filter "not slow and not extra_slow":
- New unit file: red without the fix 2 failed / 2 passed (with a no-op guard stub, since the test imports the guard), green 4 passed.
- XP file on lane A's 3b head 5d0fb3f10: red without the patch (got 20 vs 10; got 0 vs 50), green with it (3 passed).
- tests/mechanic_scenarios 144 passed, 2 xfailed; tests/unit 11815 passed, 1 failed (test_live_anomaly_worker::test_worker_lifecycle_in_process, passes alone 9 passed; known TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN); tests/integration 1148 passed; tests/architecture 262 passed; tests/unit/engine checkpoint+digest 279 passed; mypy rc 0; import contracts 17 kept.
- Gap: no gate world was run; the gate-world read comes from the planned post-3b gate run.

## Files Changed
- src/engine/pipeline_phases/movement.py
- tests/unit/movement/test_body_killed_this_tick_does_not_move.py
- docs/mechanics/02_combat_laws.md, docs/guidelines/intentional_divergences.md (2.231), docs/parity_ledger/combat_movement.yaml (COMB-362)

## Completion Summary
A body killed earlier in the tick no longer takes its queued move, so no second opportunity-attack kill and no second kill reward. Movement only; the five later phases are tagged in Implementation Notes (A: interaction_routing, paid_information get their own reproduce tickets after merge).
