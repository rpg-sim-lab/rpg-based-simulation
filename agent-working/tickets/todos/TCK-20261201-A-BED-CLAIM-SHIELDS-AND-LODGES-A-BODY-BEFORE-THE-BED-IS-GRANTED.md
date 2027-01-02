---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261201-A-BED-CLAIM-SHIELDS-AND-LODGES-A-BODY-BEFORE-THE-BED-IS-GRANTED
phase: open
date: 2026-12-01
tags: []
---

# TCK-20261201-A-BED-CLAIM-SHIELDS-AND-LODGES-A-BODY-BEFORE-THE-BED-IS-GRANTED

## Title
A bed claim carried by an act's proposal shields and lodges a body before the bed is granted

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-12-01, post-M1, not HARD, on rpg-designer's read of the bed-claim rows (b771624e and its correction). The act-proposal strip does not cover it: lodged_in_set stays kept there (owner 7297622212 covers two other consumers only; the designer doesn't widen the branch).

Data: executed by lane A under #715 7297632036, script 586ed9f6, /mnt/data2/rpg-measure/wear_quest/out_wear_quest_bed_claim.json af231cd9, main bb1e4a661. One staged tick per row; it proves the mechanism, not a frequency.
- EXECUTED (row R): a stunned body's proposal claim alone lodged it (20003) and charged 10 gold, beside its own GLOBAL_PROPOSAL rejection. Latent: no code in src makes a stun (text search).
- EXECUTED (rows RK, RK control): a first-execution REST at an inn makes the body an invalid attack target that tick, for a lower and for a higher attacker id. The refused attack costs the attacker 50 readiness and ends its held ATTACK (TARGET_INCAPACITATED). The body was granted its bed in those rows, so a body whose claim is then refused for beds is by reading only.
- By reading: the routing applies every proposal to its working bodies before the first act, so the body reads lodged_in there; legality.py:72 refuses a lodged target, AOE skips it.
- Not shown and withdrawn: a killed body getting a bed (RK was NOT PRODUCED as a death case).
- Untraced: hp rose 3 to 14 in RK; two beds explain 10, the last 1 is unexplained.

## Scope
1. A designer ruling on when a claim becomes an effect. Idea, not a ruling: the claim isn't an effect until grant_beds grants it. It changes who can be attacked, so it needs its own measure.
2. If ruled: tests (a shielded body with no bed, a stunned body), docs (divergence 2.155 and its rows) and parity.

## Out of Scope
- The act-proposal strip.
- The double charge of a bed (TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD).

## Acceptance Criteria
- The ruling is recorded and followed, with a test for each row above.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
- TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD
- TCK-20261201-THE-READ-ONLY-VIEW-DROPS-A-BODYS-STATUS-EFFECTS
- overlap scan: search_docs, graphify and a text search of todos for lodge/bed. Nothing open covers it.

## Related Docs
- docs/guidelines/intentional_divergences.md 2.155, docs/engine/contracts/local_world_interaction_contract.md 2.1

## Related Stored Artifacts
- /mnt/data2/rpg-measure/wear_quest/out_wear_quest_bed_claim.json

## Related Code Areas
- src/engine/lodging.py, src/engine/pipeline_phases/actions.py, src/engine/legality.py

## Assumptions / Open Questions
- The rule for a claim that is later refused: the designer.

## Durable state, lifecycle and clocks
- None new.

## Implementation Notes
- 2027-01-02 (rpg-planner-ubuntu, area check): kept. Nothing since changes when a claim becomes an effect (`src/engine/lodging.py`, `legality.py`); the ruling for Scope 1 is the next line.
- 2027-01-02, rpg-designer: a body is safe from the tick it gets the bed; asking gives nothing. General rule: a request never protects or reserves anything, only what was granted does.
