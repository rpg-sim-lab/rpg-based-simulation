---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-OWNER-INDEX-GENERATED-READ-MODEL
phase: open
date: 2026-12-20
tags: [process-improvement, delivery]
---

# TCK-20261220-OWNER-INDEX-GENERATED-READ-MODEL

## Title
The owner has no single place to see what waits on them: a generated owner index from epic tickets, PRs, labels and queue/seat state

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
W7 of the process-optimization epic (TCK-20261219-SEAT-COMMUNICATION-EPIC), owner #1093 7884215864; proposal copy /mnt/data2/owner_control_plane_proposal_2026-12-20.md; lead review: accept, small, lane B, off the critical path. Filed by agent-working-planner-u24.

## Scope
1. One generator `tools/agent_orchestration/owner_index.py` writing `agent-working/lead/owner_index.md` (read model only, regenerated, never hand-edited). Sections: active epics (their `## Epic Status` and `## Owner Decisions Pending` blocks, quoted with the ticket path and the block's "Updated" timestamp); open PRs waiting on an owner merge (gh, with head sha and CI verdict from pr_status); issues labelled `owner-decision` (open); host queue head (v5 ledger now, C3 later); seat status (C2 seat_status when it lands, else UNAVAILABLE).
2. Every line carries a link (path, PR/issue URL) and a timestamp; a line older than 24h is marked STALE; a missing or unreadable source prints UNAVAILABLE for that section, never fails the run.
3. Epic block convention: `## Epic Status` (first line "Updated <ISO time> by <role>") and `## Owner Decisions Pending`, placed after `## Status` (that field keeps its single value). The convention is documented in docs/agent-monitoring/ (this domain), not in delivery_process.md (the ubuntu planner's file); the ubuntu planner gets an fyi via the lead.
4. `owner-decision` label + issue convention (one small issue per pending ask: decision, recommendation, alternatives, deferral cost, evidence, needed-by; the answer goes on #1093 and the issue closes citing that comment id). OWNER ITEM: label creation and the convention text go in the owner bundle via the lead; the generator reads the label whether or not it exists yet.

## Out of Scope
A database, agent, message bus or UI; any change to #1093 as the decision log; RPG work.

## Acceptance Criteria
1. Generator output from a fixture repo state matches a golden file (epics, PRs, labels, queue, seats incl. STALE and UNAVAILABLE cases).
2. A real run on main lists the process epic with its blocks and the open owner-merge PRs.
3. Read-only: no writes except owner_index.md; gh/queue failures degrade to UNAVAILABLE (fail-open, exit 0).
4. Runtime under 30 s; no src import (runs outside the host queue under the owner's 7884061139 allowlist once B5 lands).
5. (owner #1093 7884338970) Global owner entry point across ALL domains and active epics (every epic ticket in todos/ and inprogress/, both hosts' tickets in the repo), with sections: overall status, pending owner decisions, blockers, stale items, recent changes (merges and #1093 decisions in the last 24h), links.
6. Header shows the generation time and per-source freshness (source read time / last update); STALE after 24h stays.
7. Read model only: nothing is written back into tickets or epic docs, and no status is restated. Each line quotes or links its authoritative source (ticket, PR, #1093 comment, ledger).
8. An epic may carry an optional `Epic doc: <url>` line in its `## Epic Status` block; the index links it (e.g. the process epic's doc claude.ai/artifact/BkkV36kd3QPgWPA4serYRf). Epic docs are not generated or edited by this tool.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS (C2), TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT (C3)

## Related Docs
docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent_orchestration/, tools/delivery/pr_status.py, agent-working/lead/, tests/tools/

## Assumptions / Open Questions
Who runs the generator and when (on demand by the lead/owner, or at each epic-ticket commit) is decided at build; v0 is on demand.

## Durable state, lifecycle and clocks
owner_index.md is a generated view; regenerated on demand; STALE threshold 24h is a parameter.

## Problem
Owner asks and their state are spread over #1093, the lead's notes, epic tickets and PRs; the owner reads relay messages to find what waits on them.

## Approach
Generate one index from the sources that already exist.

## Revert Path
Revert the PR; delete owner_index.md.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
