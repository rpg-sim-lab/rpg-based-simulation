---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS
artifact_type: test_plan
tags: []
---

# Test Plan: TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS

Written at close (2026-12-14), from the work as done; not a pre-implementation record.

- Static shape test: manual trigger only, read-only token, no kept credentials, no uv cache, no concurrency group, pinned runner, overwritable uploads, verify before the table.
- Existing guards: actions pinned by SHA, context passed through env (the new file added to its list).
- Host smoke of one short cell through the kit, with a partial stage refused.
- Not testable before the merge: a real dispatch.
