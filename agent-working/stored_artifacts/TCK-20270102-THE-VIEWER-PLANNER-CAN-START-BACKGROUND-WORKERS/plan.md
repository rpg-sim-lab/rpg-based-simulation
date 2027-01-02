---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS
artifact_type: plan
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# Plan

Written while the change was built, after the draft existed.

1. Take over the draft: role, grant, settings, cards, worker rules.
2. `worker_godot.sh`: one clock of 540 s from the start of the import, `timeout -k 10` for both calls, a script at most 180 s of it; an error line in the import ends the run with 1.
3. Tests for the script with a stub engine: what counts as good, the import, the shared limit.
4. `test_session_roster`: the staffed set gets the viewer implementer.
5. The five waiting rule rows, and the two guides that name the replaced rule.
6. viewer-planner repeats the try with the real engine on the new commit. Then the merge ask.

Not changed: other roles' limits, `viewer/**`, CI.
