---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS
phase: done
date: 2026-11-20
tags: [testing]
---

# TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS

## Title
`codebase.health move` re-keys a symbol whose name changed, and moves the rows whose findings moved when only some of a file's rows did

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
The split TCK-20261117-SPLIT-INTELLIGENCE-PY-BELOW-ITS-LINE-CEILINGS (Group 1, u24 lane C) moved `StrategicIntelligenceSystem.infer_blockers` / `resolve_blockers` out of `src/systems/strategic_systems/intelligence.py` as module functions `infer_blockers` / `resolve_blockers` in a new `blocker_lifecycle.py`. `python3 -m codebase.health move` (TCK-20261112-CODE-HEALTH-NAMES-AND-REKEYS-MOVED-ROWS) refused twice. First, the symbol name changed, and `move` re-keys `file` only. Second, only some of intelligence.py's rows moved, and `--symbol` requires every row of a symbol to have moved. Lane C re-keyed the rows by hand through the registry API with a one-off script. codebase-planner OK'd that through lead-planner on 2026-11-20, on conditions: `check` clean at the new keys, a mechanical multiset check for mypy/pyrefly, and the script kept out of codebase/ and tools/. Every future split that also renames, or moves part of a file, would need the same hand path.

**Dispatch 2026-12-24 (codebase-planner):** opened by the owner decision #1093 8004243369, as relayed by lead-planner. It goes to codebase-implementer and lands in PR 1 of the code-health batch, with TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP and the #1201 tool pins. Until lead-planner says the host is free, run only single test files from tests/codebase/, one at a time, and stop if less than 3 GB is available. The `make code-health` criterion runs after that.

## Scope
1. `move OLD_FILE NEW_FILE --symbol S --as NEW_S`: re-keys the rows of `S` in OLD_FILE to `(NEW_FILE, NEW_S)`. `NEW_S` may equal `S`, and NEW_FILE may equal OLD_FILE, for a pure rename in place. Value, ceiling, added_date, reviewed and retiring_ticket are kept byte-identical. Same refusals as today: the moved finding is above its ceiling, the new key already has a row, the old key still has a finding, or the new key has none.
2. Partial row sets: without `--symbol`, `move` re-keys every row of OLD_FILE whose old key has no current finding and whose new key has one, and lists the rows it left in place with the reason ("still found at old key"). It no longer refuses because some rows did not move. With `--symbol`, the current rule stays (every row of that symbol must have moved).
3. The "likely move" pairing in `check` (ratchet.py) also proposes a rename pair when one gone row and one new finding share file-pair, tool and rule and differ only in the symbol's last dotted component or its class prefix. It is marked "rename?" and never picked automatically when ambiguous.
4. Docs: `__main__.py` usage text, and the code-health section of `docs/guidelines/python_code_standard.md`, if it describes `move`.

## Out of Scope
- mypy_baseline.txt and pyrefly_baseline.json re-keys. These stay manual, checked by comparing the (message, code) multisets with path, line and column stripped.
- Any change to what `check` blocks, or to `tighten` / `seed`.
- Re-keying the intelligence rows again: lane C's re-key is the record.

## Acceptance Criteria
- `move --symbol S --as NEW_S` re-keys a renamed symbol's rows with only `file`/`symbol` changed. All other fields are byte-identical, and a test covers it.
- `move` without `--symbol` on a partially moved file re-keys the moved rows, reports the unmoved ones, and exits 0. A test covers it.
- Every existing refusal still refuses (the existing tests stay green), plus a new refusal when `--as` names a symbol with no current finding at NEW_FILE.
- No row's value or ceiling ever goes up, which a property-style test asserts over the refusal matrix.
- tests/codebase/ passes, and `make code-health` is clean.

## Related Tickets
- TCK-20261112-CODE-HEALTH-NAMES-AND-REKEYS-MOVED-ROWS (introduced `move`)
- TCK-20261117-SPLIT-INTELLIGENCE-PY-BELOW-ITS-LINE-CEILINGS (the split that hit both gaps)

## Related Docs
- docs/guidelines/python_code_standard.md
- docs/plans/codebase_health/python_code_craft_roadmap.md

## Related Stored Artifacts
- TCK-20261117-SPLIT-INTELLIGENCE-PY-BELOW-ITS-LINE-CEILINGS stored artifacts: rekey.py (sha 84f0e125cc39a0b0), baseline_row_diff.txt (sha 416b1212d0c94fb8), on u24 until that PR lands

## Related Code Areas
- codebase/health/registry.py (`move_rows`, `_move_problem`)
- codebase/health/ratchet.py (`LikelyMove`, pairing)
- codebase/health/__main__.py
- tests/codebase/

## Assumptions / Open Questions
- Whether rename pairing in `check` (scope 3) earns its complexity: drop it if the heuristic needs more than the two shapes named. `--as` alone still covers the need.

## Durable state, lifecycle and clocks
No simulation state. The only durable file is codebase/baselines/code_health_exceptions.jsonl, written by registry.py alone. This ticket adds no second writer.

## Problem
`move` re-keyed `file` only and, with `--symbol`, needed every row of the symbol to move. A split that also renamed (intelligence.py -> blocker_lifecycle.py) had to be re-keyed by hand with a one-off script.

## Approach
`move --symbol S --as NEW_S` re-keys `(file, symbol)` and nothing else. Without `--symbol`, `move` moves what moved and lists what it left, with the reason. `check` names "rename?" pairs. A refusal-matrix test proves that no value or ceiling rises.

## Revert Path
Revert the commit. The registry file format is unchanged, so no data migration is needed either way.

## Implementation Notes
- `registry.move_rows(rows, findings, MoveRequest(old_file, new_file, symbol, new_symbol))` returns `MoveResult(rows, moved, left)`. A request object replaces the positional arguments because six arguments break PLR0913. The target key is `(new_file, new_symbol or symbol, tool, rule)`; `replace(row, file=..., symbol=...)` keeps every other field.
- Without `--symbol`, a row that did not move goes to `left` with "still found at old key" or "no finding at new key"; the "new key already has a row" and ceiling refusals still refuse the whole command. `--as` without `--symbol`, and a same-file same-name request, are refused.
- `ratchet.likely_moves` pairs a gone row with a new finding of the same tool and rule, at or under its ceiling, when the symbol is equal in another file (a move, as before) or `is_rename_pair` holds: the same non-empty prefix with a different last component, or the same last component with a different (or added or dropped) class prefix. Two bare names are never paired. Ambiguity counts both kinds together. A rename pair prints `S -> NEW_S (rename?)` and a `--as` command. Scope 3 needed only those two shapes, so it stays.

## Test Summary
- tests/codebase/test_code_health_move.py: 146 passed. New: rename pairing (7 shapes, in place, ceiling and rule guards, ambiguity, report and summary text); `--as` re-key with field-identity, in place, and refusals (no finding at the new name, no `--symbol`, same key, old key still found, target row exists, over the ceiling); a partial set with left-row reasons; a 96-case refusal matrix asserting that the (tool, rule, value, ceiling, added_date, reviewed, retiring_ticket) multiset is unchanged and no moved value is over its ceiling, plus a guard that the matrix holds 8 real moves; CLI end to end for `--as`, the partial move (exit 0) and `--as` without `--symbol` (exit 2, nothing written).
- Full tests/codebase at c0b212109: 673 passed, 3m29s, under a 3 GB memory cap, after lead-planner's host-free GO relayed by codebase-planner on 2026-12-24.
- `python3 -m codebase.health check` (what `make code-health` runs) at main's tool pins: OK, 0 blocking. 2 new and 2 worse, all jscpd report-only and already on main. ruff is clean on codebase/, and mypy is clean on the three changed modules.

## Files Changed
- codebase/health/registry.py: `MoveRequest`, `MoveResult`, `move_rows` with `new_symbol` and the `left` reasons, `_apply_moves`, `_move_problem` keyed on the target.
- codebase/health/ratchet.py: `is_rename_pair`, `_candidate`, `LikelyMove.rename`, the `--as` command, "rename?" in the report and the summary.
- codebase/health/__main__.py: the `--as` flag, the usage text, and the moved and left lines.
- docs/guidelines/python_code_standard.md: section 2, one paragraph on `move`.
- tests/codebase/test_code_health_move.py.

## Completion Summary
All acceptance criteria are met. Scope 3 (rename pairing) needed only the two named shapes, so it stays. mypy and pyrefly baseline re-keys stay manual, as scoped. Closed by hand (hand-orchestrated), in PR 1 of the code-health batch.
