---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
artifact_type: investigation
tags: []
---

# Investigation

Written at close (2026-12-14) from the ticket, the run outputs and the planner rulings, not before the change.

## Question
Why are town-to-wolf combat updates rejected while both sides keep "choosing" to engage?

## Found
- Counts over 28 runs (count_pairs.out sha ef347268): town_council and wild_beast_pack damage each other 0 times; engage verdicts town to wolf run into thousands per run.
- Inspected: the REJECTED rows are refused opportunity attacks on a body stepping away. No blows between the pair is intended (decision 47: a wild creature is regarded by appraisal, never by faction verdict).
- Defect: `CombatEngagementPhase` picked the nearest candidate by faction verdict alone, so it gave verdicts toward bodies nobody may attack and a nearer wolf could hide a real enemy.

## Found during the fix
- Fresh-eyes review (inspected): counting a wild pair's recent hit as an attack target let the biter take the posture from a real enemy that tactical fights.
- The hunting scenario's known defect (TCK-20261116) is timing-dependent: a goblin starting its walk 3 ticks earlier (inferred: its new risk belief) moves the kill and hides it (kit trace_red3).
- A hand-built body has no common knowledge and believes every kind `medium`.
