---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
artifact_type: plan
tags: []
---

# Plan

Written at close (2026-12-14) from the ticket, the run outputs and the planner rulings, not before the change.

1. `_select_candidate` in `src/domains/combat_engagement/phase.py` judges nearby bodies with `engine/hostility.relation`, nearest first.
2. A relation() attack target wins; with none, a wild pair with a recent hit; else the nearest wary-of or threatening body, for risk belief and opponent memory only.
3. Only an attack target gets a posture.
4. Docs: ch02, divergence 2.269, COMB-367, the combat_engagement contract. Access-audit pin gains `world_time`.

Rulings: option (b), the two additions, the fallback ordering and the pin by rpg-planner; the hunting mark change by the owner (#1093 7696934760, correction 7696977426).

Out of scope: combat balance, the size appraisal, the discarded `ActionIntent` (cognition milestone), engine optimisation.
