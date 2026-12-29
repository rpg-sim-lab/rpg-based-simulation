---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

All in `tests/unit/engine/test_need_paths_on_foot.py`, small hand-made states; no compiled world except in the last one.

- A hungry body, a food node behind a wall of blocked tiles: warns. The same state with one tile of the wall open: no warning. (AC1)
- The same two states with an inn in place of the node, and with prey in place of the node.
- Food the kind cannot eat on its own side of the wall: still warns.
- One body of a breeding kind: warns "no pair". Two in one area: not. Two with a wall between: warns. A kind without a reproduction profile alone: never. (AC2)
- A grown body and a child count as a pair.
- The report leaves the state as it was (same fingerprint before and after).
- The existing tests of the report stay green; only the sentence that names prey changes.
- One compiled world runs through the tool's function without an error.

The warnings of the daily worlds are listed in the PR by the planner, who runs the tool in a host slot. (AC3)
