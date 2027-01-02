---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

The rule itself (rows, weapon types, who has which, the worth of a weapon) is in `agent-working/stored_artifacts/TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK/plan.md`; this change only fills it.

## The data (first values, by common sense)

On an ordinary body at intelligence 5 against magic defence 3.5. A guard's sword blow for comparison: 6 to 7.

| special attack | whose | body's own magic | reach | strength | pace | damage | per ordinary blow time |
|---|---|---|---|---|---|---|---|
| spark | apprentice, staff | 8 | 2 | 1.2 | 1.0 | 7 | 7 (today 8 with the staff) |
| arcane bolt | arcane mage, staff | 11 | 4 | 1.1 | 1.0 | 9 | 9 |
| moon ray | moon cult sorcerer, staff | 11 | 5 | 1.4 | 1.5 | 13 | 8.7 |
| thorn shot | forest druid, staff | 8 | 3 | 1.15 | 0.75 | 7 | 9.3 |
| water jet | lizardfolk shaman, staff | 11 | 3 | 1.0 | 1.0 | 8 | 8 |
| cold touch | spirit, own body | 12 | 1 | 1.25 | 1.0 | 12 | 12 (today 12) |
| dragon fire | dragonkin, own body | 22 | 2 | 1.65 | 1.25 | 33 | 26 (today 28) |

The body's own magic is what its magic attack starts from (`first_magic_attack`, now a field of the stat profile, default the 8 of today; half the intelligence comes on top as before). The strength then holds only the character of the attack, about 1 to 2. So Fireball (2.0) stays above every normal attack: 20 for a mage, 42 for the dragon; the spirit's Arcane Burst does 22 against 12. Arcane mage, sorcerer and shaman get a stat profile of their own; today they share the apprentice's.

**Pace waits for the bar.** `readiness_speed` also pays for eating and harvesting until the walking clock and the common action record have taken them off the bar. If this change comes first, every pace is 1.0, moon ray has strength 1.15 (damage 10) and thorn shot 1.3 (damage 8); the change that takes the last of them off the bar puts in the values above.

*Built (run 1):* every pace is 1.0 (moon ray 1.15, thorn shot 1.3); the paces of the table go in when eating has left the bar. *Built (run 2):* the mage stat profiles' physical attack is 8, not 14, so every magic user puts its staff on by the unchanged gear rule. Dragon fire's strength is 1.35 at pace 1.0 (about 26 against magic defence 3.5). When the paces go in, the values that change are moon ray (strength 1.4, pace 1.5), thorn shot (1.15, 0.75) and dragon fire (1.65, 1.25). The unread `skill_profile` family stays; its removal is filed by itself.

**One physical special, to show the rule is not about magic:** slash, for the frontier guard and the two heroes, with a sword or an axe: strength 1.15, everything else as the basic sword blow (attack 22 on defence 4: 15 becomes 18). All other classes get theirs in the next ticket.

**The staff as a club:** the basic staff row goes from reach 3 to 1. It touches whoever holds a staff without a special attack for it (the town healer). The rows with reach 3 for the bare hands of the four mages go; without a staff they use their fists.

Fireball: range 4. A new archetype field `starting_skills` replaces the bare `skill_profile` (both unread fields go with its family): `[fireball]` for arcane mage, moon cult sorcerer, lizardfolk shaman and forest druid. It is one more source beside the kind and the level list, asked by `starting_skills` of the ticket before, with the same requirement check. The shaman and the druid must meet Fireball's requirement (wits and the feeling for magic) or the load stops.

## Steps

1. The scenes, red.
2. `first_magic_attack` moves into the stat profiles; the new profile for full magic users.
3. The eight special rows, who has which, the staff as a club.
4. Fireball's range and `starting_skills`.
5. The estimate of strength reads the normal attack (sort, strength, pace), for oneself and for the other: what somebody strikes with is seen. Nothing more here: which skill to use against this enemy stays in TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE, which comes after this one.
6. Docs: chapter 02, one divergence row.

## To check while building

- A caster whose reach is 4 stops at 4 and casts; it does not walk up first. The stop distance reads the stored reach already; the scene shows it.
- A mage who loses or breaks his staff strikes with his fists, as the rule says, and wants a staff again before anything else for the hand.
- The starting staff is in the bag and is put on by the body's own choice; the scene must show that this happens before the first fight.

## Not in this change

See the ticket. Casters stay where they are when an enemy is beside them and go on casting, as archers do today; backing off comes with M5.

## What moves

State hashes of worlds with a magic user, a guard or a hero with a sword, or anybody holding a staff. In the daily worlds 8 bodies. Survival shifts are listed, not tuned.

## Shared mechanism

None new: the rule is TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK. Only Fireball at a distance and `starting_skills` are, and they use what is there.

## Revert

Revert the pull request; nothing stored changes.
