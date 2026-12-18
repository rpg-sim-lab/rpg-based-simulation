---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS
artifact_type: investigation
phase: done
date: 2026-12-18
tags: [testing]
---

# investigation for TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS

Written at close.

- A literal-regex doc-reference inventory hit 135 test files; the AST detector (open/Path/read_text/glob/join near an allowlisted literal) finds 16 (testing-planner ruling 6a). Under the ~30 stop line.
- Draft state is not visible to a diff, so ci_lanes.py cannot say "runs" for a lane that a draft skips (agent-working-planner-u24 check 1).
- unit-infra must keep tests/unit/docs and tests/unit/tools on no-code PRs; they read docs/ and agent-working/.
