---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-CEILINGS-LEFT-SLACK-IN-INTELLIGENCE-PY-AND-THE-CLI-PARSER
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-TIGHTEN-THE-CEILINGS-LEFT-SLACK-IN-INTELLIGENCE-PY-AND-THE-CLI-PARSER

## Title
Tighten the code-health ceilings left slack in intelligence.py and the CLI parser, now that #1327 and #1328 have merged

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
#1336 left four rows in src/systems/strategic_systems/intelligence.py at main's ceilings so that #1328 would merge cleanly, and #1327 shortened `_build_parser` in src/cli/entry.py. Both are merged. A ceiling above the code is the ratchet left loose, so `tighten` runs again on current main and lowers these and any other slack row.

## Scope
1. On current main, run `python3 -m codebase.health scan` and `tighten` at the uv.lock tool versions from a scratch venv (3G cap, CPUs 0-3). Commit only what `tighten` writes.
2. Put back main's line, byte for byte, for every row in the files under open RPG work (asked by rpg-planner-ubuntu): src/engine/economy.py, src/engine/apply_plan.py, src/engine/carcass.py, src/core/conservation.py, src/core/inventory.py, src/core/updates.py, src/core/update_models/inventory.py, src/observability/cause_record.py.
3. Before the push, check every open PR that touches `src/` against the new ceilings (scratch merge plus `check`), and put back main's line for any row such a PR would exceed or conflict with. The PR body lists the PRs checked and the rows held.

## Out of Scope
- Raising any row; tool versions; re-keying; any change to src/, data/ or config/.

## Acceptance Criteria
- No row rises and none is added; only `value` and `ceiling` change, plus rows removed as gone.
- A row is removed only after checking that its file and symbol are really paid off, not renamed or moved.
- `python3 -m codebase.health check` is clean on the committed tree, run last.
- Each open `src/` PR checked merges with this head as cleanly as with main, and shows no `check` failure that main's ceilings do not already cause.

## Related Tickets
- TCK-20261225-TIGHTEN-THE-NINE-CEILINGS-HELD-FOR-OPEN-RPG-PRS

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261225-TIGHTEN-THE-CEILINGS-LEFT-SLACK-IN-INTELLIGENCE-PY-AND-THE-CLI-PARSER/`

## Related Code Areas
- codebase/baselines/code_health_exceptions.jsonl

## Assumptions / Open Questions
- The host slot comes from lead-planner (RPG first).

## Durable state, lifecycle and clocks
No simulation state. code_health_exceptions.jsonl is written only by `codebase.health`.

## Problem
N/A: a baseline slack chore, no code defect. Rows in codebase/baselines/code_health_exceptions.jsonl sit above the measured code after #1327, #1328 and later merges.

## Approach
Re-run `tighten` on current main, keep main's rows for files under open RPG work, and check the open `src/` PRs against the result before the push. The method and its traps are in the Implementation Notes of the related ticket.

## Revert Path
Revert the commit; the earlier ceilings come back.

## Implementation Notes
Held rows are all in `src/core/inventory.py` (7); the other seven held files had no slack. #1353 conflicts with main and with this head alike, on one ticket file only.

## Test Summary
`codebase.health check` on the committed tree: OK. The 2 new and 2 worse findings are report-only duplicate blocks; the 1 improved and 6 gone rows are the held ones. Scratch merges of #1359, #1358 (79017aa39), #1357, #1356, #1353 and #1352 pass `check`. Tools: complexipy 8.3.0, ruff 0.17.8, ast-grep-cli 0.51.4. No pytest run: no code changed.

## Files Changed
`codebase/baselines/code_health_exceptions.jsonl`

## Completion Summary
19 rows lowered, 3 removed, none raised or added.
