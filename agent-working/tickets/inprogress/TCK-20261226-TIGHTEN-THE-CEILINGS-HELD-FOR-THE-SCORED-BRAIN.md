---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-TIGHTEN-THE-CEILINGS-HELD-FOR-THE-SCORED-BRAIN
phase: inprogress
date: 2026-12-26
tags: [testing]
---

# TCK-20261226-TIGHTEN-THE-CEILINGS-HELD-FOR-THE-SCORED-BRAIN

## Title
Tighten the code-health ceilings that were held back for the scored brain, and stop citing a paid-off raise ticket

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R3

## Estimate
files 2; src 0; layers 1

## Request Summary
#1399 kept main's ceilings for 302 rows in files the scored brain change was rewriting. That change is merged (#1394, main 19770e06f) and no src/ PR is open, so those ceilings can now come down to the code. Four other rows still cite TCK-20261117-PAY-DOWN-THE-STEP-4-KIND-IS-SPECIES-CEILING-RAISES, although each is already below the ceiling it had before the raise.

## Scope
1. On current origin/main, run `python3 -m codebase.health scan` and `tighten` at the uv.lock tool versions from a scratch venv (3G cap, CPUs 0-3). Commit only what `tighten` writes.
2. Hold a row at main's line only for a file that rpg-planner-ubuntu names as under unmerged work, or that an open src/ PR changes. Record the list, or that there was none.
3. Own commit: on the four rows that cite the STEP-4 ticket (`BossService.check_for_boss_spawn`, `BossService.check_for_lair_spawn`, `CompileProfileResolver.resolve`, `WorldCompiler.compile`), check the row against the pre-raise ceiling in that ticket. Where it is at or below, clear `retiring_ticket`. No ceiling changes in this commit. If `codebase.health` has no command for this field, edit the field only and say so.
4. Then close the STEP-4 ticket if every row it lists is at or below its pre-raise ceiling, is gone, or belongs to the NINE-LINE ticket it names. State the numbers. Say in it that its helper refactors (Scope 1 to 3) were not built. If a row fails this, leave the ticket open and tell codebase-planner.

## Out of Scope
- Raising any row; tool versions; re-keying; any change to src/, data/ or config/.
- The refactors of the STEP-4 ticket.

## Acceptance Criteria
- No row rises and none is added. In the tighten commit only `value` and `ceiling` change, plus rows removed as gone.
- A row is removed only after checking that its file and symbol are paid off, not renamed or moved.
- `python3 -m codebase.health check` is clean on the committed tree, run last.
- No row cites a closed ticket.

## Related Tickets
- TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES (the held list; method)
- TCK-20261117-PAY-DOWN-THE-STEP-4-KIND-IS-SPECIES-CEILING-RAISES
- TCK-20261117-PAY-DOWN-THE-NINE-LINE-CEILINGS-THE-OCCUPATION-FIELD-RAISED

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
None.

## Related Code Areas
- codebase/baselines/code_health_exceptions.jsonl

## Assumptions / Open Questions
- 2027-01-01, codebase-planner: still wanted. The four rows still cite the STEP-4 ticket on main 6055b3fda, and no tighten has run since. The ticket was written on 2026-12-26 and never reached main. Do it after TCK-20261019-D80B, which lowers `kernel.py`. The row count and the "no open src/ PR" in the Request Summary are from December: make the hold list new, and ask rpg-planner and rpg-planner-ubuntu.
- Scan, tighten and check are host load: one heavy job at a time, order agreed with rpg-planner-ubuntu, RPG first.

## Durable state, lifecycle and clocks
No simulation state. code_health_exceptions.jsonl is written by `codebase.health`, except the field edit named in Scope 3.

## Problem
Ceilings above the code let it grow back unseen, and a row that cites a paid-off ticket hides that the raise is settled.

## Approach
Re-run `tighten` on current main with an empty or near-empty hold list, then settle the four citations.

## Revert Path
Revert the commit; the earlier ceilings come back.

## Implementation Notes
**2027-01-02, the ceilings come down.** Main 5612b462e, tools as in uv.lock. 3396 rows before, 3313 after: 108 lowered (860 in sum), 83 removed, 118 held at main's line (82 would fall, 36 would go), 3087 unchanged. No row rose and none was added; in the lowered rows only `value` and `ceiling` differ. `tighten` wrote the file and `hold_rows.py` (stored artifacts) put main's line back for the held files and checked each of these claims.
The 119 rows whose violation is gone, held ones included: 96 are paid off with file and symbol in place; 13 belong to four files that #1526 deleted (`actions/harvest.py`, `actions/loot.py`, `systems/harvest_system.py`, `systems/world_systems/harvesting.py`); 10 name a symbol that no longer exists. None was moved with its debt: debt under a new name would show as a new blocking row, and `check` shows none (2 new rows and 1 worse, all report-only).
**2027-01-02, base and hold list.** Base at the start: main a70e81f1a; #1543 has merged since and is taken in. 133 files keep main's ceilings, because unmerged RPG work changes them or may (asked: rpg-planner, rpg-planner-ubuntu; open PR #1543); the list is `hold.txt` in the stored artifacts.

## Test Summary

## Files Changed

## Completion Summary
