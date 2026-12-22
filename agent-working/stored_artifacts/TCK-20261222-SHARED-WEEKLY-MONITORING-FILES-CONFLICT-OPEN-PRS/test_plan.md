---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Test plan
- Two branches of a scratch repo each write all five kinds through the real writers, then merge one after the other with no `merge=union`: no conflict. The same with the bare names conflicts (AC1).
- The same rows as one bare file, and split over a bare file and shards: equal retro sections, refusal report and reset rows (AC2).
- Week close folds the five, keeps every row, second run changes nothing (AC3); main-checkout sweep from both names (AC4).
- Other-tree pending rows count a new shard (AC5).
- A writer whose target cannot be written returns False and raises nothing; existing guard tests stay green (AC6).
