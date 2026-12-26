---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS
date: 2026-12-25
tags: [testing]
---

# Test plan
## Proof Plan
- level: unit
- proof kind: fixture rows through `collect`, `compare` and `render_report`
- oracle source: ticket acceptance criteria 1 to 3
- expected effect: pinned lists and verdict equal with and without unpinned entries; a failed pinned key still red.
- selected commands: `pytest tests/tools/test_simq_nightly.py tests/tools/test_simq_nightly_issue.py tests/static/test_ci_simq_nightly_workflow_shape.py`
