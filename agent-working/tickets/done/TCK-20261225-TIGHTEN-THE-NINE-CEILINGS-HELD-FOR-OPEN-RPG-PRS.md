---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-NINE-CEILINGS-HELD-FOR-OPEN-RPG-PRS
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-TIGHTEN-THE-NINE-CEILINGS-HELD-FOR-OPEN-RPG-PRS

## Title
Tighten the nine code-health ceilings held at main's values for open RPG PRs, now that those PRs have merged

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R3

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
- 2026-12-25 on main d1641d699, scratch venv at the locked versions (complexipy 8.3.0, ruff 0.17.8, ast-grep-cli 0.51.4; jscpd 5.4.0), MemoryMax=3G, CPUs 0-3. `tighten` gave 31 lowered and 4 gone; the 4 files with gone rows still exist.
- 4 lowered rows in src/systems/strategic_systems/intelligence.py were put back to main's lines: they sit next to rows #1328 re-keys, and changing them made a text conflict with that open PR. Slack left there: module PLR1702 7 (6), class-length 1372 (1371), fused_strategic_pass complexipy 397 (382) and function-length 370 (369). The next tighten lowers them.
- Route corrected from R1 to R3 at close: `delivery_routes.yaml` lists codebase/baselines/ under `r3_prefixes`, so every baseline change is R3.

## Test Summary
- Rows 3447 -> 3443: 27 lowered, 4 removed, 0 added, 0 raised; only `value` and `ceiling` change. All 9 held rows are at their measured values.
- Fresh `codebase.health check`: OK, 0 blocking (4 report-only jscpd rows). tests/codebase not run locally: no code changed; CI runs it.
- Scratch merges with this head: #1333 dc247d78f, #1332 944903298, #1331 c0f331f72 and #1328 497ab879f pass `check` with no conflict. #1327 463acb896 fails on src/cli/entry.py _build_parser function-length 170 > 169; main's ceiling is already 169, so this ticket does not cause it. Its two docs/performance conflicts also exist against plain main.

## Files Changed
- codebase/baselines/code_health_exceptions.jsonl

## Completion Summary
The 9 ceilings held for merged RPG PRs are at their measured values, with 18 further rows lowered and 4 paid-off rows removed. No row rises. Four rows in intelligence.py wait for #1328.
