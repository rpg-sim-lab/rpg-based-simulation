---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS
phase: done
date: 2026-12-12
tags: []
---

# Test plan

Written after the tests, before the first run.

- tests/simulation_quality/test_survival_pillar.py: each row's delta; only the three causes score; unmatched deaths count toward neither score nor min_events; overall identical with and without SURVIVAL events at 4 and 5 weighted pillars with data; bad `when` refused at load; `when` on a hand pillar refused at build.
- tests/unit/observability/test_rpg_gate_metrics.py: R1.adds, R2.meals and R2.body_days values, the same row set on a quiet and a busy seed, no verdict fields, no meal row without a starving section.
- tests/integration/observability (starving bodies): a real run emits the R2 row and its events score in SURVIVAL.
- tests/tools/test_cognition_metrics.py: reflex counts, dropped count, "not measured", exit 2.
- Updated for the 11th pillar: event-weight rows, pillars table, kernel SimQ integration.
- Run (host slot first): tests/simulation_quality, tests/unit/observability, the gate and observability integration files, tests/tools/test_cognition_metrics.py, tests/unit/engine allowlist, tests/architecture, mypy, code-health.
