---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED
artifact_type: test_plan
date: 2026-12-29
tags: [testing, observability]
---

# Test plan

New `tests/unit/tools/test_nightly_batch_quests.py`, with small built replays (look how `tests/unit/tools/test_nightly_batch_checks.py` builds one for `repeated_moves`):

1. Created and never taken: 1, 0, 0.
2. Taken, then dropped: 1, 1, 0.
3. Finished (a quest update that sets REWARD_PENDING), sent again as a retry, then paid: finished is 1. A quest update with progress only: 0.
4. Taken by a body that dies: still counted.
5. Finished, then removed from the body before the end: still counted.
6. The same project id on two bodies counts twice; a project of another kind never counts.
7. No quests: 0, 0, 0. No manifest, a missing tick, a broken record: `not_read` with a reason. In the technical report the two read differently ("0" and the not-read text), and the reason is listed.
8. A "MULTI" quest update with two finished quests: finished is 2.
9. A reference batch without the block does not break the report.

Extend the existing real-kernel test in `tests/unit/tools/test_nightly_batch_metrics.py`: the block is there; created and taken equal the quests read from the live state at every tick (changed after q1020: `cognition_metrics` cannot tell a quest from a route project); `final_hash` of the cell equals the hash of the kernel's state taken before `compute`. If the run finishes no quest, assert that the count equals the run's `quest_reward_dispensed` events all the same (0 = 0 is fine; the built replays prove the rest). No second kernel run.
