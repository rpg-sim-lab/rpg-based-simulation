---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN
date: 2026-12-25
tags: [testing]
---

# Test plan
## Proof Plan
- level: unit plus a check on real rows
- proof kind: fixture nights at the limits, and the saved nightly rows
- oracle source: ticket acceptance criteria
- expected effect: just under half quiet, exactly half red; 9 and 10 runs; half up and half down quiet; no red over the saved nights.
- selected commands: `pytest tests/tools/test_simq_nightly.py tests/tools/test_simq_nightly_issue.py tests/static/test_ci_simq_nightly_workflow_shape.py`
