---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-SKILLS-BY-NATURE-AND-NEED
phase: done
date: 2026-12-27
tags: []
---

# TCK-20261227-SKILLS-BY-NATURE-AND-NEED

## Title
A skill says what it requires, and any body that meets it learns it

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 11; src 100-200; layers 3

## Request Summary
Part 1b of the character building design (rpg-designer), approved by the owner on 2026-12-27 (#1093 8122652005; skills from many sources with requirements: 8120809778). What a player sees: any clever body can learn Power Strike, not only heroes. The natural strikes are the second half, TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY.

## Scope
Third of four changes: a skill blow counts like a plain one, a body picks its best blow each time, this one, then the natural strikes.

1. A source is a data row that offers a skill. One now: the level list that exists, read as "from this level on". The skill's row does not repeat who offers it.
2. The skill's row says what it requires: a natural trait or body part, a least attribute, an earlier skill, wits. Never a kind, role or class name. The form of a requirement and its one check know nothing of skills, because gear will use the same row later (design v6, gear part, #1093 8139326136; it adds free hands). Build nothing for gear here. The hero-role test in the level-up grant goes, with its name_switch_allowlist entry.
3. A body is asked at each level-up. What it missed once it can learn later.
4. `verify_skill_legality` is deleted (no caller, misreads the ready tick); PROG-077 and PROG-084 then cite code that runs.
5. A learned skill's event names the source.
6. Fireball requires wits only for now; the feeling for magic joins it in TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR.

## Out of Scope
The natural strikes (next ticket); choosing by cost, by finishing blow or in combinations (part 2b); new effects; practice and how well a skill is known (part 2); what a skill costs in stamina (part 4).

## Acceptance Criteria
- Real kernel, default flags, two kinds: a clever body that is no hero learns Power Strike at its level and does more damage with it; a dull one does not learn it.
- A skill gets another requirement, and a level offers another skill, by editing data only.
- Every least-attribute value is reachable: only strength, vitality and endurance rise with a level today, so the plan lists, per skill, the value beside what an ordinary body of the kinds it is meant for has at birth and at the level it learns the skill; a unit row holds it for every skill row.
- No skill gain reads a role, class or kind name.
- A checkpoint written before the change loads, and its bodies keep what they learned.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (part 2c)
- TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA (goes first)
- TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL (replaced by this ticket)
- TCK-20261201-THE-SKILL-LEGALITY-CHECK-HAS-NO-CALLER-AND-READS-A-COOLDOWN-WRONG (scope 4 does it)
- TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT (first of the four)
- TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST (second of the four)
- TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY (fourth)
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (gives Fireball its second requirement)

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/core/attributes_and_classes.md; docs/mechanics/02_combat_laws.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261227-SKILLS-BY-NATURE-AND-NEED/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
src/engine/evolution.py; src/content/skills.py; src/content/requirements.py (new); src/engine/legality.py; data/content/progression/skills.yaml

## Assumptions / Open Questions
- Needs a design-fit review on its plan: a shared mechanism with later users (classes, teachers, scrolls, inheritance).
- Humans, goblins, orcs, elves, dwarves, lizardfolk, spirits and dragonkin all gain skills. Shifts in survival are disclosed, not tuned.

## Durable state, lifecycle and clocks
`learned_skills` exists and is kept for life. Nothing new is stored: offers and requirements are data.

## Problem
Only heroes learn skills, by level alone.

## Approach
Rows that offer a skill, a skill's row that says what it requires, and one question asked at each level-up.

## Revert Path
Revert the pull request.

## Implementation Notes
- Tests that stated the old rule, changed openly: `test_entity_role_level_up_branch_value_differential.py` (both roles now learn the same), `test_level_up_growth.py` (role changes neither skills nor points), `test_level_up_and_stat_scaling.py` and `quest/test_progression_lifecycle.py` (the body now has a species, `human`, or it meets no wits requirement), `test_progression_settings_in_data.py` (`get_unlocked_skills` is gone; `level_offers` offers from a level on; the changed catalog offers a real skill).
- `LevelingService.get_unlocked_skills` is removed (no caller left); the `skill_unlocks` mechanism row is rebound to `level_offers`, `learnable`, `skill_row`, `meets`, `body_facts`.
- `skill_sources` is merged with `learned_skills`; the rollback extractor's `skill_unlocked` has no source (it diffs states).
- Nothing new is stored, so a saved body needs no rule; a unit row holds that held skills are kept through a level-up. No checkpoint file from before the change was loaded.
- Fresh review (no code must-fix) taken in: the chapter's second unlock list no longer says hero only; load also refuses skills that require each other in a ring; the sources of one tick's update are added up, not overwritten; tests for the ring, for a class with an undeclared skill and for the order of offers; stale sentences in six documents and PROG-087's citation.
- First full check (host job q1076): 11378 passed, 5 failed. One is main's known birth test. One: the new class `BodyFacts` had the name of the food taboos' class, so it is now `LearnerFacts`. Three learning tests used a helper body whose bravery is 0, the most careful there is: it puts eight of ten points into vitality and reaches strength 7, not 8, at level 2. The tests now use a body of middling bravery, which is what they say (an ordinary body); the requirement stays, and a very careful body learns Power Strike a level or two later, as the plan states. Two type errors of the new code are fixed.
- Limits: a requirement nobody offers is not refused at load; the event reaches the record only as the shaper builds it in the scene; a body at the level cap learns nothing it missed.

- Joined with the birth talent and brought onto main (2027-01-01): Power Strike's least strength is 7, was 8. The 8 stood for "an ordinary body has it at the level of the offer", set when a level's points went into two attributes; they now go into six (rpg-designer's ruling). It is the only skill that asks for a least attribute. The check that each kind can reach the number is unchanged. Two learning tests read the number from the row, one of them starts from strength 3 instead of 0, and the full-bag level-up test gives its hero strength 7. The load checks of the skills moved to `src/content/skill_checks.py`, unchanged.
- The arena of the power score fights without skills by its own stated limit. Its grown bodies now learn some, so the arena takes them away again after the level-ups; its test checks that as before.

## Test Summary
New: `tests/mechanic_scenarios/test_any_body_that_meets_a_skill_learns_it.py` (real kernel, default flags: goblin and troll, the empty-level-list control, damage in as many blows), `tests/unit/progression/test_learning_offered_skills.py`, `tests/unit/content/test_skill_requirements.py`. The scene is red on the code before the change (host job q1057: 2 failed, 1 passed; the passing one is the control).
Checks on the host queue: q1076, the full check, 11378 passed, 5 failed (one is main's known birth test, four repaired, see the notes); q1084 on 31beead4c7, the content, progression, core and engine unit tests, the architecture tests and the scene: 5439 passed, no new type error. Code health and import contracts pass.

## Files Changed
`src/content/requirements.py` (new), `src/content/skills.py`, `src/content/settings_schema.py`, `src/content/repository.py`, `src/content/matrix_settings.py`, `src/engine/evolution.py`, `src/engine/legality.py`, `src/progression/leveling.py`, `src/core/updates.py`, `src/observability/shapers/progression.py`, `data/content/progression/{skills,progression_settings}.yaml`, `registries/mechanisms.yaml`, `docs/{mechanics/01_entity_anatomy,mechanics/attribute_progression_contract,mechanics/content_usage_matrix,core/attributes_and_classes,guidelines/intentional_divergences,parity_ledger/progression,plans/systemic_world/character_building_design}`, the skills-in-data plan, and the tests named above plus those that stated the old rule.

## Completion Summary
A body of any kind learns a skill that its level offers once it meets the skill's requirements; the hero role gives nothing any more. What a skill requires and who offers it are separate data. Disclosed: ordinary human heroes and goblins change by design; Fireball requires medium wits only, until the founders' traits give it a second requirement; every body of medium wits learns Power Strike and Swift Reflexes at their levels. It goes into one pull request with TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND (rpg-private#2 8273701931).
