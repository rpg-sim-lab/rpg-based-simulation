---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE
phase: done
date: 2026-12-13
tags: [process-improvement]
---

# TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE

## Title
Seat notes link one rules-in-force page and follow one template with a "reconciled against" line; a report-only check flags stale notes

## Status
DONE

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
D. (Ruling 2026-12-13: the SessionStart lines go in `tools/sessions/session_start_hook.py`, which is already wired and already injects the note; no new settings entry.) **Report-only check** in tools/sessions/ (the implementer picks the name).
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
2. The guide holds the template and the status words. The SessionStart lines name it, and CLAUDE.md points to it if the owner approves the text. No card line (ruling 2026-12-13; the owner declined a card budget raise, #1093 7673971988).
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
Built 2026-12-13 (untested until a host slot):
- `agent-working/lead/rules_in_force.md` is the lead's seed, copied byte for byte (sha256 ff8cf2f477e7e2e308d9a042905f850bcb61ec482e53168cfd037baa5fad7b1c): 38 rows. `seat_notes.py rules --fetch` passed: every id is a comment of its issue. Replaced by the lead's seed v2 (frontmatter, title, purpose note; same 38 rows), copied byte for byte: sha256 113e257972428996c1f0145d38a6f3c178917b491641ee026dc402af70327735; validate_frontmatter and `rules` pass. The lead keeps the file.
- The owner approved the reset-guide text below (#1093 7674030577). It is applied only after SEAT-CARDS has merged.
- AC3, live `seat_notes.py check` on this host's notes:

```
rpg-designer: the `Reconciled against:` line names no rules_in_force <sha|date>
rpg-planner: no `Reconciled against:` line
rpg-implementer: no `Reconciled against:` line
rpg-implementer-2: no `Reconciled against:` line
rpg-implementer-3: no `Reconciled against:` line
rpg-implementer-4: no `Reconciled against:` line
agent-working-implementer: no `Reconciled against:` line
testing-planner: no `Reconciled against:` line
testing-implementer: no `Reconciled against:` line
lead-planner-u24: no `Reconciled against:` line
architecture-planner-u24: no `Reconciled against:` line
architecture-implementer-u24: no `Reconciled against:` line
platform-planner-u24: no `Reconciled against:` line
platform-implementer-u24: no `Reconciled against:` line
agent-working-designer-u24: no `Reconciled against:` line
agent-working-planner-u24: no `Reconciled against:` line
agent-working-implementer-u24: no `Reconciled against:` line
```

Plan 7b7cf969a approved by agent-working-planner-u24 on 2026-12-13: part D in `session_start_hook.py`; no card line; the reset-guide edit is owner text (below); the lead is asked for the rules-page seed rows. The branch is on `origin/main`, not stacked.

### Owner text: `docs/guides/agent_session_reset_boundaries.md` (applied after #1119 merged, owner #1093 7674030577)
Based on the guide as it stands after SEAT-CARDS (branch `agent-working-seat-cards`). Replace everything from the heading
`## Handover note format` up to, not including, `## Reachability` with the block below. "After a card-changing merge" is
unchanged text; today it sits inside the template's code fence, and this moves it out.

````markdown
## Handover note format

One file per **role name**, not `cwd` — several sessions share the main checkout. The template and the status words are
in `docs/guidelines/session_roles/handover_notes.md`; write the note to it. Standing rules are not restated in a note:
`CLAUDE.md`, memory and `agent-working/lead/rules_in_force.md` hold them.

## After a card-changing merge

A role card changes in a running seat only at relaunch or `/clear`. After a merge that changes a card source, an
amended decision, or `registries/session_decisions.yaml`, lead runs `python3 -m tools.sessions.card_citation_check`,
and relaunches or clears the seats it names. The PR body already lists the cards (`docs/guides/delivery_process.md`,
"Decisions named on role cards"); the seat ids are in the check's output.
````

## Test Summary

- Static checks 2026-12-14: ruff clean on `seat_notes.py` and `test_seat_notes.py`, no new findings in the other edited files; frontmatter OK, `generate_registry.py --check` in sync, `mypy_gate` rc 0.
- Live: `seat_notes.py rules --fetch` found all 38 rule ids; `check` ran over the current notes.
- pytest: GitHub CI green on #1121 at 4d63edc6b: 22 success, 5 skipped; the later guide text and close get their own run. (owner, #1093 7678196033). Not run on the host.

## Files Changed
- tools/sessions/seat_notes.py (new), tools/sessions/session_start_hook.py
- agent-working/lead/rules_in_force.md (new, lead's rows), docs/guidelines/session_roles/handover_notes.md (new)
- tests/tools/test_seat_notes.py (new), tests/tools/test_session_resolve_and_hook.py
- docs/guides/agent_session_reset_boundaries.md (owner-approved text)

## Completion Summary

The lead's rules page is at `agent-working/lead/rules_in_force.md`; the template and status words are in `docs/guidelines/session_roles/handover_notes.md`, and the reset guide now points there with the owner-approved text. `seat_notes.py check` reports stale notes and SessionStart tells a seat to reread its note and the page on startup, clear and compact. The first CI run failed five cases in two new hook tests (wrong fixture use, and a resume case that resolved no role); fixed in 4d63edc6b. Seats move to the template at their next reset.
\n\nPlanner review of cc6dbce8e (no blockers) folded in: the `check` test reads its own root, superseded ids under Lessons and History are not flagged (with a test), and the template says which `rules_in_force` version to write.\n