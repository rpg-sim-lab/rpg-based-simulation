---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES
artifact_type: plan
phase: done
date: 2026-12-17
tags: [testing]
---

# plan for TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES

1. Add `CONTEXT`, `_context_reads`, `_narrow_reads`, `load_world_ids` and the three visitor shapes to the scanner.
2. Row names carry the shape, so they never merge with a name row in the (file, symbol, name) key.
3. Baseline rows cite this ticket, not the retirement ticket: a physical limit may stay, and the retirement list must be able to reach empty.
4. Add unit cases in the existing architecture test file; its synthetic trees get world and scenario ids.
5. Add `docs/plans/test_architecture/design_principle_probes.md` (testing-planner's page, not yet on main).
6. rpg-planner confirms the row reasons before merge.
