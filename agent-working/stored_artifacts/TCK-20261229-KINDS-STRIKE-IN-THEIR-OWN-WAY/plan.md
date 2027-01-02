---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

Every kind can have a blow of its own. Fourth and last of the skill changes, after `TCK-20261227-SKILLS-BY-NATURE-AND-NEED` and a daily run.

## Shape

- **The kind's own row offers it:** a new species field `natural_skills`, a list of skill ids. `natural_offers(kind)` in `src/content/skills.py` turns it into offers with the source `natural`; `learnable` stays as it is.
- **Asked twice.** When a body is made: `starting_skills(kind)`, the natural offers with the attributes at their start, in the five places of the investigation. And at each level-up, together with the level's offers: so a wolf from an old save learns Bite at its next level.
- A skill a body is born with is no event: it was not learned, and the kind's row tells it. One learned later names the source `natural`.
- A strike is its skill row and nothing more: a physical or magical blow with a factor on Attack. It brings no number of its own, so nothing is counted twice (owner, #1093 8142743587).

## The data

| Skill | effect | power | cost | rest | reach | requires |
|---|---|---|---|---|---|---|
| Bite (new) | physical blow | 1.5 | 10 | 60 | 1 | strong jaws |
| Heavy Strike | physical blow | 2.0 | 15 | 60 | 1 | heavy arms |
| Arcane Burst (new) | magical blow | 2.0 | 10 | 60 | 2 | spiritual |

Wolf, spider, lizardfolk get the trait `strong_jaws` and Bite; orc and undead `heavy_arms` and Heavy Strike; spirit gets Arcane Burst. The other kinds have none, one comment line in the species file says so: people and goblins learn, trolls are already the strongest by body, slimes and plant eaters do not hunt. First values by common sense.

**Refused at load:** a kind that offers an unknown skill, or one that requires a trait or wits the kind does not have.

## Steps

1. The fight scenes, red.
2. The two traits, the two new skills, `natural_skills` with its refusal, the six kinds.
3. `natural_offers`, `starting_skills` in the five places, the level-up asks both offers.
4. Docs: chapter 01 "Level Up Rewards", one line in chapter 02 on natural strikes and Attack, the limit about worn weapons.

## Not in this change

Skills from an age (with the weak young), natural weapons as rows with their own property (gear part), what an observer thinks of a skilled enemy.

## Why nobody watching sees the strike yet

A strike belongs to the kind, and what a body believes of a kind already comes from the common word about it and from its own fights, which carry the strike's damage. So the error is largest for a newcomer and shrinks with experience: that is wanted. It is up to a third for an orc with both strikes. If the daily run shows people attacking orcs clearly more often than before, or losing fights they took for easy, the next step is one word more in the common knowledge of the kind (data), not code.

## Hazards

- `species_builder` runs before a survivor's saved skills replace the set. Leave it: a saved body keeps exactly what it had.
- A test body made straight with `V2EntityBuilder` has no natural skill. Scenes make bodies through the production paths.
- A sixth place that makes bodies would be missed silently: extend the test that already guards the start of a life (`test_every_created_body_has_a_start_of_life.py`).
- `natural_traits` is read only in the content layer (`test_kind_properties.py`).

## What moves

Every state hash with a wolf, spider, lizardfolk, orc, undead or spirit in it. Their long fights get harder by about a sixth to a fifth, an orc's with both strikes by about a third (lizardfolk and spirits reach two strikes as well). Disclosed limit: with a weapon in hand the natural strike uses the weapon's attack too, and wears it, until natural weapons are rows. Survival shifts are listed, not tuned.

## Shared mechanism

None new: the second user of `learnable`.

## Revert

Revert the pull request. Bodies made in between keep skill ids no row names; readers skip an unknown id.
