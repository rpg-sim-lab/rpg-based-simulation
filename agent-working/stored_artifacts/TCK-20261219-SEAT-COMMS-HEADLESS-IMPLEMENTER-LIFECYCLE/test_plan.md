---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE
artifact_type: test_plan
tags: [ai, governance, delivery]
---

# Test plan: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

Written at close; the test list it describes is plan.md's.

## Proof Plan

Level: unit and supervisor integration with a fake `claude`; permission rules on a real worker. Proof kind: executed tests
and a probe kit (q312, q318, q329). Oracle source: the amended acceptance criteria and plan.md. Expected effect: each
listed call is refused or runs as the table says; a killed or silent run is recorded. Selected commands: rpg_light.sh on
`tests/tools/test_session_headless_runs.py` and `test_session_headless_worker.py`; the probe kit through the host queue.
