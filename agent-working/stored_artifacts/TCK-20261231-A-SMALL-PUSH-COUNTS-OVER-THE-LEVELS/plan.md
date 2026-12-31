---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS
artifact_type: plan
date: 2026-12-31
tags: []
---

# Plan: a small push counts over the levels

Ruled by rpg-designer, 2026-12-31. Owner: #1093 8243248614.

## 1. The rule
1. `_place_points` gets one number d per attribute in place of the fixed 0.5.
2. d = max(rounding_least, fraction part of (u + new level x rounding_step)). u is one seeded draw from 0 to 1 per body and attribute, in the progression stream like taste (purpose 2, tick 0). Nothing is stored.
3. `rounding_step` 0.618 and `rounding_least` 0.01 are two numbers of the level-up choice, both over 0 and under 1; a wrong one stops the load.
4. The event's reasons: today a reason is named for attributes that got more than their usual share. With d a point can come from the rounding alone. The reasons named stay the ones that really push that attribute up; if none does, "kind" or nothing, as today. No reason "rounding".
   Built as: an attribute counts as raised only when it got more than its share and its weights' summed share of the points also exceeds it.

## 2. Tests
- Tests about exact splits stage a still rounding through the settings helper: step 0 and a staged u give d = 0.5 for all. If data alone cannot do that, the helper replaces the draw function, named in its text. No expected split is changed to a new lucky number.
- New units: the averages over 300 bodies and five levels stay as with d = 0.5 (within 0.2); a lasting push of 0.2 on spirit shows in the average of 300 bodies and does not with d = 0.5 (control); the same body gets the same points whether five levels come at once or one by one.
- Scene, real kernel, two kinds: two bodies of one kind that differ only in their id end with different spirit or perception after five levels; control: the same body run twice ends alike.

Built as: the averages are compared over 3000 human bodies, not 300. Over 300 the difference was 0.21 for agility and 0.23 for perception; over 3000 the largest of the six is under 0.1. The acceptance criterion says 300 or more.

## 3. Documents
Bible chapter 01 (the formula line), the attribute progression contract if it names the 0.5, list of intentional divergences **2.352**.

## 4. Design review
Not due: no new record, no stored field, one more number in a function of its own.

## 5. Risk
Every body's points change by a point here and there, so seeded worlds run differently. Watch: how perception and spirit differ between bodies of one kind. Wrong if: every body of a kind has the same spirit after five levels, or the average of an attribute moves.
