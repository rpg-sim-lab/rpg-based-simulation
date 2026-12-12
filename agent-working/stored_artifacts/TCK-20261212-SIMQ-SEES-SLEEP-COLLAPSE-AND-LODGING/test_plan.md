---
status: historical
artifact_type: test_plan
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING
phase: done
date: 2026-12-12
tags: []
---

# Test plan (written at close)

- `tests/unit/observability/test_sleep_ledger.py`: each transition and what ends a sleep; deaths asleep; lodging and refusal; main sleep of a day; no state written; reset; a real kernel run with one body at the collapse line, with the final state hash equal with and without the ledger.
- `tests/simulation_quality/test_event_weight_rows.py`: every emitted event has a row or a reason.
- Negative control: base `event_recorder.py` and `scoring_weights.yaml`, expected 2 failures.
- mypy gate, parity schema check, code-health, architecture, simulation_quality, observability and the other test files naming a changed module.
- Added after review: the facade returns the engine's own functions; a real run with a sleeper writes one tally; a real hunger wake ending in a meal; a main sleep across midnight.
