---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA
phase: done
date: 2026-12-27
tags: []
---

# TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA

## Title
The four skills move from code to data

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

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
- [x] One world with default flags, two seeds: equal state hashes before and after.
- [x] A test shows that the loader refuses each of the three faults.
- [x] A name search finds no skill number left in src.

## Related Tickets
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (next part)
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (was to go first; the owner holds it, #1093 8170315719, and this change needs nothing of it)

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/core/attributes_and_classes.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA/ (investigation, plan, test plan and the design check; written before the work)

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
- Rows: `data/content/progression/skills.yaml` (family `skills`), read by `src/content/skills.py`. `src/core/skills.py` keeps the words `SkillEffect` and `SkillCategory` only.
- A level unlock naming no row raises `SkillUnlockError` in `check_species_declarations`; this also covers a missing skills file.
- The level-up math adds every learned `evasion` row, in sorted id order.
- Skill profiles lost their `skills` list (nothing read it); profile ids are unchanged.
- `leveling` imports the accessor at module top, not inside the method (code health ceiling on local imports).
- In `docs/core/attributes_and_classes.md` section 6 the definitions, prerequisites, class and species skill tables became one paragraph; the instance, mastery and modifier parts were not checked and stay.
- `legality.verify_skill_legality` has no caller; moved over only.
- After the fresh review: the unlock error says there is no valid row (a row can be present and refused), the armour test walks every row of the catalog, two lost spaces are back.
- The committed provenance files of the lab worlds already named an older content fingerprint than main before this ticket; they are not touched here.

## Test Summary
- 2026-12-29: built on the level-up change's branch, then lifted onto main without it (the level-up change is on hold). Two text conflicts, no line of logic changed; checked again on the host, result in the pull request.
- Equal state hashes before (a881b0a927, main plus the level-up points) and after (05910fd462; the later commits of this branch change only comments, spaces, one error text, and an empty default for a skill order without an id): `frontier_living_world`, seeds 42 and 43, one day, a hash every 200 ticks. The 24 hashes with default flags are the same.
- A default day shows no skill blow, so a second pair of runs taught every body all four skills from the start: 24 more equal hashes, with 66 skill blows (62 Heavy Strike, 4 Power Strike) and the extra evasion of Swift Reflexes. Fireball was never chosen in either run; its row is covered by the unit tests only.
- Tests and mypy: one joint check on f4f5b2dbbf, the top of the three stacked skill branches: 10,341 passed, 2 failed, 4 skipped, and 976 world scenes passed (5 expected failures). The two failures belong to the changes stacked above this one: a wrong row in a test of the second and two numbers without a ruling in the third; both are repaired there.
- mypy: one new error against the accepted list, in `skill_actions.py`; fixed (000e73b8a1). The recheck on 21d96e391a (`tests/unit/actions`, `tests/unit/combat`, `tests/architecture`): 717 passed, no new mypy error.
- 2026-12-29: Joint host check on 57d902e695, the top of the three stacked skill changes after the lift onto main: 10,292 passed in units and integration, mypy 0 new errors; 1,628 passed in the world scenes, progression and simulation quality, 1 failed (the birth test that hangs on chance, already listed as known on main). Main 765faba3fc was merged in after it; import contracts and code health hold.

## Files Changed
`data/content/progression/skills.yaml`, `data/content/entities/skill_profiles.yaml`; `src/content/{skills,settings_schema,schema,repository,matrix,matrix_settings}.py`; `src/core/skills.py`; `src/engine/{tactical,tactical_hold,legality}.py`; `src/engine/domain/skill_actions.py`; `src/progression/leveling.py`; `registries/mechanisms.yaml`; `docs/mechanics/{01_entity_anatomy,02_combat_laws,attribute_progression_contract,content_usage_matrix}.md`; `docs/core/attributes_and_classes.md`; tests under `tests/unit/{content,core,combat,engine}` and `tests/mechanic_scenarios`.

## Completion Summary
The four skills are rows of one data file with a typed model; the code keeps only what an effect means. The loader refuses an unknown effect, a doubled id and a level unlock without a row. Nothing changes in play: 48 state hashes are equal before and after. No skill can be offered by a profile any more that does not exist.
