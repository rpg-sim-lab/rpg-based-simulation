---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE
phase: open
date: 2026-12-13
tags: [process-improvement]
---

# TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE

## Title
Seat notes link one rules-in-force page and follow one template with a "reconciled against" line; a report-only check flags stale notes

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 6; src 0; layers 0

## Request Summary
Owner decision #1093 7666614212 (2026-12-13, items 1-2): "yes, but plan for the official approach, maybe a ticket not just asking a few messages". The spec is lead-planner-u24's `.claude/handover/drafts/lead-seat-notes-ticket/spec_v1.md` (sha256 0cfafd1bdeada0d6b5ea39bd5def9c1a1739190a48a34a0c21a4945a8b1fd1dd), and this ticket carries it in substance. Items 3-4 of the decision (the rpg-designer rewrite now, host-queue crash recovery) are rpg-planner's.

Order (agent-working-planner-u24): after SEAT-CARDS (both concern what a seat does at reset), before MERGE-READINESS. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
A. **Rules-in-force page:** `agent-working/lead/rules_in_force.md`, tracked, owned and maintained by lead-planner-u24.
   - Each row: comment id (#1093/#1045/#715), a one-line rule, date, and status (IN FORCE, or SUPERSEDED BY <id>).
   - The implementer builds the file shape and its format check. The lead supplies or approves the seed rows, which come from #1093 and the 12-10 rule changes.
B. **Handover template** in a tracked guide (handover notes themselves stay git-ignored). Its sections:
   - a header: seat; updated; "Reconciled against: main <sha>, rules_in_force <date or sha>, newest #1093 id read";
   - NOW: per item, owner, state, blocker and next action;
   - NEXT;
   - seat-specific rules, plus a link to A;
   - lessons;
   - a pointer to the history archive;
   - this fixed line: "After any auto-compaction or reset, reread this note and rules_in_force.md before the next step." (Lead 12-13, inside current scope: auto-compaction summaries drop exact ids and carry superseded rules forward, so a compacted seat behaves like a cleanly reset one.)
C. **Status words**, defined once in that guide:
   - decision: proposed / owner-approved / rejected / superseded;
   - work: not started / in progress / done-unverified / verified;
   - message: sent / received.
   "Received" never means approved.
D. **Report-only check** in tools/sessions/ (the implementer picks the name).
   - It flags a note that has no "Reconciled against" line, or is older than the newest change to rules_in_force.md, or cites a rule id marked SUPERSEDED.
   - It prints per seat and exits 0.
   - It may share the entry point of TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING.
   - It has a SessionStart entry point that fires on the sources startup, clear and compact. It prints the seat's handover note path and the rules_in_force.md path with "reread both before your next step", then the stale-note report. (Owner yes relayed by the lead 12-13; #1093 comment id to be cited once logged. Why: a compacted seat runs from its summary and never opens its note, so the template line in B is only the backup.)
   - The settings.json hook wiring stays an owner ask: when the script is ready, the exact hook block goes to lead-planner-u24.
E. **Rollout:** each seat rewrites its note to the template at its next reset, the lead's own note included.
   - The seat cards get a pointer. If the SEAT-CARDS ticket is still open, it rides there; otherwise it goes here.
   - Any CLAUDE.md line is owner text via lead-planner-u24.

## Out of Scope
- A folder restructure, per-item YAML records, message envelopes, a separate event store.
- The rpg-designer interim rewrite, and host-queue crash recovery (rpg-planner).

## Acceptance Criteria
1. rules_in_force.md exists. Every row cites a fetchable comment id, and every superseded row names its replacement. The format check passes.
2. The guide holds the template and the status words. The cards point to it, and CLAUDE.md points to it if the owner approves the text.
3. The check runs over the current `.claude/handover/*.md`. Before its rewrite it flags rpg-designer.md; after the rewrite it does not (or a fixture copy shows both).
4. Tests for the check, using fixtures: a missing line, an old note, and a superseded id.
5. RPG keeps the host first: any pytest waits for rpg-planner's slot.

## Related Tickets
- TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS
- TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
- TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (handover header and cap; cite it, don't duplicate)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
None.

## Related Code Areas
- tools/sessions/ (session_start_hook.py, card.py)
- docs/guidelines/session_roles/functions/*.md

## Assumptions / Open Questions
- Where the guide lives: a new section of docs/guides/agent_session_reset_boundaries.md, or its own guide. The plan decides; the reset guide is read at every reset, so it must stay short.

## Durable state, lifecycle and clocks
N/A: agent process tooling only.

## Problem
Seats copy owner rules into their notes and the copies drift: rpg-designer's note still follows rules superseded on 12-10. Status words are used loosely, and an ACK has been read as an approval.

## Approach
One lead-owned rules page, one note template with a reconciled-against line, defined status words, and a report-only stale-note check; rollout at each seat's next reset.

## Revert Path
Revert the PR; notes go back to free form.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
