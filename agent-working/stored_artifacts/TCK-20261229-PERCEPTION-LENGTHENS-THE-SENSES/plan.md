---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES
artifact_type: plan
date: 2026-12-31
tags: []
---

# Plan: perception lengthens the senses and takes points

Rulings by rpg-designer, 2026-12-31. Owner: #1093 8171585807, 8243094213, 8243248614.

## 1. The senses
1. Two rows in the table of what a point gives, and their two words in its list:
   - `{attribute: perception, changes: sense_reach, how: adds, per_point: 0.01, counted_from: 5, most: 0.25}`
   - `{attribute: perception, changes: leads_kept, how: adds, per_point: 0.05, counted_from: 5, most: 1}`
2. The gate divides the distance by `1 + sense_reach` of the perceiving body, before the fall-off. One line, for all four callers and every scored sense. Touch keeps the real distance. A body at 5 or below: factor 1, nothing changes, bit for bit.
3. The ten tiles anybody looks around stay. So do the settings' load checks, which are for a body with factor 1; the check that a still body is not heard holds for any factor, because it is taken at distance 0.
4. Leads kept: 5 and what the row adds, cut to a whole number (6 from perception 25), in place of 4 and one per three points. At 5 it is 5, as today.

## 2. The points
1. Perception joins the open attributes. Gains: strength 3, vitality 3, endurance 2, agility 2, perception 2 (12 as before).
2. Push rows: temperament perception -0.2; fights, flights and wounds 0. Kind, taste and chance work by themselves.
3. Points already placed are not moved.

## 3. Not in this change
Opponent strength certainty; stealth; new senses; spirit.

## 4. Proof
- Scene, real kernel, default flags, two kinds (a human and a goblin or orc): at night an enemy stands 7 tiles away. The body with perception 25 notices it and acts on it, its twin at 5 does not, by the final result (it has struck, fled or moved away from its course, the twin has not). Control: by day both notice it.
- Units: the distance at which each of the seven senses stops for factor 1, 1.1 and 1.25; at 5 and at 3 the results equal the old ones; touch unchanged; a cry heard farther; leads at 5, 24, 25; two bodies of one kind and different taste place perception differently; a wrong row stops the load.
- Existing expectations that move: level-up numbers with 3, 3, 2, 2, 2. Each one is named in the ticket with old value, new value and rule.

## 5. Design review
Not due: no new record, field, shared mechanism or cross-domain seam. Two words join a list made for this.

## 6. Risk
A sharper body notices more enemies and more food, so it wakes and flees more often. Watch: how often bodies with perception above 5 notice something their kind would not. Wrong if: nothing is noticed beyond the usual distance, or somebody sees or smells a thing more than ten tiles away (cries already carry farther).

## Changed after the fresh review
The leads part (row `leads_kept` and point 4 above) is left out: the limit it would change has no live caller. See the ticket.
