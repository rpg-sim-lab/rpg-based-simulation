---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS
artifact_type: investigation
tags: [observability, testing]
---

# investigation: TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS

The option study is rpg-implementer-2's read of 2026-12-22 (re-record history, run time, what the pin carries), summarised in #1093 7974747131. Added for the build:
- Ticks that emit, counted from the deleted fixture: all_off_normal 200/200, all_off_light 195 and 162, off_PHASE2 195 and 162; as_built and default_flags 1 tick each. So only the first three get a count assertion.
- `combat_damage` is emitted by `extract` only on the rollback path, and under LIGHT only for a lethal hit (`extraction/combat.py`). `body_died` does not depend on flags or mode (`extraction/bodies.py`).
