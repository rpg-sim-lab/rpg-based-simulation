---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-TWO-TESTS-WRITE-INTO-THE-REPOSITORY-FOLDER
phase: open
date: 2027-01-01
tags: []
---

# TCK-20270101-TWO-TESTS-WRITE-INTO-THE-REPOSITORY-FOLDER

## Title
Two tests write their reports into pytest's temporary folder, not into the repository

## Status
INPROGRESS

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 2; src none; layers 1

## Request Summary
Found by lead-planner (ubuntu), sent by lead-planner-u24 on 2027-01-01: two tests leave a `tests/scratch/` folder in the working tree, and `headless_cli end` then refuses to remove a merged worktree.

## Scope
- The certification report test and the campaign report generator test write under `tmp_path`.

## Out of Scope
- What the two tests check.
- The general `scratch/` line in `.gitignore`: it covers every folder of that name, not only this one.
- A shared guard against files left in the repository: the run folders under `data/runs` that kernel tests leave on purpose or by default would all need an exception first.

## Acceptance Criteria
- [ ] Both tests pass and no test under `tests/` names `tests/scratch` as an output path.

## Related Tickets
TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND (the run folders, a separate cause).

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
`tests/integration/kernel/`, `tests/unit/domains/campaigns/`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Two tests write their report files to a fixed folder inside the repository and leave them there.

## Approach
Both take pytest's `tmp_path`. Their assertions are unchanged.

## Revert Path
Revert the commit.

## Implementation Notes
Only the output paths changed; the unused `os` import went with them.

## Test Summary

## Files Changed
- `tests/integration/kernel/test_certification_scenarios.py`
- `tests/unit/domains/campaigns/test_campaign_report_generator.py`

## Completion Summary
