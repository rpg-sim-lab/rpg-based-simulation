---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-NINE-CEILINGS-HELD-FOR-OPEN-RPG-PRS
phase: open
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-TIGHTEN-THE-NINE-CEILINGS-HELD-FOR-OPEN-RPG-PRS

## Title
Tighten the nine code-health ceilings held at main's values for open RPG PRs, now that those PRs have merged

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
#1326 (TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE) kept 9 rows at main's ceilings so that #1312, #1314, #1316, #1320 and #1322 would still pass. All five are merged (main d1641d699, lead-planner 2026-12-25). A ceiling above the code is the ratchet left loose, so `tighten` runs again on current main.

## Scope
1. On current main, run `python3 -m codebase.health scan` and `tighten` at the locked tool versions from a scratch venv (3G cap, CPUs 0-3). Commit only what `tighten` writes.
2. Before the push, check every open PR that touches `src/` against the new ceilings (scratch merge plus `check`), and keep main's row for any row such a PR would exceed (no raise). The PR body lists the PRs checked.

## Out of Scope
- Raising any row; tool versions; re-keying.

## Acceptance Criteria
- No row rises and none is added; only `value` and `ceiling` change, plus rows removed as gone.
- `python3 -m codebase.health check` is clean on the committed tree, run last.
- Each open `src/` PR checked merges with this head and passes `check`.

## Related Tickets
- TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
None.

## Related Code Areas
- codebase/baselines/code_health_exceptions.jsonl

## Assumptions / Open Questions
- The host slot comes from lead-planner (RPG first).

## Durable state, lifecycle and clocks
No simulation state. code_health_exceptions.jsonl is written only by `codebase.health`.

## Problem
Nine rows in codebase/baselines/code_health_exceptions.jsonl were kept above the measured code for five open RPG PRs. All five have merged, so those ceilings are slack.

## Approach
Re-run `tighten` on current main and check the open `src/` PRs against the result before the push.

## Revert Path
Revert the commit; the earlier ceilings come back.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
