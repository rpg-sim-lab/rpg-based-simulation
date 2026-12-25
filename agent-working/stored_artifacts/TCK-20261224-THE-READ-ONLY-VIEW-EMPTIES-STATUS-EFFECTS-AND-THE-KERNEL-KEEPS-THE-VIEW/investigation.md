---
status: historical
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW
artifact_type: investigation
phase: done
date: 2026-12-25
tags: []
---

# Investigation

- `EntityState.to_readonly()` rebuilds the combat component when `wounds` or `scars` is a list, and passed `status_effects=[]`. `AuthoritativeState.to_readonly()` keeps the rebuilt bodies, so the loss is durable.
- Readers of the field: `engine/legality.py`, `engine/combat.py`, `engine/pipeline_phases/actor_validity.py`, `systems/strategic_systems/` (all ask for "frozen" or "stunned"). Writer: `StatusEffectPatch`. Nothing under `src/` creates a status-effect update, so no default world holds an effect and no state hash moves.
- Not checked: whether a loaded checkpoint yields lists.
