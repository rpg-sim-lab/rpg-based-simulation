---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE
phase: open
date: 2026-12-24
tags: [combat, progression]
---

# TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE

## Title
Skill blows ignore armour and passives can be picked as attacks, so learning skills by level still reads the hero role

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R3

## Estimate
files 10; src medium; layers 2

## Request Summary
Found by rpg-designer on 2026-12-24 while ruling on level-up growth (TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE). That ticket removes the role read from points and attributes. The skill grant keeps it until skill blows are fair, because opening the grant first would change almost every fight.

## Scope
In this order:
1. A skill blow is reduced by the target's defence by the same rule as a plain blow (docs/mechanics/02_combat_laws.md).
2. The skill picker offers active skills only.
3. `judge_power` counts the skills a body can use, or the ticket records why it does not.
4. The level-up skill grant goes to bodies whose wits band is medium or more, and reads no role. The owner approved this step on 2026-12-24 (#1093 8028119382).

## Out of Scope
New skills; how a body chooses among skills (scored brain); points and attributes at level-up.

## Acceptance Criteria
1. A skill blow on an armoured target does less damage than on an unarmoured one, by the plain blow's defence rule.
2. A body that knows only a passive skill makes a plain attack.
3. No level-up gain reads a role or kind name. testing-planner removes the name_switch_allowlist entry for EvolutionSystem.evaluate.
4. One real-kernel scenario with default flags and a control.

## Related Tickets
- TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/01_entity_anatomy.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
src/engine/domain/skill_actions.py; src/engine/rpg_depth.py; src/engine/tactical.py; src/engine/power_judgement.py; src/engine/evolution.py

## Assumptions / Open Questions
- Overlap with the scored brain's strike proposal is checked at plan stage.
- Power Strike's text says 150% damage; its formula is attack + strength x 0.8 x 1.5. Decide which is right.

## Durable state, lifecycle and clocks
None new.

## Problem
With strength 10 and attack 12, Power Strike does 24 damage whatever the target wears; a plain blow does 6 against defence 4 (rpg-designer's arithmetic, not a run). Its 3-tick cooldown is shorter than a swing, so it is used on every swing while stamina lasts.

## Approach
Make the blow fair first, then open the grant.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
