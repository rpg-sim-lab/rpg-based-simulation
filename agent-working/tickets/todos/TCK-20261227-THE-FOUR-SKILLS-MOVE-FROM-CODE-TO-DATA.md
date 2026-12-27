---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA

## Title
The four skills move from code to data

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 8; src 100-200; layers 2

## Request Summary
Part 1a of the character building design (rpg-designer), approved by the owner on 2026-12-27 (#1093 8122652005). Nothing changes in play.

## Scope
1. The rows of `SKILL_REGISTRY` (power_strike, HEAVY_STRIKE, fireball, swift_reflexes) become rows of a data file with a typed model, loaded like the other content. One row per skill: effect, cost, range, rest time, name, text.
2. Every reader takes the skill from the loaded content. No second table stays in the code.
3. The loader refuses an unknown effect, a doubled id, and a level unlock that names no skill.
4. The skill rows of the skill profiles (data, read by the world assembly) name about twenty skills that do not exist. The plan says who reads them today and either removes them or marks them as text only; no unknown skill may reach a body.

## Out of Scope
New skills; sources and requirements (part 1b); ids stay as they are, HEAVY_STRIKE included, because they are stored in checkpoints.

## Acceptance Criteria
- One world with default flags, two seeds: equal state hashes before and after.
- A test shows that the loader refuses each of the three faults.
- A name search finds no skill number left in src.

## Related Tickets
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (next part)
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (goes first)

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/core/attributes_and_classes.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/core/skills.py; src/engine/tactical.py; src/engine/tactical_hold.py; src/engine/domain/skill_actions.py; src/engine/legality.py; src/progression/leveling.py; src/content/; data/content/progression/

## Assumptions / Open Questions
- Starts after the fight and collapse work and after the level-up points. Calm pace (#1093 8118871088).
- src/core may not import the content layer: the plan names where the loaded rows live.

## Durable state, lifecycle and clocks
None new.

## Problem
The numbers of the skills are constants in code, so a new skill needs a code change.

## Approach
Same rows, same numbers, typed model, one loader. State hashes prove that nothing moved.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
