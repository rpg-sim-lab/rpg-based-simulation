---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE
artifact_type: plan
date: 2026-12-29
tags: []
---

# Implementation Plan

## Summary
A blow gets one small piece of luck: it may only graze. Agility gets its two uses, more grazes and a quicker next blow. The old rate formula goes in the same change. Builds on 4b (agility no longer touches walking) and 4c (out of breath).

## Decisions
1. **Chance** = the stored `evasion`, which gets its first reader. Derived in the one place that derives stats: 0.05 + 0.01 x max(0, agility - 5) + gear + traits, cut to 0 to 0.40. The skill and trait terms that exist already begin to work: Quick +0.02, and Swift Reflexes, whose size moves to data. Every body learns Swift Reflexes at level 5 today, so it goes from 0.10 to 0.05 (designer, 2026-12-29): an average body is grazed 1 in 20 up to level 4 and 1 in 10 from level 5. The Bible line and the skill's description, which promises 10%, say so.
   **Agility from birth counts.** The evasion kept at build no longer leaves the agility term out as a residual; evasion and quickness are both derived when a body is compiled, spawned, born or rebuilt, by the same function as later. A save made before keeps its stored numbers until the body's stats are next derived. Core gets the numbers as arguments; it may not read content. The amounts per point are rows of the attribute table: agility adds 0.01 to the chance, counted from 5, at most 0.35 more. In a combat settings record: the first chance 0.05, the limit 0.40 after gear and traits, share of damage 0.25, and the list of conditions under which nobody is grazed.
2. **Never grazed:** asleep (a collapsed body counts as asleep), frozen or stunned, out of breath (named by its body-state row's id, not by a second name). The row lists condition names; code knows each name once, in one table of predicates. An unknown name fails at load.
3. **Draw.** `Domain.COMBAT`, reserved so far for "no luck in fights", keyed by seed, tick, attacker, and a sub-id from the defender and the sort of blow, so two blows of one attacker in one tick are two draws. The keyed draw is one function that also takes a purpose, so a second sort of luck never shares a number; the graze rule asks it. One function `grazes(...)` for all callers: plain, skill, area and its splash (there is no free swing any more). A sub-id must stay under 65536: keep it by a remainder; a shared draw is still repeatable.
4. **Damage.** `calculate_damage` takes the share (1.0 or 0.25) and applies it before its one rounding and the least of 1. The choice of a blow and every estimate use the full damage: no body foresees luck.
   `last_hit_damages`, read only by the two rules that judge whether the next blow kills, keeps the **full** blow, after armour and before the graze: a body just grazed does not take the enemy for weak. Its docstring says so; its form does not change.
5. **Record.** `grazed` on the fight blow and on the damage event; the event adds up blows by attacker, so it carries the number of grazes. The report by kind reads the fight mark. The older path that builds damage events without blows shows no grazes; the limit is written there.
6. **Critical hits** go: the two fields in the profile schema and in every row (the catalog fingerprint changes), and the text that promises them. The same dead promises beside them go too when nothing reads them: `accuracy` of the combat profile, `crit_bonus` of equipment, `crit_rate_bonus` in the metadata page. The ignored evasion of `fleet_foot` and the weather's unread evasion factors are listed as limits.
7. **Quickness.** Readiness a tick = 10 x min(2, 1 + p / (p + 49)), p = agility above 5; below 5 nobody is slower than 10. It replaces 10 + (agility - 5). At 15 agility: 11.7 instead of 20. The curve is a row of the attribute table with the new word "quicker, each further point a little less", which owns its two numbers, 49 and the limit 2. The bar's own numbers, 100 for a blow, 10 a tick and what a blow costs in stamina, move from code to the combat settings record (owner, #1093 8171370268); a test changes each in data and sees the body change. The limit is double readiness, which is about 1.8 times the blows, since the tick of a blow brings none. Later weapon rhythm, traits and gear add inside the same limit. `speed` on the combat component stays as it is, unread.
8. **What is left over counts.** Below 100 a body gains its full amount and is not cut at 100; at 100 or more it gains nothing, so the tick of the blow itself brings nothing, as today. An act takes 100 away. The leftover is therefore always less than one tick's gain and nobody saves a second blow. The patch needs no upper limit of its own: a cost only takes away, and a bonus (a paid bed) gives `max(current, min(100, current + bonus))`; when a cost and a bonus arrive in one tick the cost is taken first. The state page and the export show at most 100. An ordinary body strikes as often as today.
9. **Ready in the same tick:** among the blows of one tick, the attacker with more left over (`max(0, readiness - 100)`) goes first, then the lower id. Only blows change places, among their own places in the action phase; eating, resting, selling and working stay in id order, or a quick body would get the last bed.
10. **Engaged hold.** It must last at least the slowest interval: 100 / (10 x 0.5) + 1 = 21 as today, now true for every body because low agility no longer slows. The load check reads the same function as the gain. So does the comparison of paces before a flight, which counts the ticks between two blows.
11. Agility stays closed to placed points: a small ticket of its own after the level-up points (order agreed with the designer, 2026-12-29).

## Steps
Run 1: 7 to 10 with units (quickness, leftover, order, hold). Run 2: 1 to 6 with units, scene, docs, divergence 2.338 which supersedes 2.8.

As built (decisions 1 to 5): the derivation starts from the stored base, which is the data's first chance; the builder takes a rule that answers (first chance, chance); both
`last_hit_damage` and `last_hit_damages` keep the full blow; the share is an argument of `damage_from`, not of `calculate_damage`.

## Scope guards
No weapon rhythm, no critical hit, no spread of damage, no new attribute use.

## Vision and consumers
Later bonuses to quickness and to grazing enter by the two derivations. The condition table is what guard, charge and opportunity rules can ask too. One function draws, so a second sort of luck has a place.

## Risks
Bodies that had much agility strike slower than before: 20 becomes 11.7 at agility 15. In three days all bodies start at 5, so nobody notices yet. Equal fights are upset a little more often.

## Revert path
Revert the PR; its rows and its code go together. A saved readiness over 100 is cut by the older clamp.

## Design review
FIT_WITH_NOTES, 2026-12-29. All six must-changes are taken in, and the designer confirmed the changed points. Sentence for the PR: "A blow now sometimes only grazes, more often against a quick body, and a quick body strikes a little sooner; the same seed gives the same fight."
