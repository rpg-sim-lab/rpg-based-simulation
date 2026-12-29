---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE
artifact_type: plan
date: 2026-12-29
tags: []
---

# Implementation Plan

## Summary
A blow is physical or magical. That decides which attack it starts from and which defence it meets. The damage sum stays the one there is.

## Decisions
1. **The numbers.** Two rows in the attribute table: intelligence, `magic_attack`, 0.5 a point, counted from 0; spirit, `magic_defence`, 0.3, from 0. Two first numbers beside them in the same record: 8 and 2. Physical attack and defence have no first number there, because a kind's own row gives it.
2. **One home.** Two functions beside the skill numbers: the attack a blow of a sort starts from, and the defence a body has against a sort. The choice of a blow, its landing, and later the judging of a fight ask these two; none of them asks for intelligence or armour itself.
3. **Skill rows.** `category` knows `physical` and `magical`. `element` is an optional word on a magical row: fire, ice, lightning, holy, dark, as far as the names exist already; Fireball says fire. A load check refuses an element on a physical row. Nothing reads it yet; the skill's description on the page shows it.
4. **A magic skill's attack** = magic attack x power, not cut. With 5 in everything: 10.5 x 2 = 21 against 3.5, which gives 15.
5. **What a blow meets.** The damage sum takes the defence as a number. Cover, high ground and flank count for magic as for a blow.
6. **The choice** compares each blow against its own defence. The free swing and the splash are physical.
7. **Wear.** Where a skill blow wears weapon and armour today, a magic one wears neither.
8. **The record** of a blow already names the skill; the report can tell magic by it. No new event.
9. **Wounds and scars** lower the stored attack, so they do not weaken magic. Written as a known limit.

## Steps
One run: rows and functions, choice, landing, wear, scene, docs with divergence 2.340.

## Scene
Real kernel through `run_scenario`, default flags. A human and a goblin mage, each with a fireball, against a guard in heavy armour. Controls: the same with 50 more strength and a sword (same fireball damage), and a guard with 30 spirit (more casts needed). Final result: who is down, after how many casts.

## Vision and consumers
A staff is an item row that adds to magic attack; a plain magic blow is a skill row with power 1; "weak against fire" is a row per kind that asks the element. None needs a third attack.

## Scope guards
No change to any physical number. No change to who learns Fireball.

## Risks
A body with Fireball becomes better against armour and worse when it was strong. After the level-up points nearly every person may still learn Fireball until the birth traits give the gift for magic; intelligence stays closed until then.

## Revert path
Revert the PR.
