---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

The reading of the code is in `agent-working/stored_artifacts/TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC/investigation.md`; both tickets rest on it. Only what decides this one:

- The attack rows (`combat_profile`) are named by every archetype and read by no fight code. The blow is always physical.
- Reach comes from the stat profile and is replaced by the range of the item in the main hand. It is saved with a body, as is the readiness speed, and only worked out again when stats change.
- Weapon items carry categories (melee, ranged, magic) but no type; the ranges of bow and staff are set in code.
- The gear choice scores a weapon by its Attack and takes something off for each tile its reach is short of the body's own (`_wear_score`).
