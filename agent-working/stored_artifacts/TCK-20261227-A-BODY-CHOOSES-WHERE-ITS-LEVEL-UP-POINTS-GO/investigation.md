---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO
artifact_type: investigation
tags: [cognition]
date: 2026-12-27
---

# How a body places its points at a level-up (rpg-designer, v1, 2026-12-27)

For #1093 8119554379 (owner) and 8119607554 (lead). INSPECTED: the choice function, its caller, the settings and the stored life facts on main. The numbers below come from a paper script (level_up_points.py, beside this file), not from the game. All values are first values for the progression settings data.

## One change to the brief: endurance stays fixed for now
A vitality point gives +2 health and +0.3 defence. **An endurance point gives +0.5 health and nothing else:** the function that would turn it into stamina has no caller. No sensible body would choose it. So each level gives 2 endurance as today, and **the body places the other 10 on strength and vitality.** Each attribute has a row "open to choice: yes/no". Endurance opens by data when it carries stamina (big design); the rule below works for any number of open attributes.

## The rule
For each open attribute: **weight = its gain in data x (1 + the sum of its reasons)**, the bracket never below 0.2.

| Reason | Read from | Push at full strength |
|---|---|---|
| Kind | the species rows that exist, `attribute_tendencies` | low -0.2, low_medium -0.1, medium 0, medium_high +0.1, high +0.2, very_high +0.3; no row = 0. Each attribute reads its own row |
| Temperament | bravery | 0.6: brave to strength, careful to vitality (as today) |
| Taste | world seed + body id + attribute, computed, not stored | up to 0.5 for or against each attribute |
| Fights | remembered fight results (at most 8 opponents x 5): (won easily - nearly died, fled or lost) / max(3, all) | 0.3: easy wins to strength, hard fights to vitality |
| Wounds | recorded wounds, full at 3 | 0.3 to vitality |
| Chance | world seed + body id + new level + attribute | up to 0.15 either way |

For temperament, fights and wounds, "to strength" also means the same amount away from vitality. Kind, taste and chance work on each attribute separately. **Vitality needs its entry in the attribute file;** a species gets a vitality row only when the plan for that kind says so.

**Height already reached:** weight x min(1, 3 x the other open attributes' average / its own). It does nothing until one attribute is three times the others, then slows it smoothly. No body becomes all attack.

**Placing, point by point:** each of the 10 points goes to the attribute with the largest weight / (points it got this level + 0.5). On a tie, data order. This gives fair shares without rounding tricks, for two attributes or six.

Aptitude and the attribute cap apply afterwards, as today. Several levels at once: place each level by itself.

## Wits: one table, not two rules
Each reason is multiplied by the number for the body's wits:

| Wits | Kind | Temperament | Taste | Fights, wounds | Chance |
|---|---|---|---|---|---|
| small | 1 | 0 | 0.5 | 0 | 1 |
| medium | 0.5 | 1 | 1 | 0.5 | 1 |
| large | 0.25 | 1 | 1 | 1 | 1 |

A kind without declared wits counts as small. **Aim** gets its own reason row when ambitions exist (slice 6); no body stores an aim today, so nothing is built for it now.

## Life so far: what is not there
Collapses, days of work, hunger and kills are **not stored as history**. They stay out: this step records nothing new, and "what you do" belongs to the later practice points. The latest fight's record is still readable at the level-up, but it says the same as the fight memory, so it is left out.

## Reasons on the level event
At most two, typed (kind, temperament, taste, fights, wounds) with their attribute: the strongest pushes **that agree with where most points went**, each at least 0.1 apart between the attributes. None that strong: "kind". Event only, no state. The life-story page can then say "grew tougher: careful by nature, badly wounded".

## What comes out (five levels, 50 points, from 5 and 5; chance off)

| Body | Strength | Vitality | Reasons |
|---|---|---|---|
| Guard, bravery 0.8, wins easily | +40 | +10 | temperament, taste |
| Merchant, bravery 0.25, often nearly died, 2 wounds | +10 | +40 | temperament, taste |
| Troll, small wits, strength row very_high, some taste for strength | +30 | +20 | kind, taste |
| Brother A, bravery 0.5 | +30 | +20 | taste |
| Brother B, bravery 0.5 | +20 | +30 | taste |

- **Brothers with the same bravery and no life** differ by 5 points or more in 57% of pairs, by 0 or 1 in 15% (20,000 pairs). 10 points, as for A and B, are 5 attack against 20 health and 3 defence. Two wolves differ less: median 3.
- Over all medium-wits bodies with random lives, the middle 80% put 9 to 38 of 50 points into strength.
- **Control:** taste, life, kind and chance at 0 give exactly today's split at all 1,001 bravery values tried, for five levels; small wits give 5 and 5.

## Tests
1. The control above, against today's function, before it is replaced.
2. Same body, same seed: same points. Another seed: another taste. Taste is the same at every level.
3. Each reason alone moves points the stated way; with its number at 0 it moves none.
4. Small wits: bravery and life change nothing.
5. An attribute at more than three times the other gets fewer points than without the height rule.
6. Totals are always 10 + 2, also with several levels at once.
7. Real kernel: two bodies of one kind with different fight memories level up, and the event names the reason.

## Limits
- Taste changes the start of nothing: bodies differ only once they gain levels.
- More bodies become one-sided than today. The team role (front fighter or protector) switches at a lead of more than 5 points, so roles will settle earlier. I expect fights to end differently; I cannot say how.
- Wounds never heal in the records today, so an old wound pushes for life. That is accepted here; "wounds into scars" is a later design.
- The levelling rework may change the totals. Only data changes then.
