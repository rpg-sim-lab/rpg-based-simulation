---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET
artifact_type: investigation
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Investigation
Findings are in plan.md and in the trial report of 2026-12-25 (risks 1, 3 and 4). Checked by the planner on 2026-12-26: bubblewrap runs on u24 without extra rights; the light script needs its lock file under /run/user and the queue folder writable; the queue replaces its table by rename, so the folder and not the file must be mounted; one free worker slot exists for each of the three u24 roles; the grant's scope text is not enforced by code today.
