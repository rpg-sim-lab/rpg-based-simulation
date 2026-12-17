---
status: historical
artifact_type: test_plan
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS
phase: done
date: 2026-12-12
tags: []
---

# Test plan (written at close from the session's work)

- tests/simulation_quality/test_event_weight_volume.py: stored records score as before (stored scores), a new row at its rate leaves the pillar score, penalties unscaled, rate and category refusals, unread rows add no volume, the 2 x V0 report, the caps.
- tests/simulation_quality/test_event_weight_rows.py: the baseline set is pinned; every emitted and listened event has a row or a reason.
- Negative control: the new test file against main's src and config.
- mypy gate, parity schema check, code-health; tests/architecture, tests/simulation_quality and the other test files naming a changed module; test_corpus_diversity slow tests compared with main.
