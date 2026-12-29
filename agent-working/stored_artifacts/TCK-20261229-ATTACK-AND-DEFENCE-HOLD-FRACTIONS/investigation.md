---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read in the code on 2026-12-29; nothing run.

- The amounts per point have one home, the attribute terms in core. It cuts half of strength and 0.3 of vitality to whole numbers. The residual at spawn and the derivation both use it.
- Attack and defence are cut a second time where the generator spawns a body and where class growth is added; the splash halves attack with a whole-number division; the magic skill's number is cut before the damage sum.
- Wound and scar penalties are cut where they are made, to whole numbers.
- The damage sum already works in fractions and cuts once, at least 1.
- All four numbers are in the state hash and in saves. Python writes 10 and 10.0 differently in the hashed text, so the kind of number must be the same everywhere.
- Shown by the state page, the hit report, the review record's level row and the frontend's inspection panel.
- Readers that judge strength take the numbers as they are and work with fractions.
