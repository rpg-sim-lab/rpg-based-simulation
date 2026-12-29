---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-SKILLS-BY-NATURE-AND-NEED
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-SKILLS-BY-NATURE-AND-NEED

## Title
Skills by nature and need: every kind has a blow of its own, and any clever body can learn one

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 12; src 150-300; layers 3

## Request Summary
Part 1b of the character building design (rpg-designer), approved by the owner on 2026-12-27 (#1093 8122652005; skills from many sources with requirements: 8120809778). What a player sees: wolves bite hard, orcs strike heavily, any clever body can learn Power Strike.

## Scope
1. A skill row names its sources and its requirements. A body learns a skill when one source is present and all requirements hold.
2. Sources in this part: *natural* (from the kind and its body, from an age) and today's level unlocks. The other sources come with the parts that need them; no field without a reader.
3. Requirements in this part: a body part or natural trait, a least attribute, an earlier skill, wits. Never a kind, role or class name. The form of a requirement and its one check know nothing of skills, because gear will use the same row later (design v6, gear part, #1093 8139326136; it adds free hands). Build nothing for gear here. The hero-role test in the level-up grant goes, with its name_switch_allowlist entry.
4. A skill is an accent: rest time of about six blows, in data (today 3 to 5 ticks, less than one blow).
5. Simple strikes only: natural skills made of the effects that exist. First values by common sense, no tuning.
6. `verify_skill_legality` is deleted (no caller, misreads the ready tick); PROG-077 and PROG-084 then cite code that runs.
7. A learned skill records an event in this change (who, which skill, which source); a weight row or an unscored reason with it.
8. The first piece of choosing (rpg-designer ruling 2026-12-28, design v6): among the ready skills the body can afford and that are in reach, it takes the one that does most damage TO THIS ENEMY by the damage formula, not the largest power number; ties by skill id. When none beats the plain blow, it strikes the plain blow. Today `src/engine/tactical.py:198` takes the largest power number, so from an attack of 18 up a body picks Fireball (attack + 9 at wits 5) over the better Power Strike (1.5 x attack). The estimate uses the one damage formula, not a copy.
9. First natural strikes (rpg-designer, checked 2026-12-28): Bite (new, physical, attack x 1.5, reach 1, needs strong jaws: wolf, spider, lizardfolk); Heavy Strike (exists, x 2.0, needs heavy arms: orc, undead); Arcane Burst (new, magic, power 2, reach 2: spirit). The kind's row lists the skill, the skill's row names the need.
10. Owner's boundaries (#1093 8142743587): "Natural attacks must use the shared combat framework without double-counting their contribution to base Attack." A kind's Attack already holds its natural weapons, so a strike only multiplies it and adds no weapon number. "Initial skill selection can remain focused on damage-oriented skills; broader utility-based evaluation can follow later."
11. A skill's own reach counts: today a skill is weighed only when a plain blow is legal, and the blow is checked against the body's own reach, so Arcane Burst at reach 2 would never be used at 2 tiles (design check of the skills-into-data plan, 2026-12-29).

## Out of Scope
Choosing by cost, by finishing blow or in combinations (part 2b); new effects; practice and how well a skill is known (part 2); what a skill costs in stamina (part 4); how an observer judges a skill user: it may stay blind at first, at one skill in six blows it adds about 8 to 17%.

## Acceptance Criteria
- For results by kind in the daily report, the skill used stands on the fight mark of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- Real kernel, default flags, two kinds: a wolf uses its natural bite and an orc its heavy blow in a fight; the control body without the needed body part never does.
- A clever body that is no hero learns Power Strike at its level; a dull one does not.
- A body that knows two ready skills uses the one that hurts this enemy more, and the plain blow when no skill is better; a unit row covers attack below and above the crossing point.
- A kind's plain blow is unchanged by this change; the bite's damage is the shared formula with the skill's factor and nothing else, held by a unit row.
- Over a long fight a skill comes about once in six blows.
- Every least-attribute value is reachable: only strength, vitality and endurance rise with a level today, so the plan lists, per skill, the value beside what an ordinary body of the kinds it is meant for has at birth and at the level it learns the skill; a unit row holds it for every skill row.
- No skill gain reads a role, class or kind name.
- A checkpoint written before the change loads, and its bodies keep what they learned.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (part 2c)
- TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA (goes first)
- TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL (replaced by this ticket)
- TCK-20261201-THE-SKILL-LEGALITY-CHECK-HAS-NO-CALLER-AND-READS-A-COOLDOWN-WRONG (scope 6 does it)
- TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT (before or with this one: skill kills become common)
- TCK-20261225-A-SKILL-HIT-THE-DEFENDER-SURVIVES-EMITS-NO-COMBAT-LOSS-EVENT (same reason)

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/core/attributes_and_classes.md; docs/mechanics/02_combat_laws.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/evolution.py; src/progression/leveling.py; src/engine/tactical.py; src/engine/domain/skill_actions.py; src/engine/legality.py; data/content/living/species.yaml; the skill data of part 1a

## Assumptions / Open Questions
- Needs a design-fit review on its plan: a shared mechanism with later users (classes, teachers, scrolls, inheritance).
- Bodies at world start and bodies born must both get their natural skills; the plan names both build paths.
- Fights get harder for some kinds. Shifts in survival are disclosed, not tuned.

## Durable state, lifecycle and clocks
`learned_skills` exists and is kept for life. Nothing new is stored: sources and requirements are data.

## Problem
Only heroes learn skills, by level alone, and a skill can land on every blow.

## Approach
Rows with sources and requirements, one place that decides what a body learns, natural skills given where a body is made or reaches the age.

## Revert Path
Revert the pull request; bodies made in between keep unknown skill ids, which readers already ignore.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
