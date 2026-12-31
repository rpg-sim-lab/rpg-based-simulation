---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES
artifact_type: test_plan
date: 2026-12-31
tags: []
---

# Test plan: perception lengthens the senses

1. Units: the gate (`tests/unit/world`), the attribute table and level-up choice (`tests/unit/progression`, `tests/unit/content`), leads (`tests/unit/strategic`), as listed in section 4 of the plan.
2. One new scene with a control, in `tests/mechanic_scenarios`.
3. Existing: all units of world, progression, content, core, strategic, ai, engine, combat, observability; every mechanic scene; integration of observability, strategic, content, progression, worldassembly; simulation quality; architecture and static checks.
4. mypy on every changed source file.
