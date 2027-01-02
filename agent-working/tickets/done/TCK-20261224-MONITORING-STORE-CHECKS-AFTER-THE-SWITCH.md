---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH
phase: done
date: 2026-12-24
tags: [process-improvement, agent-monitoring]
---

# TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH

## Title
After the store switch, each host shows real rows in the store and a week close that exports them

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R0

## Estimate
files 3; src 0; layers 1

## Request Summary
Criterion 5 of TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY, moved here on 2026-12-24 by agent-working-planner-u24. It can only be checked after the switch PR is merged and a week has closed, so that PR cannot meet it. The epic TCK-20261219-SEAT-COMMUNICATION-EPIC does not close before this ticket.

## Scope
1. On u24 and on ubuntu, after each host's session trees have the merged switch: one real session's rows are in the store's `only/` folder.
2. On each host, none of the moved kinds appears as a new row in git from a tree that has the switch.
3. The next week close (W52, from 2026-12-28) exports the store rows. It runs only from a tree with the switch, after a search for stray rows.
4. If any of these fails, stop and report to the lead with the revert steps of the switch ticket.

## Out of Scope
Any change to the store code; the rows on local u24 branches (TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51).

## Acceptance Criteria
1. For each host the ticket names the session, the time, the kinds and the row counts read from `only/`.
2. For each host, a count of new git rows of each moved kind after the switch: zero from trees that have it. Rows from trees that do not have it yet are listed with their tree.
3. The W52 close commit is cited, and its row count per kind equals the store's count before the close.
4. The ubuntu results are confirmed by agent-working-planner.

## Related Tickets
TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY, TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
agent-working/agent-monitoring/data/

## Assumptions / Open Questions
Owner: agent-working-planner-u24 (agreed with agent-working-planner, 2026-12-24). agent-working-planner reads the ubuntu store again from 2026-12-28, before the W52 close, and sends the counts per kind and any new git rows.

A running session uses the switch only once its tree has merged main.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The switch is proven by tests and by the parallel run, but not yet by real sessions that write only to the store.

## Approach
Read the store and git on both hosts after the merge, then do the first week close from the store.

## Revert Path
The revert steps in the switch ticket; this ticket changes no code.

## Implementation Notes
- Switch merged as 48bcada27, 2026-12-24T12:07:45Z (#1309).
- u24, read 12:08Z, criteria 1 and 2: MET so far for `tools` only. `only/2026-W52/tools.jsonl` holds 10 rows, first 12:08:03Z: 5 of session 7909cfb6-afa8-4e54-a843-352dfff357da (agent-working-planner-u24, tree has the switch since 12:08:09Z) and 5 of session 526b3f30-9091-47f9-90d0-cecd2e07a4d4 (in the main checkout, switch since 12:08:10Z). New git rows of any moved kind after those times: 0 in both trees. The other six moved kinds had no row yet; read again before the W52 close. All other session trees still wrote both sides at that time.
- Rows from before the switch that no commit holds, in the u24 main checkout: 2,014 `main.tools` rows of W52, 2,289 of W51 (a file git does not track), and 68 of the other kinds. `week_close.py` run from a worktree reads these files and appends what the weekly files lack. Carrier: agent-working-implementer-u24, W51 by a re-close in the next bundled PR, W52 with its close. Until both are merged nobody restores, cleans or stashes these files.
- u24, second reading 12:10Z: `context_over` (1 row, session 7909cfb6) and `manual_actions` (1 row, session 1ce2ec5b) are in `only/` too; 0 new git rows in trees with the switch. Four kinds still open.
- Correction, 13:50Z: the 2,289 W51 rows above were already on main. Each equals a row of the committed W51 `tools.jsonl`; only the file `main.tools.jsonl` is not tracked. The W51 re-close (#1315) swept 0 rows. The W52 rows are unchanged by this.
- Ubuntu, reported by agent-working-planner, read 12:13Z: `tools` only, 17 rows in `only/2026-W52/`, first 12:08:38Z: 13 of session 99d961a5 (tree rpg-ubuntu-2) and 4 of session 2cf7f201 (main checkout, seat not identified). New git rows since each tree got the switch: 0 in both, over about 4 minutes. The other six kinds are open; 18 trees there do not have the switch yet.
- u24, read 2026-12-29, criterion 3: W52 close commit 058eb8ffa (#1466). For all seven moved kinds the rows in `only/2026-W52/` and the rows in the u24 export of that commit are the same, row by row: `tools` 30,560, `precompact` 391, `governing_edits` 49, `role_boundary` 33, `context_over` 11, `manual_actions` 10, `reset_boundary` 10 (31,064 together). This compares after the close; the store had no W52 row beyond the export.
- u24, read 2026-12-29, criterion 2: two session trees did not have the switch and still wrote git rows, W53 included: `testing-planner` and `rpg-designer`. Their W52 rows of the moved kinds are all in the weekly files on main. testing-planner reported on 12-29 that its tree now has main; `rpg-designer` is idle and still without it.
- WAITING FOR THE UBUNTU HOST, 2026-12-29: that host has been off since 12-27 with no return date. Criteria 1, 2 and 4 need its answers: the store's counts per kind for W52, one session id with its time, and any git rows written after a tree got the switch. The questions are with lead-planner-u24. The ubuntu export in 058eb8ffa holds `tools` 12,956, `precompact` 195, `governing_edits` 30, `role_boundary` 17, `context_over` 15, `manual_actions` 9, `reset_boundary` 7, to compare with. The ticket and the epic stay open until then.
- Ubuntu, reported by its lead through lead-planner-u24 on 2027-01-01 (not read by me), question (a): `only/2026-W52/` holds tools 12,981, precompact 195, governing_edits 30, role_boundary 17, context_over 15, manual_actions 9, reset_boundary 7. Equal to the ubuntu export in 058eb8ffa except tools: 25 rows more, by its account written after the export of 2026-12-27 23:02 +07 and not in git.
- Decision: the 25 rows ride with the ubuntu W53 close as a re-close of W52; no export of their own. The store folder stays until then.
- Ubuntu, (b), read by lead-planner on 2027-01-02: session f06a3fef-c507-4a4c-b501-441b721cff7c, store week 2026-W53, first row 2027-01-02T06:01:57Z; tools 195, precompact 4, role_boundary 1, context_over 1, still growing. The W53 store held 36 sessions and no unreadable line.
- Ubuntu, (c), read by lead-planner on 2027-01-02: no row of the seven kinds from a tree that had the switch. W53: none in the data folders of 29 worktrees. W52: 86 rows of ubuntu sessions after the switch commit, all from trees without it at that time: rpg-ubuntu 33, codebase-planner 11, rpg-ubuntu-3 11, agent-working-planner 10, rpg-ubuntu-2 7, platform-planner 7, codebase 4, main checkout 3.
- Not judged there: 3,105 rows of sessions without a transcript on ubuntu, probably from u24, where the reading of 2026-12-29 named the two trees without the switch; and 15 `governing_edits` rows that carry no session id.
- Limit: a tree set back to a commit before the switch writes the old way again (seen once, rpg-ubuntu-3 on 2026-12-25, during a measurement). Eight ubuntu worktrees still lack the switch: agent-working, agent-working-designer, architecture, perf, perf-planner, testing, testing-planner, rpg-ubuntu-wolf-starve-read. A seat that starts there updates its tree first; a week close still folds such rows.
- Criterion 4 names agent-working-planner for the ubuntu results. That seat is closed; lead-planner read them in its place.

## Test Summary
Readings on both hosts, in the notes above; no code.

## Files Changed
this ticket

## Completion Summary
On both hosts real sessions write the seven moved kinds only to the host store once their tree has the switch, and the W52 close exported them (058eb8ffa). 25 ubuntu `tools` rows written after that export come with the ubuntu W53 close.
