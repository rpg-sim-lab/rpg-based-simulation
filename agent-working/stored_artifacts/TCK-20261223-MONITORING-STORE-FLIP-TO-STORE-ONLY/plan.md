---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY
artifact_type: plan
tags: [process-improvement, agent-monitoring]
---

# Plan

Written at close (2026-12-24) from the ticket, the commits and the saved job outputs.

The design is the plan of TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.
1. Set `MODE = "store"`; move the mode pin, fixtures and README.
2. Make git-shard tests follow the rows, or mark that they test the git path.
3. Point the simq-audit count at the readers.
4. Keep the leave-no-trace guards able to fail (criterion 10, rpg-planner's conditions).
5. Apply the owner's approved CLAUDE.md patch 2.
Revert: the steps in the ticket's "For the PR body".
