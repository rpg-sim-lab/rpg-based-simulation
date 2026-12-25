---
status: historical
layer: testing
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES
phase: done
date: 2026-12-25
tags: [testing]
---

# Test plan: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES

`tests/unit/tools/test_nightly_batch_logic.py`: the tick boundary on a synthetic record and replay; each missing-data case reads "not read"; the report says "not measured"; one real 150-tick run with a starving body that has coin and an heir and with level points planted, plus the control for the dead-body count. The other `test_nightly_batch_*.py` files run with it.
