---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT
artifact_type: investigation
date: 2026-12-24
tags: [combat, lifecycle]
---

# investigation: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

- `hp_delta` netted a tick's hits, land and heals, and `alive_set` came from the last writer. So a heal could leave a dead body with health, or hide the last loss.
- Six places in src write `alive_set`: five hit builders in `src/engine/combat.py` and the land step. Each says True only when its own loss left health. None means "keep alive at 0 HP" or "bring back".
- All six write the same amount into `hp_delta` and into their named field, so the losses of a merged update can be read back.
- Heals: paid bed, town tile, level-up, vitality point, natural healing, and the level-up refill in the apply step.
- A vitality point spent earlier in the actions pass raised the health the next hit was judged on, so a fatal hit would have been called survived.
