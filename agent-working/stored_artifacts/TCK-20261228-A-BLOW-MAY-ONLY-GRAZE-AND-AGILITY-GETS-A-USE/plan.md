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
1. **Chance** = the stored `evasion`, which gets its first reader. Derived in the one place that derives stats: 0.05 + 0.01 x max(0, agility - 5) + gear + traits, cut to 0 to 0.40. The two skill and trait terms that exist already (Swift Reflexes, Quick) begin to work: disclosed. Numbers in a combat settings record: base, per point, cap, share of damage 0.25, and the list of conditions under which nobody is grazed.
2. **Never grazed:** asleep (a collapsed body counts as asleep), frozen or stunned, out of breath. The row lists condition names; code knows each name once, in one table of predicates. An unknown name fails at load.
3. **Draw.** `Domain.COMBAT`, reserved so far for "no luck in fights", keyed by seed, tick, attacker, and a sub-id from the defender and the sort of blow, so two blows of one attacker in one tick are two draws. One function `grazes(...)` for all callers: plain, skill, free swing, area and its splash. A sub-id must stay under 65536: keep it by a remainder; a shared draw is still repeatable.
4. **Damage.** `calculate_damage` takes the share (1.0 or 0.25) and applies it before its one rounding and the least of 1. The choice of a blow and every estimate use the full damage: no body foresees luck.
5. **Record.** `grazed` on the fight blow and on the damage event; the event adds up blows by attacker, so it carries the number of grazes. The report by kind reads the fight mark.
6. **Critical hits** go: the two fields in the profile schema and in every row (the catalog fingerprint changes), and the text that promises them.
7. **Quickness.** Readiness a tick = 10 x min(2, 1 + p / (p + 49)), p = agility above 5; below 5 nobody is slower than 10. It replaces 10 + (agility - 5). At 15 agility: 11.7 instead of 20. The curve number and the limit are data. Later weapon rhythm, traits and gear add inside the same limit. `speed` on the combat component stays as it is, unread.
8. **What is left over counts.** Below 100 a body gains its full amount and is not cut at 100; at 100 or more it gains nothing. An act takes 100 away. So the leftover is always less than one tick's gain and nobody saves a second blow. The clamp of the patch becomes 100 plus the largest gain; a bonus (a paid bed) lifts to 100 and never lowers. A reader that shows or shares readiness shows at most 100. An ordinary body gains exactly 10 and is unchanged.
9. **Ready in the same tick:** the one with more left over acts first, then the lower id. The place that decides is the action phase, which goes by id today; the scheduler's order does not decide it.
10. **Engaged hold.** It must last at least the slowest interval: 100 / (10 x 0.5) + 1 = 21 as today, now true for every body because low agility no longer slows. The load check reads the same function as the gain.
11. Agility stays closed to placed points (own ticket).

## Steps
Run 1: 7 to 10 with units (quickness, leftover, order, hold). Run 2: 1 to 6 with units, scene, docs, divergence 2.338 which supersedes 2.8.

## Scope guards
No weapon rhythm, no critical hit, no spread of damage, no new attribute use.

## Vision and consumers
Later bonuses to quickness and to grazing enter by the two derivations. The condition table is what guard, charge and opportunity rules can ask too. One function draws, so a second sort of luck has a place.

## Risks
Bodies that had much agility strike slower than before: 20 becomes 11.7 at agility 15. In three days all bodies start at 5, so nobody notices yet. Equal fights are upset a little more often.

## Revert path
Revert the PR; its rows and its code go together. A saved readiness over 100 is cut by the older clamp.
