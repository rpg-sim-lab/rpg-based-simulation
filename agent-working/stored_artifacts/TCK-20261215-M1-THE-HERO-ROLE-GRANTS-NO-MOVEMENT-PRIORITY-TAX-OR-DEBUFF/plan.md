---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF
artifact_type: plan
phase: done
date: 2026-12-21
tags: []
---

# plan for TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF

Written at close from the ticket and the run records; not a pre-implementation document.

1. Remove the role terms from `get_entity_priority` and `OccupancySnapshot.from_state`; keep the low-hp term.
2. Delete `src/world/regional_sovereignty.py` with no-caller evidence; remove its mechanism entry (#634 7764013311).
3. One test per HERO-legacy occupation; fix STRAT-243; drop the allowlist rows.
4. Measure CONTROL and R3A SimQ arms; re-pin only rows the change moves beyond tolerance.
