---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

The four skills become rows of a data file. Nothing in the game changes: equal state hashes. Starts when the level-up points are on main (it edits the same content files).

## Shape

- **Data:** `data/content/progression/skills.yaml`, one row per skill, a catalog family `skills`. Fields: `id`, `display_name`, `description`, `effect`, `category`, `power`, `cost`, `cooldown`, `range`. All written out, no hidden default; one comment block says what each means, and that `power` is a factor of the attack for a physical blow, of the wits part for a magical one and the evasion added for an evasion skill; that the other numbers mean nothing on an evasion row; and that `range` can only shorten today, because a skill is weighed only when a plain blow is legal. The texts carry no numbers, or they would be a second home for them. Values as today, `HEAVY_STRIKE` keeps its id.
- **Words the code knows:** `src/core/skills.py` keeps only two enums: `SkillEffect` (`blow`, `evasion`) and `SkillCategory`. `effect` replaces `SkillKind`: an active skill is one whose effect is a blow. Level-up math then asks for the effect `evasion`, not for the id `swift_reflexes`. The row type, `SKILL_REGISTRY` and `SkillKind` leave core.
- **Schema:** `SkillDefinition(CatalogBaseDefinition)` in `settings_schema.py`: enums for the two words, `power` above 0, `cost` and `cooldown` 0 or more, `range` 1 or more, extra fields refused.
- **Accessor:** new `src/content/skills.py`, on the pattern of `src/content/body_states.py`: frozen rows bound once per catalog object, read by id from a dict, a typed error naming the file when the family is empty. Two functions: `skill_row(id)` (None for an unknown id) and `active_skill(id)` (the row when its effect is a blow, else None). Never read at import time. It imports only the catalog seed and the two enums.
- **Refusals:** an unknown effect fails the schema; a doubled id is refused by the strict load, as for every family; a level unlock naming no skill is refused inside `check_species_declarations`, after the strict schema errors so that a bad file is still named first. Its message names the skill, the level and `progression/skills.yaml`, because a missing file shows up only here.

## Steps

1. Enums, schema, data file, family, accessor, matrix entry, content usage matrix. Tests of the loader.
2. The readers: `src/engine/tactical.py`, `src/engine/tactical_hold.py`, `src/engine/domain/skill_actions.py`, `src/engine/legality.py`, `src/progression/leveling.py`. Same sums, same tie-break. `skill_actions` and `tactical_hold` do not test for a passive today, so they use `skill_row` and not `active_skill`. The level-up math walks the learned skills in sorted order: with an effect instead of one id, several rows could add, and a set's order must not decide a sum. `legality.verify_skill_legality` has no caller; it is only moved over, the next ticket deletes it.
3. The registry, its row type and `SkillKind` go. Tests that named them read the accessor; an identity check becomes the same check on the bound row. The reason text in the same-name class guard is brought up to date.
4. Skill profiles: nothing reads the `skills` list of a profile, and 16 of its 17 names do not exist. The field goes from the model and from the 11 rows. Profile ids, names and the archetypes' references stay: they stand in the body's saved properties, so they are part of the state hash. Which kind has which skill comes back with the next ticket, on the kind's own row. Two texts that say otherwise are corrected: the matrix entry (the compile context carries only the profile's id) and the profile model's docstring.
5. Docs, once each: chapter 02 "Skill Blows" and chapter 01 "Level Up Rewards" name the data file as the source; the attribute contract's passive value (0.02 there, 0.1 in the game) and its two mentions of the old passive kind are corrected; the old skill table in the core attributes doc, which matches nothing, is replaced by one sentence.

## Not in this change

New skills, sources, requirements, who learns what, the choice between skills, the unrelated class of the same name in the genetics module, class `starting_skills` (ids only, shown by the API), the training action that writes into the recipe list (reported, own ticket).

## What moves

The catalog fingerprint, and with it the run manifest and a world's provenance id, as with every content change. No state hash and no checkpoint: a body stores skill ids only.

## Hazards

- Core may not import content. If a reader of `leveling` is imported by core, follow the import rules' message; do not add an exception: stop with `question`.
- A test catalog without the family now raises where the constant always worked: give the fixture the rows, never the code a default.
- The tactical choice is a hot path: one dict read per learned skill, no copy, no rebuild.
- The count of files without a mechanism entry may move by the new module: bind it under the mechanism that covers the skill unlocks instead of raising the number.

## Shared mechanism

One home for what a skill is. A source is a row that offers the skill; the skill row holds what it requires (added by TCK-20261227-SKILLS-BY-NATURE-AND-NEED), later ones add effects as words of the enum. Gear and natural strikes read the same accessor.

## Revert

Revert the PR. Skill ids in saved bodies do not change.
