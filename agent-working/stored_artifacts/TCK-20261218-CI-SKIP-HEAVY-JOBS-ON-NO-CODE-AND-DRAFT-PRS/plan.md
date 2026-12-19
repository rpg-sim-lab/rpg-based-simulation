---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS
artifact_type: plan
phase: done
date: 2026-12-18
tags: [testing]
---

# plan for TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS

Written at close.

1. tools/test_architecture/ci_no_code_skip.py: allowlist classifier (fail open), AST doc-reader detector, test roots read from test.yml.
2. test.yml: one `changed-files` output `run_code_lanes` (false on a no-code diff or a draft; true on push, schedule, dispatch and on any error); heavy lanes and unit-infra's heavy steps key on it; `ready_for_review` added to the PR types; pinned doc readers run in unit-infra.
3. tools/delivery/ci_lanes.py: a lane reading the draft-dependent output reads `unknown (draft-dependent)`, never "runs".
4. Narrow two old shape guards; docs line and job table in docs/testing/migration_ci_lanes.md.
