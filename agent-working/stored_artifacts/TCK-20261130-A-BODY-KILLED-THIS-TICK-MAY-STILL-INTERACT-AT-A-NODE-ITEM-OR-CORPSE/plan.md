---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE
artifact_type: plan
tags: [combat, lifecycle]
---

# Plan: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE

Written at close (2026-11-30): this ticket was a repro-only investigation, so the artifact records what was done and found; it was not written before the work.

Plan as carried out: (1) read both phases on a detached worktree of main 6d7b8f93c; (2) write one repro script per ticket, one scripted tick each, with a living-body control; (3) after review, add the applied-state judgement and a pipeline-level row with a real lethal attack; (4) run both with the host gate and the 3G cap; (5) report; (6) close by the designer's ruling 4487548b with docs and tickets only (no src, no tests, no data).
