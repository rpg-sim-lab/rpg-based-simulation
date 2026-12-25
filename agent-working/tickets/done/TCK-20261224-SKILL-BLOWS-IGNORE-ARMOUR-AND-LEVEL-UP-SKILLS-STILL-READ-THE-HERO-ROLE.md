---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE
phase: done
date: 2026-12-24
tags: [combat, progression]
---

# TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE

## Title
Skill blows ignore armour and passives can be picked as attacks, so learning skills by level still reads the hero role

## Status
DONE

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
1. A skill blow is reduced by the target's defence by the same rule as a plain blow (docs/mechanics/02_combat_laws.md).
2. The skill picker offers active skills only.
3. A physical skill is its power times attack (rpg-designer's ruling on the Power Strike text, moved in by rpg-planner).

The level-up skill grant and `judge_power` were split out to TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL.

## Out of Scope
New skills; how a body chooses among skills (scored brain); points and attributes at level-up.

## Acceptance Criteria
1. A skill blow on an armoured target does less damage than on an unarmoured one, by the plain blow's defence rule.
2. A body that knows only a passive skill makes a plain attack.
3. A physical skill at power 1 equals the plain blow; strength is not added again.
4. One real-kernel scenario with default flags and a control.

## Related Tickets
- TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
- TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/01_entity_anatomy.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE/

## Related Code Areas
src/engine/domain/skill_actions.py; src/engine/rpg_depth.py; src/engine/tactical.py; src/engine/power_judgement.py; src/engine/evolution.py

## Assumptions / Open Questions
None open. The Power Strike text was ruled right (150% attack) and the formula changed to match.

## Durable state, lifecycle and clocks
None new.

## Problem
A skill blow ignored the target's armour: with strength 10 and attack 12, Power Strike did 24 whatever the target wore, where a plain blow did 6 against defence 4 (arithmetic, not a run).
A passive skill could also be picked as an attack.

## Approach
A skill blow runs through the plain blow's damage function; a physical skill is its power times attack.
The picker offers active skills only.

## Revert Path
Revert the PR.

## Implementation Notes
PR A (scope 1-3). rpg-planner approved the plan; rpg-designer ruled that the Power Strike text is right (150% attack), moved into PR A by rpg-planner.
- Skill blows run through `calculate_damage` with the plain blow's tactical modifiers; a physical skill is power x attack, unrounded; magical, elemental and hybrid keep their formulas. Splash takes the victim's defence only.
- `judge_power` unchanged here: it would read skills of another body, which the observer cannot know; counting only one's own makes the sides unequal; the band cuts are set on the current number. TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL must settle it.
- Readers of a skill's power or scaled damage outside the resolution: the picker (ranks by power, predicts no damage), `progression/leveling.py` (passive evasion), legality (no damage), frontend ClassHallPanel and InspectPanel (show the multiplier). None predicts a blow; none changed.
- The area attack's primary target gets no tactical modifier today (`resolve_aoe_attack` calls `calculate_damage` without them). Not changed.

## Test Summary
Result: q540 on 392cf4ff ran 4627 passed, 3 failed (one splash test stating the old rule, two human scenario rows with a setup fault), mypy and import contracts rc 0; rows fixed afterwards and not re-run on the host, so CI on the PR is the verdict.

## Files Changed
- src/engine/combat.py, rpg_depth.py, tactical.py, domain/skill_actions.py; src/core/skills.py
- docs/mechanics/02_combat_laws.md, attribute_progression_contract.md, damage_formula_contract.md
- tests/unit/combat/test_skill_blows_take_armour.py (new), test_aoe_splash.py, test_kill_xp_sites.py; tests/unit/core/test_rpg_depth.py; tests/mechanic_scenarios/test_a_skill_blow_takes_armour_through_the_real_tick.py (new)

## Completion Summary
Skill blows take armour, a physical skill is its power times attack, and passives are never attacks. The level-up grant and judge_power are TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL.
