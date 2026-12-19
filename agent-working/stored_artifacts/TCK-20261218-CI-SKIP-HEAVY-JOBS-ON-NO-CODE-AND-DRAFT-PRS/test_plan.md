---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS
artifact_type: test_plan
phase: done
date: 2026-12-18
tags: [testing]
---

# test_plan for TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS

Written at close.

| AC | tests |
|---|---|
| AC1, AC2, AC4 | tests/tools/test_ci_no_code_skip.py (allowlist, fail open, CLI) and tests/architecture/test_ci_no_code_doc_reader_pins.py (workflow wiring) |
| AC3, AC4b | draft PR #1167 run (sim lanes skipped) and workflow_dispatch run 50304936831 (all lanes) |
| AC4a | red unit case `test_guard_goes_red_for_an_unpinned_doc_reader` |
| ci_lanes | tests/tools/test_delivery_ci_lanes.py |

## Proof Plan

- Level: unit tests and CI on the feature branch (no `src` import, no host slot).
- Oracle source: the ticket Scope and Acceptance Criteria plus testing-planner rulings 6a and 7 (job table).
- Proof kind: positive and negative path cases; the real test.yml parsed by the guard; a draft PR run and a dispatch run.
- Expected effect: a docs-only diff skips the sim lanes, a src diff and every non-PR event runs them, a draft skips them.
- Selected commands: `gh workflow run test.yml --ref testing-ci-skip-no-code-and-draft`; PR #1167 checks.
