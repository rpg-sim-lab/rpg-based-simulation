---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
phase: done
date: 2026-12-13
tags: []
artifact_type: test_plan
---

# Test plan

Written at close, from the ticket, the run records and the planners' messages.

- Tool tests: `tests/unit/tools/test_simq_combined_reanchor.py` (mean, no-data, mixed, narrow tolerance, offset 0 failing the mean, each refusal).
- Readers: `tests/simulation_quality`, the `test_simq_*` tool tests, the corpus diversity tests (fast and isolated slow), mypy gate and code-health.
- Fixture identity: the committed file's sha256 equals the tool output's.

## Proof Plan

- level: integration (every reader of the fixture) and unit (the re-anchor rule)
- proof kind: recorded run plus byte identity of the committed fixture with the tool output
- oracle source: audit_mode runs on f2c89cdaf, and the old anchors for the dating
- expected effect: every anchored cell passes on its offset-0 run; the 2 held cells keep old anchors that offset 0 passes
- selected commands: the reader run (mypy gate, code-health, fast and slow readers, `make simq-corpus-diversity-slow-isolated`)
