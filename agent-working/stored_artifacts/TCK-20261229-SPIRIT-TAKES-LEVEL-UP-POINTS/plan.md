---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS
artifact_type: plan
date: 2026-12-31
tags: []
---

# Plan: spirit takes level-up points

Rulings by rpg-designer, 2026-12-31. Owner: #1093 8171585807, 8243094213, 8243248614.

## 1. The points
1. Spirit joins `open_attributes`, last. Gains: strength 3, vitality 3, endurance 2, agility 2, perception 1, spirit 1 (12 as before).
2. Push rows: 0 for spirit in all four (temperament, fights, flights, wounds). Kind, taste and chance work by themselves.
3. **The kind's word.** The species rows call it `willpower`. A small map in the same settings record says under which name a kind's word stands when it is not the attribute's own: `kind_word: {spirit: willpower}`. An attribute that is not open, or a name no species row may use, stops the load. No name stands in code.
4. Points already placed are not moved.

## 2. The start of a fight names two more stats (TCK-20261231-A-FIGHTS-START-NAMES-BOTH-BODIES-QUICKNESS-AND-GRAZE)
The snapshot of a body in `combat_engagement_started` gets `quickness` (the final readiness speed) and `graze` (the final graze chance). Records only, nothing reads them in the game.

## 3. Not in it
A reason "was hurt by magic", new uses of spirit, intelligence and wisdom, charisma.

## 4. Proof
- Kinds, over many calculated bodies (a unit test, no scene): 300 or more dwarves and as many humans with their own ids, five levels: the dwarves place more spirit on average. Twelve of each would be too close to call (rpg-designer, 2026-12-31).
- Scene, real kernel, default flags, two kinds: bodies of one kind do not all place alike.
- The final result, in the same scene: a body that grew spirit takes less from one fireball than its twin that grew none. Control: the same blow with a weapon takes the same from both.
- Units: the split with no reason; the map (a word under another name counts, an unknown one stops the load); a kind without a word gets no push; the two new fields of the event.
- Expectations that move: the level-up numbers with 3, 3, 2, 2, 1, 1. Each is named in the ticket with old value, new value and rule.

## 5. Design review
Not due: no new record, no stored field, no shared mechanism. One small map joins a record that exists.

## 6. Risk
Perception gets half of what it got before (1 of 12 by weight, not 2). Watch: how spirit differs between kinds and between bodies of one kind. Wrong if: every body of a kind has the same spirit after five levels, or no creature ever has more than it was born with.
