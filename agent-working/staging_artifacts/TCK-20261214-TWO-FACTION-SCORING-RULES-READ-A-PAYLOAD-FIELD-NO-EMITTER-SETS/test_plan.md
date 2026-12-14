---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
phase: inprogress
date: 2026-12-14
tags: []
artifact_type: test_plan
---

# Test plan

## Proof Plan
- level: unit (emitter to scorer)
- proof kind: red then green
- oracle source: the DEFEND_BORDER rule (`tension_level > 0.5`) and the FACTION scorer table
- expected effect: one `tension_active` record when a faction's tension rises past 0.5
- selected commands: the new tests, then tests/simulation_quality, tests/unit/observability, tests/unit/domains/faction, tests/architecture, mypy gate, code-health

Cases: crossing; exactly 0.5; prior 0.5 then rising; seeded above; two rises past T in one tick and across ticks; unrelated faction; extractor rollback path matches the shaper.
