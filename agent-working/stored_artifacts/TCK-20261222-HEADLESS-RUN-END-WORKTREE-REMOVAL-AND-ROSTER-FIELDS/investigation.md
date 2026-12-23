---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS
phase: done
date: 2026-12-23
artifact_type: investigation
tags: [ai, governance, delivery]
---

# Investigation: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS

Written at close, from the handover note's scope (the planner's OK of 2026-12-23).

Run records (`headless_runs.py`) already carry worktree, branch and `ended_at`, so `end` needs no new durable record. The writer lease and process identity come from `state.py`; shard naming from `monitoring_batch_identifier.resolve_batch_identifier`. Found while testing: `git status --ignored` collapses a directory holding only ignored files to the directory's name, so the ignored check uses `--ignored=matching`.
