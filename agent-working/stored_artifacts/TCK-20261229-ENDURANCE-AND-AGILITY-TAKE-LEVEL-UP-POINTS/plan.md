---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS
artifact_type: plan
---

# Endurance and agility take level-up points: plan (rpg-planner, 2026-12-31)

For #1093 8243094213 and 8171585807: every attribute but charisma is to take points, each with its own reasons, one step at a time. All numbers are first values.

**In short.** The list of open attributes grows by two rows of data. The 12 points of a level stay 12, and now the body places all of them. One new reason, remembered flights, speaks for quick legs and long breath. Nothing new is stored.

## What changes
| | today | new |
|---|---|---|
| open | strength, vitality | strength, vitality, endurance, agility |
| base weight | 5, 5; endurance a fixed 2 | 4, 4, 2, 2 |
| bravery (bold +1, careful -1) | 0.6, -0.6 | 0.6, -0.4, 0, -0.3 |
| fights: easy wins against bad ends | 0.3, -0.3; a flight is a bad end | 0.3, -0.3, 0, 0; near deaths and losses only |
| flights, new: the share of remembered fights that ended in flight | - | -0.15, 0, 0.3, 0.15 |
| unhealed wounds | -0.3, 0.3 | -0.3, 0.3, 0, 0 |

- The order in the list is the order above; it breaks ties.
- Flights: number of remembered flights / max(`fights_full_at`, all remembered outcomes), from 0 to 1, times the wits row's own multiplier: small 0, medium 0.5, large 1, as for fights. It is a new name in the reasons' enum; the record keeps the reasons it had.
- The kinds' words: `medium_low` is written `low_medium` in every species row that has it (orc agility, intelligence, charisma; goblin intelligence). `kind_push` gets the two missing words, `very_low` -0.3 and `none` -0.3. The content check refuses a word that is not in `SIGNAL_LEVELS` and names the kind and the attribute.
- Taste and chance need no change: each attribute has its own draws already.
- "Out of breath in fights" and "blows taken" are not stored on a body, so they are no reasons (the ticket allows it).
- Agility gets half of endurance's push for a flight: it does not make a body run faster, and a body out of breath is never grazed, so breath saves the one that flees.
- The numbers are ruled by rpg-designer (2026-12-31).

## What stays
The placing of the points one by one, the height part, aptitude, the event and its two reasons. A saved body keeps its attributes; no saved field, no new state version.

## Steps (one worker run)
1. Data, schema checks, the new reason and its signal.
2. Units: the four attributes; flights alone, fights alone; a flight no longer pushes vitality; the tie order; every point placed at a total of 12 and at another total; an unknown word stops the load; the old bravery table with only bravery on.
3. Scene in the real kernel, two kinds, with a control: a human that fled its fights ends with more endurance than its twin that won them; a wolf does not care; a bold and a careful human with the same history place their points differently; with the two attributes closed in the data both place as before.
4. Law text: chapter 01 "Attribute growth", the contract page of attribute growth, a new divergence that amends 2.326, the parity row if one names the fixed endurance.

## Behaviour to disclose
Strength and vitality together get about 8 points a level, not 10, so a typical body gains about 4 health and 0.9 attack and defence together less a level, and more breath, quickness and grazes instead. Fights between high levels last about as long or a little shorter.

## What proves it
Creatures with different lives place their points differently, for reasons the event names (owner, #1093 8243248614). Which build wins a fight is not tested or tuned; a poor or one-sided plan is allowed.

## Design review
Not due: no durable record, no shared mechanism, no seam; one more row in a data table and one name in an enum. Checked against the later steps: perception and spirit are again a row each.
