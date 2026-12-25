---
status: active
layer: testing
authority: P2
artifact_type: test_plan
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT
date: 2026-12-25
tags: [testing]
---

# Test plan: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT

- Built records (`tests/unit/tools/test_nightly_batch_land_towns.py`): the cases of the ticket's acceptance criteria 2 and 3, one left-out change per sort
  that still shows at the end, a missing tick, and a world with no sort of place or no working building.
- Real short run (`tests/unit/tools/test_nightly_batch_metrics.py`): the cell has the block; a replay without its added places is refused.
- One real full cell on the queue: the added time, and the final state's hash before and after the block is computed.
- Mutation-style controls are the refused replays above. mypy and the code-health gate on the changed files.
