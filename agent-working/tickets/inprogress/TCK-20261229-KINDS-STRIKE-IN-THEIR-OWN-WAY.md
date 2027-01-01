---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY

## Title
Kinds strike in their own way: wolves bite, orcs strike heavily, spirits burst

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 60-150; layers 3

## Request Summary
Second half of part 1b of the character building design (rpg-designer), approved by the owner (#1093 8122652005, 8120809778, 8142743587). What a player sees: a wolf bites hard, an orc strikes heavily, a spirit hurts from two tiles away.

## Scope
1. A kind's own row offers skills (`natural_skills`), the second source beside the level list.
2. A body has them from the start, in every place bodies are made, and is asked again at each level-up. A skill a body is born with is no event.
3. Bite (new, physical, attack x 1.5, reach 1, requires strong jaws: wolf, spider, lizardfolk); Heavy Strike (exists, x 2.0, requires heavy arms: orc, undead); Arcane Burst (new, magic, power 2, reach 2, requires a spiritual body: spirit).
4. Owner's boundary (#1093 8142743587): "Natural attacks must use the shared combat framework without double-counting their contribution to base Attack." A kind's Attack already holds its natural weapons, so a strike only multiplies it and adds no weapon number.

5. A natural strike is an extra blow with cost and rest. The normal attack, always ready and free, is another thing: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC.

## Out of Scope
The normal attacks of the kinds; natural weapons with a property of their own (gear part); skills from an age; how an observer judges a skill user (the plan says why it may stay blind at first).

## Acceptance Criteria
- Real kernel, default flags, three kinds: a wolf, an orc and a spirit use their strikes in a fight and win in fewer blows; the same bodies from a catalog without the offer never do.
- A kind's plain blow is unchanged; the strike's damage is the shared formula with the skill's factor and nothing else, held by a unit row.
- A founder, a spawned body, a newborn, a risen body and a camp body of a kind with a natural strike all have it; a new way of making bodies that forgets it fails a test.
- A kind gets a natural strike by editing data only.
- A checkpoint written before the change loads; its wolf learns Bite at its next level.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (part 2c)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (goes first, with a daily run between)
- TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/core/attributes_and_classes.md; docs/mechanics/02_combat_laws.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
src/content/skills.py; src/engine/evolution.py; the five places where a body is made; data/content/living/species.yaml; data/content/progression/skills.yaml; data/content/foundation/traits.yaml

## Assumptions / Open Questions
- Fights get harder for some kinds. Shifts in survival are disclosed, not tuned.

## Durable state, lifecycle and clocks
`learned_skills` exists and is kept for life. Nothing new is stored: offers are data.

## Problem
A wolf has no bite and an orc no heavy blow: every kind strikes the same plain blow.

## Approach
The kind's row offers a skill; the learning built before asks for it when a body is made and at each level-up.

## Revert Path
Revert the pull request; bodies made in between keep unknown skill ids, which readers already ignore.

## Implementation Notes

Run 1 (the rows and the skills a body begins with). The ticket stays in progress.
- Rows: traits `strong_jaws`, `heavy_arms`; skills `bite`, `arcane_burst`; `HEAVY_STRIKE` now requires `heavy_arms`; species field `natural_skills` on six kinds; load refusal in `src/content/skill_checks.py`.
- Heavy Strike had no source before this change (no level row, no class, no profile; only tests put it on a body directly), so no body loses anything by the requirement.
- `starting_skills(offers, facts)` and `natural_offers(kind)` are in `src/content/skills.py`. The five places do not call it directly: each sets a rule on the builder (`V2EntityBuilder.begins_with_skills`, as with the graze rule), asked at `build()`, so traits and attributes set after `species_builder` are seen. The campaign survivor rebuild sets the rule to none and keeps exactly its saved skills.
- A level-up asks the level's offers and the kind's own; a skill learned then names the source `natural`.
- Left for later runs: the long fight scenes (fewer blows), the spirit in a scene, the unit row on the strike's damage, the docs chapters 01 and 02.

## Test Summary

## Files Changed

## Completion Summary
