---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS
phase: done
date: 2026-12-23
artifact_type: test_plan
tags: [ai, governance, delivery]
---

# Test plan: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS

Written at close, from the handover note's scope (the planner's OK of 2026-12-23).

One test per refusal (including unreadable `gh`), each asserting that no file and no worktree changed; the carried rows; a successful removal that keeps the branch; a grant only on the caller's branch; the SessionStart line present and absent. All on a scratch repository with a fake `gh`.

## Proof Plan

Level: unit and scratch-repository integration. Proof kind: executed tests. Oracle source: the acceptance criteria. Expected effect: each refusal leaves files and worktrees unchanged. Selected commands: rpg_light.sh on tests/tools/test_session_headless_end.py.
