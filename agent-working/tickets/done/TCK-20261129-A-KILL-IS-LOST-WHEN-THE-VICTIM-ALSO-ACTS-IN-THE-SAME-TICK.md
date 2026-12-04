---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK
phase: done
date: 2026-11-29
tags: [combat, lifecycle]
---

# TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK

## Title
A resolved kill is lost when the victim also has an action that same tick: the victim's failed-legality write overwrites the merged defender update

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-29. HARD (death authority), on main before PERC-02b. Found by the #1024 (PERC-02b, 3b) CI reds in tests/mechanic_scenarios. Lane A's diagnosis is in /mnt/data2/rpg-measure/perc02b_merge2/ (probe_c.py, executed).

Facts:
- **Main has it too (executed).** On main 8bf2d56e6: a scripted goblin 1 ATTACKs orc 2 (hp 1.0, adjacent, tick 0), and the orc is also scripted to ATTACK the goblin. The goblin's hit resolves lethal, but the orc ends at hp 1.0, alive and active. Its task ends `FAILURE / TARGET_INVALID`. Without the orc's action, main kills it.
- **The mechanism (inspected on the head, actions.py is identical on main; confirmed executed by counterfactual):**
  - src/engine/pipeline_phases/actions.py:236 loops `sorted(actors_with_tasks)`. The goblin acts first, and the loop's merge (≈366-368) writes the defender update into `refined_entity_updates[2]` and into `working_entities[2]`.
  - The guard at :238 reads `state.entities` (the pre-phase snapshot), so the dead orc still gets its turn.
  - `verify_action_legality` on the dead working orc gives TARGET_INVALID (src/engine/legality.py:194-195).
  - **:260 `refined_entity_updates[eid] = replace(ent_upd, task=failed_task)`.** `ent_upd` is the orc's ORIGINAL update, so this discards the merged defender update. The readiness-failure branch at :287 has the same pattern.
  - Counterfactual (scratch only): `replace(refined_entity_updates.get(eid, ent_upd), task=failed_task)` makes the orc die on main and on the head.
- **Why it surfaced now:** PERC-02b's observable-intent `coming_for` (src/engine/appraisal.py) means the orc no longer reads the goblin's task as "coming for me", so it picks its own ATTACK that tick. That makes 6 mechanic_scenarios tests red on #1024: test_combat_death_trace_encounterability x2, test_entity_death_authority_boundary x2, and test_evolution_xp_reward_value_differential x2. The wrong XP numbers come from the same lost kill.
- Overlap scan: search_docs and graphify (actions phase, failed task overwrite, defender update, same-tick kill). TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND (done) is the sibling for hazards; this one is the actions phase's own failure branches. Nothing open covers it.

## Scope
1. A failed-legality or failed-readiness write in the actions phase keeps every update already merged for that entity this phase, and changes only its task (:260, :287).
2. Rule for the designer before code: should a body killed earlier in the same actions pass still get its turn (the :238 guard reads the pre-phase snapshot)? The current result is a rejected action with TARGET_INVALID. Keeping that is fine if the record survives; skipping it changes rejection counts. Lowest-id-first ordering (who strikes first in a tick) is NOT in scope.
3. Tests: a kill on a victim that also acts in the same tick lands (hp 0, not alive, not active, death_reason COMBAT, kill reward granted), for both the legality and the readiness failure branches. Add a negative control with no victim action.
4. Bible/parity: docs/mechanics/02_combat_laws.md (victory outcomes) and the combat_movement ledger entry for same-tick resolution. State the rule in words.

## Out of Scope
- Turn order and simultaneity inside the actions phase.
- PERC-02b's own changes. 3b's 6 reds are handled on #1024 per the owner's answer.

## Acceptance Criteria
- On main plus this fix, the probe shape (victim acts in the same tick) kills the orc. The 6 mechanic_scenarios tests pass on 3b once this is merged in, with no assertion changed.
- The tests above, plus tests/mechanic_scenarios, tests/unit/engine and tests/integration/kernel, are green.
- The characterization fixtures and the gate: any moved output is reported with its cause. A repin is an owner ask.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024, which exposed it)
- TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND, TCK-20260928-ENTITY-DEATH-AUTHORITY-BOUNDARY-CHECK (death-authority siblings)
- TCK-20260809-COMBAT-STUCK-ATTACK-TASK-DEAD-TARGET (TARGET_INVALID history)

## Related Docs
- docs/mechanics/02_combat_laws.md, docs/engine/authoritative_pipeline.md, docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc02b_merge2/ (probe_c.py, probe_mech*.py; lane A scratch, executed)

## Related Code Areas
- src/engine/pipeline_phases/actions.py (:236-:290, :355-:372), src/engine/legality.py:194-195

## Assumptions / Open Questions
- The designer rules on whether a same-tick-dead actor still takes its turn (Scope 2).
- Does rejection telemetry count change with the fix? It shouldn't: the rejection is still recorded.

## Durable state, lifecycle and clocks
- No new state. The fix keeps the existing typed EntityUpdate merge.

## Implementation Notes
- 2026-11-29 (rpg-implementer-3): three sites fixed in src/engine/pipeline_phases/actions.py, each now `replace(refined_entity_updates.get(eid, ent_upd), task=...)`: failed legality (:260), failed readiness (:287), and the no-self-update annotate write (:383, folded in by rpg-planner). :238 guard and turn order unchanged; Scope 2 (does a same-tick-dead actor take its turn) stays OPEN for the designer.
- 2026-11-29: the owner ruled HARD M1, option A1 (#715 7254824036). Lane C fixes it on its own branch off main, before 3b merges. The S10 needs full unit, integration, architecture and tests/mechanic_scenarios. Moved kernel pins or gate worlds are an owner ask. Scope 2 (whether a same-tick-dead actor still takes its turn) stays open for the designer and isn't part of this fix.

## Test Summary
- Ticket-wording gap (inspected): a lethal hit cannot reach the readiness branch, since a dead working entity fails legality first. The readiness test therefore uses a NON-lethal hit and asserts the hp loss and last_hit fields are kept and the readiness rejection is recorded.
- Tests (executed): tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py, 5 tests: pass with the fix, 4 fail without it. The :383 test stubs `execute_action` (inspected: no real action found that gives a legal, ready actor no self-update).
- S10 (executed, not slow/extra_slow): unit 11676 passed; integration 1148 passed, 2 xfailed; architecture 262 passed; mechanic_scenarios 143 passed, 2 xfailed; mypy gate, import contracts (17 kept) and health gate rc 0; characterization pins in tests/unit/observability unmoved.
- Health gate reported 3 new / 2 worse violations (core_actions.py and others): drift against the baseline, not from this ticket (this diff touches actions.py only; inspected).

## Files Changed
src/engine/pipeline_phases/actions.py; tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py; docs/mechanics/02_combat_laws.md; docs/guidelines/intentional_divergences.md (2.230); docs/parity_ledger/combat_movement.yaml (COMB-361).

## Completion Summary
The three rebuilt-update writes in the actions phase keep what earlier actors merged and change only the task; a kill on a victim that also acts now lands. Open for the designer: whether a body killed earlier in the pass should take its turn (:238 guard) and turn order.
