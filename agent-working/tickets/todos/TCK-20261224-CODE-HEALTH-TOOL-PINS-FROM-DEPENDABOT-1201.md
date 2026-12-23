---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-CODE-HEALTH-TOOL-PINS-FROM-DEPENDABOT-1201
phase: open
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-CODE-HEALTH-TOOL-PINS-FROM-DEPENDABOT-1201

## Title
Move the code-health tools mypy, ruff, ast-grep-cli and import-linter to the #1201 versions, with their baselines checked

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Dependabot #1201 bumps 15 packages. lead-planner split it on 2026-12-24: the Python code-health tools go into PR 1 of the code-health batch, and lead-planner handles the runtime packages. This ticket covers four of the pins: mypy 2.4.1 -> 2.5.0, ruff 0.17.6 -> 0.17.8, ast-grep-cli 0.51.3 -> 0.51.4 and import-linter 2.17 -> 2.18. pyrefly 1.5.3 belongs to TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP. prek stays 0.5.12 (TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6).

## Scope
1. pyproject.toml pins, and uv.lock changes limited to those packages and their hard requirements. lead-planner reviews both files.
2. ruff and ast-grep: run the per-function two-version diff (python_code_standard.md rule for tool bumps) on one SHA. Falls are left for the tighten (TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE, PR 2).
3. mypy over the tree, compared with codebase/baselines/mypy_baseline.txt; lint-imports clean.

## Out of Scope
- Raising any ceiling or baseline entry. A tool that raises a row is dropped from the PR and named in its body.
- Runtime packages, and prek.

## Acceptance Criteria
- No code-health row, mypy baseline entry or import contract gets worse at the new versions. Evidence (counts per tool, SHA, both versions) goes in this ticket.
- Any dropped pin is named, with its reason, in this ticket and in the PR body.

## Related Tickets
- TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP, TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS (same PR 1)
- TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE (PR 2, measured at these versions)

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
None.

## Related Code Areas
- pyproject.toml, uv.lock
- codebase/baselines/code_health_exceptions.jsonl, codebase/baselines/mypy_baseline.txt

## Assumptions / Open Questions
- Heavy runs wait for lead-planner's word that the host is free.

## Durable state, lifecycle and clocks
No simulation state.

## Problem
N/A: a version move, not a defect.

## Approach
Pin the four tools, lock narrowly, and prove that no gate gets worse.

## Revert Path
Revert the PR. The previous pins come back with their unchanged baselines.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
