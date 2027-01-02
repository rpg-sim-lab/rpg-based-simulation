---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK

## Title
Wolves, trolls, bandits, hunters: every kind and class has its own normal attack

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 9; src 0-30; layers 1

## Request Summary
Owner decisions #1093 8190196270 ("these should apply to other classes too") and 8190377175 (weapon type decides; a basic attack for everybody, a special one from the class, "a bit stronger or different"), 8190560943 and 8190733119 (one per body, for a small family of weapons). TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK builds the rule, TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC fills it for the magic users, guards and heroes. This ticket fills it for the others. It is data: rows, and who has which.

## Scope
1. Ten special attacks: five by weapon, for raiders, orcs, rogues and the two hunters; five with the own body, for wolf, spider, lizardfolk, troll and undead (table in the plan).
2. A plain dagger (`rusted_dagger`), so that the quick stab exists in the world; bandit scout, bandit cutpurse and goblin scout start with one.
3. Workers, merchants, smiths, healers and small plant eaters keep the basic attack, on purpose.

## Out of Scope
Any new rule or field: if a row needs one, it comes back to rpg-designer. Poison, bleeding, stun. A bow for the goblin archer (M5). The gear part's weapon values (G2). Teaching or learning a special attack.

## Acceptance Criteria
- Real kernel, default flags: a wolf, a troll and a bandit scout, made by the production paths, each fight the same guard. The attack rows name three different attacks; the troll's blows are the furthest apart and the hardest, the bandit's the closest together and lighter than his basic blow. Control: with only basic attacks, all three strike at the same intervals.
- The bandit scout has put his dagger on before his first blow; after it breaks he strikes with his fists at the basic pace.
- For each row, damage per unit of time against defence 0, 4 and 9 lies between 0.9 and 1.25 times the basic blow with the same weapon. This is a load-free table test over the shipped data, a guard against slips and not a balance goal.
- The bodies of scope 3 strike exactly as before.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK, TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC (must be merged first)
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS and the common action record (first: until eating and work are off the readiness bar, a slow blow would make a slow eater)
- TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY (extra blows with cost and rest; another thing)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
data/content/entities/ (normal attacks, archetypes, inventory profiles); data/content/world/items.yaml

## Assumptions / Open Questions
- The numbers are first values by common sense, not tuned.

## Durable state, lifecycle and clocks
Nothing new is stored. The three archetypes with a dagger start with one more item.

## Problem
A wolf, a troll and a bandit all strike in the same rhythm; only the size of the number differs.

## Approach
Rows for the rule that is there. Quick and light or slow and heavy, about equally strong over time, so a kind gets a character and not an advantage.

## Revert Path
Revert the pull request; the bodies go back to the basic attacks.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## A better staff strengthens magic (rpg-designer, 2027-01-02)
Found while gear changes were built: the staffs differ only in physical Attack, so a body whose blow with a staff is magical gains nothing from a better one and never puts it on.

- Builds on: the one attack question by sort and the one gear choice. Adds: magic attack gets what the held weapon gives, as physical attack has it. Its own: nothing.
- A staff's item row gets a magic attack value. It acts where the attack of a magical blow is worked out, so the magic normal attack and every magic skill gain from it. It replaces the factor 1.2 for staffs in the older design.
- The gear choice counts only the value the body's own blow with that weapon uses: magic attack when that blow is magical, physical Attack when it is not. The sort of the blow decides, never the class, and the two are never added.
- Reach does not come from the staff; it stays in the attack's own row.
- First values: wooden staff 2, apprentice staff 5; physical Attack of both as today. If 5 is a larger share than a comparable sword gives a swordsman, take the sword's share and tell rpg-designer.
- Scene: a mage with a wooden staff that gets an apprentice staff puts it on and hits harder with its normal attack and with one spell; a warrior with an iron sword keeps the sword.
