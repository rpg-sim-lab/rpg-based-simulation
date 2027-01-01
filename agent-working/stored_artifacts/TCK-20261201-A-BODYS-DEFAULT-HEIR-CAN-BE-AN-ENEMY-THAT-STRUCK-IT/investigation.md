---
status: active
layer: world
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261201-A-BODYS-DEFAULT-HEIR-CAN-BE-AN-ENEMY-THAT-STRUCK-IT
date: 2027-01-01
tags: [lifecycle]
---

# Investigation

Read on main 14ed16c06.

- `_select_default_heir` takes every living creature on the dead body's cards that hold a feeling; score 0.6 x familiarity + 0.4 x (feeling moved to 0..1); ties by the later change, then the lower id. A negative feeling only weighs less.
- Any hit writes a feeling of -0.1 and a familiarity of 0.05, so a striker alone on the cards wins. Seen once: the ticket, body 26 at tick 905.
- `_apply_death` uses a named heir first and checks only that it exists. No code in `src` names one while alive; only tests do.
- The feud and the dying wish are given inside the same branch as the estate, after the heir is known.
- Readers of `heir_entity_id` outside the lifecycle: the campaign scorecard, from a details dict. No live reader.
- Chapter 05 named OLD_AGE and COMBAT as triggers; the code asks for no cause.
- Tests that name an heir build it without a card, so the limit does not bar it.
