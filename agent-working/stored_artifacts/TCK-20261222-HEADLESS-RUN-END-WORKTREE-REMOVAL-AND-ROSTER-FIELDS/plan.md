---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS
phase: done
date: 2026-12-23
artifact_type: plan
tags: [ai, governance, delivery]
---

# Plan: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS

Written at close, from the handover note's scope (the planner's OK of 2026-12-23).

Checks in order: authority on origin/main, runs closed, worktree identity, lease, merged PR at HEAD, status, ignored files. Only then carry unsaved shard rows to the caller's branch shard, read back, restore the source, re-check status, `git worktree remove` without force. SessionStart adds one line per open run for a planner seat.
