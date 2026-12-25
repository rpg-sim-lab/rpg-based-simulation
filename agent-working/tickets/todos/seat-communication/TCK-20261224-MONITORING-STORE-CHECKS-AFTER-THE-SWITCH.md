---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH
phase: open
date: 2026-12-24
tags: [process-improvement, agent-monitoring]
---

# TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH

## Title
After the store switch, each host shows real rows in the store and a week close that exports them

## Status
OPEN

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

## Test Summary

## Files Changed

## Completion Summary
