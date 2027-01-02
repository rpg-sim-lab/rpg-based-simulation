---
status: active
layer: architecture
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# Test plan: the same ground in both clients

- Python: the tests of plan steps 3 and 4.
- Web (run by asset-planner, a worker cannot start node): the new test, and the whole folder of the visual-asset tests unchanged and green.
- Controls: a changed order, number or seed in a copy of the data file makes the web test and the Python test fail.
