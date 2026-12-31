---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-OWNER-LOG-MOVES-TO-THE-PRIVATE-REPOSITORY
phase: done
date: 2026-12-31
tags: [ai, governance]
---

# TCK-20261231-THE-OWNER-LOG-MOVES-TO-THE-PRIVATE-REPOSITORY

## Title
The owner log moves to the private repository

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 12; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8248514558, relayed by lead-planner-u24 on 2026-12-31: new owner decisions go to a private issue, now. #1093 is closed and stays readable.

## Scope
The pages that tell a seat where to log and how to cite (rules pages, cross-session messages, delivery process, handover note template, lead board), and the tools that read or print such a citation. The rule rows for the fresh reviewer (#1093 8248399543) ride along.

## Out of Scope
Old citations: they stay as they are. The daily world report (testing-planner). The citation form for a milestone baseline in the RPG gate (testing-planner's file; it does not accept #1093 either). The approval field of the closure record, `<issue>#<comment id>`: no close has used it.

## Acceptance Criteria
1. The rules pages may carry the id `rpg-private#2 <comment id>` as a row, as a replacement and in the list of replaced rules; an unknown repository name is an error.
2. `seat_notes.py rules --fetch` looks for the comment in the repository its id names.
3. A grant whose source is the new form still lets a planner end a worker.
4. No page tells a seat to log on #1093.
5. The rule that public files carry only the citation has one home, and the push check names it.

## Related Tickets
TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE

## Related Docs
docs/guides/cross_session_messages.md, docs/guides/delivery_process.md, docs/guidelines/session_roles/handover_notes.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/seat_notes.py, tools/delivery/merge_ready.py

## Assumptions / Open Questions
The seat cards say "the approvals issue" without a number, so they do not change.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Seats were told to log on #1093, which is closed, and the rules page checker refused the id of the new log.

## Approach
The checker accepts one more repository name in front of an id; everything else is wording. The privacy rule is written once, under "Acting on a user approval" in the cross-session guide, and the push check points to it.

## Revert Path
Revert the commit. Rows that cite the new log must then be removed from the rules pages.

## Implementation Notes
Every tool that matches an issue citation was read: only the rules page checker and the text of the merge check needed a change. The check before a worker is ended already matches the new form; its test now uses it.

## Test Summary
Light run of the five related files in tests/tools (rules page checker, compaction rules, merge check, worker end, standing instructions): one new test failed because its made-up ids matched a date in the sample note; with longer ids the file passes (31), and the other four passed.

## Files Changed
agent-working/lead/rules_in_force.md, rules_in_force_game.md and board.md; docs/guides/cross_session_messages.md, docs/guides/delivery_process.md, docs/guidelines/session_roles/handover_notes.md; tools/sessions/seat_notes.py, tools/delivery/merge_ready.py; tests/tools/test_seat_notes.py, test_delivery_merge_ready.py, test_session_headless_end.py

## Completion Summary
Seats log owner decisions in the private repository and cite them as rpg-private#2; the tools accept the form.
