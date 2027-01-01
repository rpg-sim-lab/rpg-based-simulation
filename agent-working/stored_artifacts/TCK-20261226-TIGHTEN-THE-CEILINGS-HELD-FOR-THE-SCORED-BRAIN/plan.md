---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-TIGHTEN-THE-CEILINGS-HELD-FOR-THE-SCORED-BRAIN
artifact_type: plan
date: 2027-01-01
tags: [testing]
---

# Plan

For a background worker, one run per step. It starts after TCK-20261019-D80B is merged, from the then current origin/main. No file under `src/` changes, so no design-fit review is needed.

## Step 0: codebase-planner, before any worker
1. Ask rpg-planner and rpg-planner-ubuntu which files are under unmerged work, and list the open PRs that change `src/`.
2. Write the hold list (exact paths, or "none") and the base sha into the ticket.
3. Agree the host time with rpg-planner-ubuntu.
4. Run `python3 -m codebase.health scan --out <folder>` on that sha and write the folder into the rulings. If the worker may not run `tighten`, run it here too and hand over step 2 only.

## Step 1: the ceilings come down (one commit)
1. `python3 -m codebase.health tighten --from <folder>`. It names the rows whose violation is gone.
2. For each such row, check that the file and the symbol still exist (paid off) or that the code was deleted. A renamed or moved one is a finding: stop and report.
3. Run it again with `--yes`.
4. Put main's line back, byte for byte, for every row of a held file.
5. Compare with main's file, row by row: none added, none higher, only `value` and `ceiling` changed. Write the counts (lowered, removed, held) into the ticket.
6. `python3 -m codebase.health check`, then commit.

## Step 2: the four rows that cite a paid-off ticket (one commit, can be the same run)
The raise ticket is TCK-20261117-PAY-DOWN-THE-STEP-4-KIND-IS-SPECIES-CEILING-RAISES. Ceilings on main 6055b3fda against the ceiling before the raise:

| Row | Before the raise | Now |
|---|---|---|
| `BossService.check_for_boss_spawn`, function-length | 135 | 111 |
| `BossService.check_for_lair_spawn`, function-length | 97 | 86 |
| `CompileProfileResolver.resolve`, function-length | 154 | 144 |
| `WorldCompiler.compile`, cognitive-complexity | 142 | 132 |

1. Set `retiring_ticket` to null on these four rows and change nothing else in them. `codebase.health` has no command for this field, so edit it in the file.
2. Check the other rows that the raise ticket lists: each is at or below its ceiling from before the raise, is gone, or belongs to the NINE-LINE ticket. Write the numbers into the raise ticket.
3. If all hold, close the raise ticket and say in it that its helper refactors were not built. If one does not, leave it open and report.
4. `python3 -m codebase.health check` last, then commit.

## Not the worker's
Push, PR, the recheck of the open `src/` PRs before the push, and every wide test run.
