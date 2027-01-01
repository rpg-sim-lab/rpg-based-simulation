---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC

## Title
Mages cast, guards slash: the first special attacks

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
files 11; src 50-120; layers 3

## Request Summary
Owner decisions #1093 8190171697 (magic users have a magic normal attack, not one shared by all), 8190196270 (other classes too) and 8190377175 (the equipped weapon type decides: a basic physical attack for everybody, and a special one from the class, "a bit stronger or different"; a warrior uses a staff as a bat; with a sword he "get slash or something"), 8190560943 and 8190733119 (one special attack per body; a warrior who has learned magic keeps his slash and casts spells as extra skills). Today no mage, shaman, druid or spirit casts: every ordinary blow is physical. TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK builds the rule; this ticket fills it for the magic users and the slash of guard and hero; the others follow in TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK.

## Scope
1. Eight special attacks: spark (apprentice), arcane bolt (mage), moon ray (moon cult sorcerer), thorn shot (druid), water jet (lizardfolk shaman), all with a staff; cold touch (spirit) and dragon fire (dragonkin) with the own body; slash (guard and hero) with a sword or an axe.
2. A staff in the hand of somebody whose special attack is not for the staff is a club: reach 1.
3. Fireball reaches 4 tiles, and arcane mage, sorcerer, shaman and druid know it from the start. The apprentice does not.
4. The estimate of strength in a fight counts the normal attack a body really has.
5. A body's own magic (what its magic attack starts from) becomes a value of its stat profile; the row's strength holds only the character of the attack.

## Out of Scope
Special attacks of the other kinds and classes (next ticket). Learning one from a teacher. The gear part's values per weapon type (G2). Burning, slowing, poison. Bows for goblin archers (M5). A staff that strengthens magic (9b). Magic users keeping their distance (M5).

## Acceptance Criteria
- Real kernel, default flags: an apprentice, a druid and a spirit, made by the production paths, each fight an approaching wolf. The first two land magical blows before it reaches them, the spirit only beside it; the attack row names a different attack for each. Control: the same three without their special attack strike physically and at reach 1.
- Two casters with the same body and different rows differ in reach and in the ticks between blows as their rows say.
- Every archetype without a special attack has the same reach, damage and time between blows as before, held by one table test; the only listed difference is a staff used as a club (reach 1).
- A mage casts with a staff, strikes physically with a sword or empty hands, and does not swap his staff for a sword. A guard clubs with a staff and slashes with a sword.
- A guard who has learned Fireball casts it when it is ready and slashes in between; with a staff in the hand he clubs.
- A starting skill whose requirement the archetype does not meet stops the load and names the row.
- A checkpoint written before the change loads; its mage casts.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK (must be merged first)
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK (after)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
- TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY (goes first: skills from the start, in every place a body is made)
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (its step 0 goes first: founders get the traits of their archetype)
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (a caster stands for half of its time between blows)
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE (comes after this one)
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS and the common action record: until eating and work are off the readiness bar every pace is 1.0

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md; docs/core/attributes_and_classes.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
data/content/entities/ (combat, stat and skill profiles, archetypes); data/content/progression/skills.yaml; src/content/schema.py; src/engine/blow_numbers.py; src/engine/blow_choice.py; src/engine/combat.py; src/progression/leveling.py; src/domains/combat_engagement/power.py

## Assumptions / Open Questions
- None open. The owner answered the weapon question on 2026-12-29 (#1093 8190377175).

## Durable state, lifecycle and clocks
Nothing new is stored. A restored body gets its reach from the row, as in the ticket before.

## Problem
Magic users exist in name only. Their attack is named in data ("arcane bolt", "dragon fire") and no fight reads it, so a mage pokes with a staff and a shaman hits like a farmer.

## Approach
Rows for the rule that is there, a magic value per stat profile, and a list of skills an archetype starts with.

## Revert Path
Revert the pull request. Nothing stored changes; mages go back to the staff.

## Implementation Notes
Run 1 (plan steps 2 to 4): `own_magic` was already a stat profile field, so only values moved (new `full_mage_base`, spirit 12, dragon 22). Eight special rows at pace 1.0, staff blow reach 1, Fireball reach 4, new archetype field `starting_skills` with its load check (trait and wits).
Open, for rpg-planner: (1) apprentice and shaman do not put on their staff by choice, since fists (attack 14) score higher than spark or water jet; (2) the apprentice's spark starts out of reach of the wolf but lands when it is beside him (a swing takes time); (3) the strong hero in the Fireball scene now slashes (16) and never casts (15); (4) dragon fire at pace 1.0 is stronger per time than the table's 26.
Left: `skill_profile` family removal; `normal_attack_table.txt`; the scenes still red; step 5; docs; `special_attack_id` in the checked-in resolved compile contexts.

## Test Summary
q1553 (unit domains and architecture, commit e091dea514): mypy clean; 8 failed, 8129 passed, 3 skipped. q1554 (all mechanic scenarios and integration content): 8 failed, 1369 passed. Fixes made after those runs are not run.

## Files Changed
data/content (archetypes, normal attacks, stat profiles, skills); src/content (schema, skills, skill_checks); the three places that make a body from an archetype; the tests beside them.

## Completion Summary
