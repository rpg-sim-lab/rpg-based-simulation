---
status: historical
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW
artifact_type: test_plan
phase: done
date: 2026-12-25
tags: []
---

# Test plan

- `tests/mechanic_scenarios/test_a_status_effect_survives_a_kernel_tick.py`: real kernel, default flags, shared runner. A list of wounds and a list of scars each make the view rebuild; the control holds both as tuples.
- `tests/unit/core/test_rebuilt_components_keep_every_field.py`: every init field of every rebuilt component, none excluded.
- `tests/unit/core` and `tests/architecture` unchanged.
