---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES

## Title
A body puts on the better thing it carries

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 7; src M; layers 2

## Request Summary
Worn gear changes attack, defence and health, but nothing ever starts wearing: the function that picks a better item has no caller, no goal or action exists, and the change does not check that the body owns the item. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. A scored goal: how much better the best item in the bag is than the worn one, times the larger of bravery and safety. It bids inside 20 to 45.
2. A short act that costs a moment. The old piece goes back into the bag; nothing appears or vanishes.
3. The best item, not the last better one found; ownership is checked where the change is applied.
4. Who: a body that can wear or hold gear, by property. Is the starting kit of placed bodies worn? Count it; if not, this goal puts it on.

## Out of Scope
Buying gear. Looting rules. Item values. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body with a better weapon in its bag wears it and hits harder; a body with a worse one does not change; in a fight it does not change clothes.
- [x] Item count before and after is equal.
- [x] A change for an item the body does not hold is refused.

Where the proof stands (q829): wearing and not wearing run in the real kernel on a guard and a goblin. The fight case is the one part not run
in the kernel: it goes through the tactical decision pass in `test_wear.py` (struck from a distance, and a wolf beside a hurt body), so the
first box stays open. The refusal holds for wearing (`EquipmentUpdate.wear`); plain `slot_updates` stay unchecked, as ruled (below).

## Related Tickets
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED (gives bodies something to wear)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/ (plan.md, investigation.md, test_plan.md)

## Related Code Areas
src/core/equipment.py, src/ai/goals/, src/engine/patches.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Worn gear changes attack, defence and health, but nothing ever starts wearing: the function that picks a better item has no caller, no goal or action exists, and the change does not check that the body owns the item.

## Approach
An at-hand reflex, not a goal: with nothing to compare and no meal at hand the body gets an EQUIP task, and the action puts one carried item on.
Left out: any bid, held action or new durable field; a reward for a longer reach.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
Change of shape, ruled by rpg-planner 2026-12-26: act on the spot, the wish to buy is the goal. This replaces Scope 1 (the scored goal).
Evidence: the meal at hand is already such a reflex (`tactical_rest.food_at_hand`, issued under `not due`, carried out by
`CoreActions.execute_survival`).

Merges after the own-reach PR (TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH, branch rpg-archer-reach): this branch is stacked on it.

- `engine/wear.py`: `wear_choice`, `wear_update` (the EQUIP handler), `take_off_what_left`. `EquipmentService.best_wear` ranks the bag.
- `tactical_rest.gear_at_hand`; `tactical._act_at_hand` (meal first); reflex `EQUIP_CARRIED`; "EQUIP" in the survival tuples.
- Ownership: the handler picks only from the bag, and `EquipmentUpdate.wear` (a transient update field) is dropped at apply when the item is
  not in the post-update bag. Plain `slot_updates` stay unchecked (rpg-planner read of b94598ef1): three existing tests and the flag-off
  progression resolver set a slot with no bag item.
- Progression `EQUIP_ITEM` (`domains/progression/resolver.py`) puts `iron_sword` on any body with no ownership or reach check. Default flags do
  not reach it: its only caller is the progression conversion phase, gated by `ENABLE_PROGRESSION_EVOLUTION` (OFF, no profile turns it on), so
  it is left as it is. It must ask `wear_choice` before that flag is turned on.
- Reach weight (#1093 7651336050, not a ban): `EquipmentService._wear_score` takes `wear_reach_loss` (6, body model) off a weapon per tile it
  is short of `base_range`, carried and worn alike. `get_gear_score` is unchanged, so shops and bosses do not move.
- The two body model fields are in `content/wear_fields.py`; `content/schema.py` is at its module-length ceiling.
- `execute_survival` handles EQUIP in its final return, to keep `CoreActions` inside its class-length ceiling.
- Body model field `wear_min_gain` (0 for the three humanoid models).

PR body facts (computed from `int(atk^2/(atk+2*def+1))` and spawn stat profiles, not run; accuracy, crits and wounds ignored):
- Guard 12/4 -> 22/9 with sword and leather. Step cost 10.0 -> 11.7 at agility 5 (worn weight 11).
- Blows to kill / blows to die, before -> after: goblin raider 5/24 -> 3/40; wolf 7/20 -> 3/30; orc brute 25/10 -> 11/15 (now the guard wins);
  warlord 30/8 -> 10/10 (was a loss, now even).
- Watch after merge: guards killed, and killed by guards.

Limits: a reach-3 archer leaves a sword worth 12 or less in the bag and wears a stronger one, reaching 1 while it does; a longer reach than
the body's own earns nothing, which role start gear (archers with a basic bow) needs looked at; plain `slot_updates` are not ownership-checked
(see above); a broken slot takes nothing until repaired; a body
with no declared body model wears nothing; a spawned body's step cost is 10.0 until its first recompute, and 10 - agility/10 after taking all off.

## Test Summary

CI on #1423: the live counter in test_nightly_batch_metrics.py dropped the step a body took on the tick it died, which the record counts; the test is corrected (ruled by rpg-planner). The wear change moves fights so that a body now steps and dies on one tick.
Result: q829 passed on 2245a2792: wear unit and scene 54 passed; tests/unit/engine 3028 passed, 3 skipped; tests/architecture 406 passed; mypy 0 new; code health OK; import contracts 17 kept.
q824 (earlier head): 3026 passed, 1 red, a fight row whose wolf shared the body's faction and so was no threat; the scene was fixed, the assertion kept.
Known gap: the fight case is not run through the real kernel.

## Files Changed
- data/content/living/body_models.yaml
- docs/core/items_and_inventory.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- registries/mechanisms.yaml
- src/content/schema.py
- src/content/wear_fields.py
- src/core/equipment.py
- src/core/reflex_id.py
- src/core/update_models/combat.py
- src/engine/apply.py
- src/engine/domain/action_router.py
- src/engine/domain/core_actions.py
- src/engine/patches.py
- src/engine/pipeline_phases/actions.py
- src/engine/tactical.py
- src/engine/tactical_rest.py
- src/engine/wear.py
- tests/mechanic_scenarios/test_a_body_puts_on_the_better_thing_it_carries.py
- tests/unit/engine/test_wear.py
- agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/test_plan.md
- agent-working/tickets/inprogress/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES.md (moved from todos)

## Completion Summary
A body with nothing to compare now puts on the best thing it carries, one item per turn; a worn slot clears when its item leaves the bag, and a
weapon shorter than the body's own reach is weighed down. It does not do so in a fight. Not proven in a kernel run: the fight case.
