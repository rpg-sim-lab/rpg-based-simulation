---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-SKILLS-BY-NATURE-AND-NEED
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

Any body that meets what a skill requires learns it. Third of four changes: after `TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT` and `TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST`, before `TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY`, with a daily run between this one and the next.

## Shape

**A source is a data row that offers a skill; the skill's row says what it requires.** One offer exists: the level list `skill_unlocks`, now read as "from this level on". The skill row does not repeat who offers it: one fact, one home. A kind's own row is the next offer; a teacher, a scroll or a gift later is again a row that names a skill.

**What a skill requires.** New field `requires` on the skill row, a list in which every entry must hold:

```yaml
requires:
  - {trait: "strong_jaws"}
  - {attribute: "strength", at_least: 7}
  - {skill: "power_strike"}
  - {wits: "medium"}
```

- `BodyRequirement` in `settings_schema.py`: exactly one of the four words; `at_least` only with an attribute. `wits` means this band or a higher one.
- New `src/content/requirements.py`: `BodyFacts` (traits, attributes, skills, wits) and `meets(requires, facts)`. It does not know what is asked for: gear and work use it later. No word for a kind, role or class exists, so none can be written. ("Need" stays the word for hunger and sleep.)
- `traits` of a body are its kind's natural traits, its body model's and its own.

**One question.** In `src/content/skills.py`:

- `Offer` (skill id, source word). `level_offers(level)` supplies the offers of the level list. Each later source adds one such small function.
- `learnable(offers, facts)`: the offered skills the body lacks and whose requirements hold, sorted by skill id. It knows no source, level or kind, so a scroll or a parent can ask it as it is.
- `{skill: X}` is asked of the skills held **before** this level-up, in one pass: a chain takes two level-ups, never an order.

It is asked at each level-up, with the attributes **after** the level's points. A body that lacked something learns the skill at a later level. So does a body from an old save, or a boss that started high.

**The event.** `IdentityUpdate` gets `skill_sources` (skill, source), for this tick only, beside `learned_skills`; `skill_unlocked` gets `source`. The scorer row stays.

## The data

| Skill | requires |
|---|---|
| Power Strike | wits medium, strength 7 (8 until level-up points went into six attributes; rpg-designer, 2027-01-01) |
| Swift Reflexes | wits medium |
| Fireball | wits medium |
| Heavy Strike | nothing yet: nobody offers it until the next ticket |

Fireball: the feeling for magic becomes its second line in `TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR`, which first gives founders their traits. Before that a mage of a compiled world could never learn it.

**What data alone can now do:** another level, another requirement, another kind of learner. New code only for a new sort of offer or a new sort of requirement.

**Refused at load,** beside the unlock check: a requirement naming an unknown trait, attribute or skill; a skill that requires itself.

## Steps

1. The learning scenes, red.
2. `BodyRequirement`, `requirements.py`, the field with the values above, the refusals.
3. `Offer`, `level_offers`, `learnable`; `evolution.py` asks them; the hero test and its allowlist row go; `skill_sources` and the event.
4. `verify_skill_legality` goes. PROG-077 and PROG-084 cite `SkillActions.execute_skill` and the scene that lands a skill; the header of `legality.py` drops both ids.
5. Docs: chapter 01 "Level Up Rewards", the progression contract (rule 6 and "To add a new skill unlock"), the core attributes doc. The design (part "Skills") and one sentence of the plan of the skills-in-data ticket say that sources stand on the skill row: correct both to "a source is a row that offers the skill; the skill row holds what it requires".

## Not in this change

Natural strikes and the skills a body is born with (next ticket), skills from an age, practice, teachers, scrolls, inheritance, requirements on gear.

## Hazards

- `evolution.py`, `settings_schema.py`, `repository.py` and the progression settings were edited by the level-up change; build on it.
- `test_kind_properties.py` watches words, not meanings: read `natural_traits` only in the content layer.
- Tests that pin "heroes only" are changed to the new rule, not deleted: `test_entity_role_level_up_branch_value_differential.py`, `test_level_up_and_stat_scaling.py`, `test_progression_settings_in_data.py`.
- New modules and fields move counted lists: the files without a mechanism, the catalog fingerprint, the content usage texts.

## What moves

Every body with medium or large wits, not only heroes: humans, goblins, orcs, elves, dwarves, lizardfolk, spirits and dragonkin learn Power Strike at about level 2, dodge better from level 5 and learn Fireball at 10. Their long fights are won a little faster: Power Strike on one blow in six is about a tenth more damage. Wolves, spiders, trolls, undead, slimes and small plant eaters fall back against them until the next ticket. Survival shifts are listed, not tuned.

A skill once learned is kept: a body that learned Fireball on its wits keeps it when the birth traits ticket adds a feeling for magic to what Fireball requires.

## Shared mechanism

Two: what a thing requires of a body (users to come: gear, ways of fighting, work) and the learning of an offered skill (kinds, teachers, scrolls, inheritance).

## Revert

Revert the pull request. Skills learned in between stay known and go on working: their rows exist.
