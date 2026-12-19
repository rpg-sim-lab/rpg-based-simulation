---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER
artifact_type: test_plan
tags: [ai, governance, delivery]
---

# Test plan
- Synthetic ledger with 3 blocking FAILs over 2 gates plus 2 non-blocking FAILs: the table lists the blocking per gate/sub-check/reason; the non-blocking count line is present; "No gate failures" absent.
- Ledger window with no FAIL rows and all runs DONE: says "No gate failures this period".
- Ledger window with no FAIL rows but 2 non-DONE gate-failure runs: shows the run-status table, not "No gate failures".
- No ledger window: run-status table labelled as such.
- AC1: regenerate W51 into a scratch path (no tree write) and compare the 24 blocks. Needs no src import. Run only tests/tools retro tests after the host GO.
Not run until the planner OKs the plan and rpg-planner gives a host GO.
