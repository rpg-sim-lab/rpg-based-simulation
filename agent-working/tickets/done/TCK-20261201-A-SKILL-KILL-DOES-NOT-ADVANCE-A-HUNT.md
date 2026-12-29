---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT
phase: done
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT

## Title
A skill blow counts for everything a plain blow counts for

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 8; src 50-120; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-01, post-M1, on rpg-designer's ruling (drafts/rpg-designer-act-proposal-applied-twice-ruling.md, 8020e8fb), found reading TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE. INSPECTED on bb1e4a661. Out of that ticket's scope.

- execute_skill has no evaluate_combat_victory, which ATTACK and AOE call, so a skill kill doesn't count for HUNT (INSPECTED; not executed, and no skill landed in the repro).

rpg-designer, 2026-12-29: ruled, and widened to every gap between the two copies of the blow. It is the first of four changes that give kinds a blow of their own; plan written.

## Scope
1. A skill kill advances a hunt quest, once, and is counted as a defeat by that enemy.
2. A skill hit on a group mate counts as betrayal, as a plain one does.
3. A skill hit the victim survives leaves the COMBAT_LOSS event (takes in TCK-20261225-A-SKILL-HIT-THE-DEFENDER-SURVIVES-EMITS-NO-COMBAT-LOSS-EVENT; its area and opportunity blows stay there).
4. A skill kill ends the killer's task in the same tick; a target out of reach or already down ends a held skill as it ends a held attack.
5. The skill used stands on the fight mark of the review record.

## Out of Scope
- The proposal strip (the parent ticket).
- Armour wear, area attacks, and which skill is chosen.

## Acceptance Criteria
- [x] Real kernel, default flags: a hunter's skill kill moves its hunt by exactly one; control: a plain kill does the same.
- [x] Real kernel: a survived skill hit leaves one event, a refused skill none.
- [x] A plain blow's result does not change.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE

Noted 2026-12-25: `QuestResolutionSystem.evaluate_combat_victory` is called only at src/engine/domain/combat_actions.py:79 and src/engine/domain/aoe_actions.py:87; the skill blow does not call it.

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT/ (investigation, plan, test plan; written before the work by rpg-designer)
- /mnt/data2/rpg-measure/wear_quest/out_wear_quest.json (row A)

## Related Code Areas
- src/engine/domain/combat_actions.py, src/engine/domain/skill_actions.py, src/engine/combat.py, src/engine/pipeline_phases/actions.py, src/core/update_models/combat.py, src/observability/review_record.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None new: the skill id on a blow lives for one tick.

## Problem
Skill blows and plain blows run through two copies of the same steps, and the skill copy forgets five of them.

## Approach
One resolution and one place for what follows a landed blow; a skill only brings its own attack, cost and rest.

## Revert Path
Revert the pull request; nothing is stored.

## Implementation Notes
- One resolution (`CombatResolutionSystem._resolve_blow`), one hunt step (`hunt_step`), one victim update (`defender_update`), and `SINGLE_TARGET_BLOWS` in the action phase. Where this differs from the plan: plan.md, "As built".
- Also found and fixed: a skill hit never applied the victim's grudge and bond, only the plain blow did.
- Seen, not changed (inspected only): area, group and opportunity blows also leave their social update on `CombatUpdate.social_upd`, which no apply step reads.
- After the fresh review: the old rule "out of range ends only an attack" in `tests/unit/actions/test_held_attack_out_of_range.py` now names both single-target blows, with eating as the control (gathering also ends when out of range); a scene reads the victim's defeat count and grudge in the final state; both kinds of attacker in every scene; three documents that still named only ATTACK corrected.
## Test Summary
- 2026-12-29: lifted onto main without the level-up change, which the owner holds (#1093 8170315719). No line of logic changed; checked again on the host, result in the pull request.
- One joint check of the three stacked skill changes on f4f5b2dbbf: 10,341 passed, 2 failed, 4 skipped; 976 world scenes passed (5 expected failures). One failure was this change's own test row: it used gathering as the action that range does not end, but gathering does end there and always did. The row now uses eating. The other failure belongs to the change above.
- That row and the type check again on 21d96e391a (`tests/unit/actions`, `tests/unit/combat`, `tests/architecture`): 717 passed, no new mypy error.
- The scenes on the code before this change (3d2d6f564e): 16 fail and 20 pass. The 16 are exactly the skill rows, for both kinds of attacker: no hunt step, no defeat count or grudge, no event for a survived hit, no betrayal, the task not ended, no skill name in the review record. Every plain-blow control passes, and so do the rows where nothing should happen.
- 2026-12-29: Joint host check on 57d902e695, the top of the three stacked skill changes after the lift onto main: 10,292 passed in units and integration, mypy 0 new errors; 1,628 passed in the world scenes, progression and simulation quality, 1 failed (the birth test that hangs on chance, already listed as known on main). Main 765faba3fc was merged in after it.

## Files Changed
- `src/engine/combat.py`, `src/engine/domain/combat_actions.py`, `src/engine/domain/skill_actions.py`, `src/engine/pipeline_phases/actions.py`
- `src/core/update_models/combat.py` (`FightBlow.skill_id`), `src/core/combat_constants.py`, `src/observability/review_record.py`
- `tests/mechanic_scenarios/test_a_skill_blow_counts_like_a_plain_blow_through_the_real_tick.py`, `tests/unit/combat/test_skill_blow_shares_the_plain_blows_steps.py`
- `docs/mechanics/02_combat_laws.md`, `docs/guidelines/intentional_divergences.md` (2.329), `docs/mechanics/04_strategic_cognition.md`, `docs/engine/kernel.md`, `docs/observability/review_record.md`
- `tests/unit/actions/test_held_attack_out_of_range.py`
## Completion Summary
A skill blow at one body now runs through the same resolution as a plain one and has the same after-effects: hunt progress, the defeat count, grudge and bond, betrayal of a group mate, the event for a survived hit, and the end of the killer's task. Left for its own ticket: area, group and opportunity blows (TCK-20261225-A-SKILL-HIT-THE-DEFENDER-SURVIVES-EMITS-NO-COMBAT-LOSS-EVENT).
