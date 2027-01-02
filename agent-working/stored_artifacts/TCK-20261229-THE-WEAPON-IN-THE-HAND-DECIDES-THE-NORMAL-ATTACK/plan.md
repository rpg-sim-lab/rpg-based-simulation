---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

## Shape

The weapon type in the hand decides the normal attack, in two layers (owner, #1093 8190377175, 8190560943, 8190733119): a **basic** one per weapon type, physical, for anybody; and one **special** attack per body, from its class or kind, for the weapon types that suit it.

- **One family of rows.** `combat_profiles` becomes `normal_attacks`: `id`, `display_name`, `weapon_types` (a basic row names one, a special row one or more), `special` (yes or no), `sort`, `range` (optional: else the weapon's), `strength`, `pace`, `damage_tags` (kept as a mark without effect). `accuracy`, `crit_chance` and `crit_multiplier` go: nobody reads them and the design has no critical hits.
- **Weapon types** are a short list in data: sword, dagger, axe, bow, staff, and `none` for the body itself. Every weapon item names its type; an item without one stops the load.
- **Exactly one basic row per type,** `none` included (fists, reach 1), checked at load. What the body of an archetype does differently is its special attack for type `none`, never a second basic one.
- **At most one special attack per body.** The archetype's row names it (`special_attack`, replaces `combat_profile`, may be empty). With part 9a the class's row names it, and then the class wins over the archetype: a body that changes class strikes in the new way, and in the old one again if it changes back. With part 10 the row of the next stage names an improved or changed one. So it is learned by itself, nothing is stored about it, and nothing piles up. A body strikes with the special attack of what it *is*; magic it has learned beside that comes as skills. Nobody asks for a class name in code.
- **One function,** `normal_attack_of(entity, weapon_type=None)`: the body's special attack if its row lists the weapon type in its hand, else the basic row of that type. With a weapon type given it answers for that type: gear choice asks so.
- **Damage:** attack of the row's sort x strength, against the defence of the same sort, by the shared formula. The weapon's Attack is in the physical attack as today, so a staff does not strengthen magic (9b adds that), and a magical blow does not wear it.
- **Reach:** the row's if it names one, else the weapon's. The basic staff blow has reach 3, as today, until the special attacks are in; then 1, used as a club. Skills keep their own reach.
- **Pace** is the row's now. With the gear part the weapon type's "blow every" stands in the basic row and replaces it; the two are never multiplied.
- **The worth of a weapon** in the gear choice: attack of the row's sort (with that weapon's own Attack, if physical) x strength / pace, compared with the same number for the empty hand, so a plain weapon is worth its Attack as today. Less the existing `wear_reach_loss` per tile that its reach is short of the longer reach of its special attack and its bare hands. Everything else in the gear score stays. So the reach rule stays and only what it measures against changes.
- **Bodies without an archetype** take reach 2 or 3 by their role today and would silently fall to 1: step 1 lists every place that makes such a body, and each names its special attack in its data. None is lost in silence.
- **Pace:** the body's speed is divided by it, in the function that works the speed out, so the hard law (readiness never below 0 or above 100) is not touched. It holds for the body's skills too: one rhythm per body. The engagement hold must reckon with the largest pace in the data. The swing follows by itself, being half of the time between blows.
- **Derived, but saved.** Reach, base reach and readiness speed are saved with a body and worked out again only when its stats change, and no place that makes bodies passes a speed. So both are worked out from the row when a body is made and when it is restored.
- **Normal attack and natural skill** are two things: the normal attack is always ready and free; a natural skill (KINDS-STRIKE) comes on top, with cost and rest.
- No branch on a kind, role or archetype name anywhere.

## The data

- One basic row per weapon type: physical, strength 1, pace 1, the weapon's reach. `none`: fists, reach 1.
- One special row for type `none`, with today's reach, for each archetype whose own body reaches further than 1 now: goblin archer, ranger, dwarven hunter, apprentice, arcane mage, sorcerer, shaman (3), spirit (2), dragonkin (3). Physical, strength 1, pace 1. The next ticket replaces the magical ones.
- Weapon types: rusted, iron and steel sword, hunter blade, silvered blade: sword; venom dagger: dagger; ember axe: axe; basic bow: bow; both staffs: staff.

**Nothing in the game changes with this ticket.** That is its test.

## Steps

1. A table, from the code as it is: for every archetype, with its own weapon and without, the reach, the damage on defence 4, the ticks between blows and the weapon it would choose from all of them. And every place that makes a body without an archetype, with the reach it gives.
2. The rows, the types on the items, the refusals at load.
3. `normal_attack_of`; reach and speed worked out from it when a body is made, when it is restored, and when its stats or weapon change; sort and strength in the ordinary blow. `attack_range` **stays** in the stat profiles (rpg-planner, run 4): it is the reach of a body that names no archetype and nothing else reads it; an archetype's reach comes from its row only. It leaves the profiles when the roles name an archetype, which is not this ticket.
4. The worth of a weapon. The table from step 1 is unchanged.
5. The attack's id in the attack row of the records.
6. Docs: chapter 02 (ordinary blow), chapter 01 (attack row).

## Shared mechanism

`normal_attack_of` is new and every kind will use it. Design-fit review by rpg-planner: FIT WITH NOTES, on 700659a663 and on 80198c4987 (the two layers); all notes are in. Next users: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC, TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK, G2 (its weapon values stand in the basic rows; the rows for `none` are the natural weapons), the ways of fighting (9a, 9b).

## Revert

Revert the pull request; nothing stored changes.
