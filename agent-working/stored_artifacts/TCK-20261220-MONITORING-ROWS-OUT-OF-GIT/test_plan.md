---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-MONITORING-ROWS-OUT-OF-GIT
artifact_type: test_plan
tags: [process-improvement, agent-monitoring]
---

# Test plan

`tests/tools/test_monitoring_store.py`: each moved kind written to git and store across two worktrees; kinds that stay
and folded files not mirrored; unwritable store; `shards` and `store` modes; compare equal, folded, one-sided rows,
retro from both sides, exit codes. Plus every `tests/tools` and `tests/static` file naming the writer or a module that
writes through it, on the light launcher in batches.
