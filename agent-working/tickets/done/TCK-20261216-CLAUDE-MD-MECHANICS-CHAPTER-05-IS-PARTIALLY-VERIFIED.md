---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-CLAUDE-MD-MECHANICS-CHAPTER-05-IS-PARTIALLY-VERIFIED
phase: done
date: 2026-12-16
tags: [process-improvement]
---

# TCK-20261216-CLAUDE-MD-MECHANICS-CHAPTER-05-IS-PARTIALLY-VERIFIED

## Title
CLAUDE.md says every Mechanics Bible chapter is Certified Level 1; chapter 05 is only Partially Verified

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 1; src 0; layers 0

## Request Summary
Owner decision #1093 7766804582 item 2 (2026-12-16): FIX the line, as a small hotfix on the agent-working track. Found by agent-working-implementer-u24 in the SEAT-START-CONTEXT plan (b9ea3b83f) and raised by agent-working-planner-u24. Filed by agent-working-planner-u24.

CLAUDE.md, "Mechanics Bible — docs/mechanics/" (line 281 on main 01bf25d67): "All chapters are Certified Level 1 (Authoritative). Every formula is verified for bit-identical parity with source code."

docs/mechanics/README.md:88 ("Compliance Status"): chapters 01–04, 06 and 07 are Certified Level 1 (Authoritative); chapter 05 is Partially Verified, with 2 numeric constants unverified against source (resource respawn interval, trauma delta per death).

## Scope
Replace the two sentences with this text (owner-approved meaning; the lead byte-checks the final text before the PR):

> Chapters 01–04, 06 and 07 are Certified Level 1 (Authoritative): every formula is verified for bit-identical parity with source code. Chapter 05 is Partially Verified: 2 numeric constants (resource respawn interval, trauma delta per death) are not yet verified against source (`docs/mechanics/README.md`, "Compliance Status").

## Out of Scope
Any other CLAUDE.md change (the SEAT-START-CONTEXT ticket's Part B carries those and rebases on this). Verifying the two constants.

## Acceptance Criteria
1. CLAUDE.md carries exactly the Scope text in place of the two sentences; nothing else in CLAUDE.md changes.
2. The lead byte-checks the PR's CLAUDE.md diff against the text sent to the owner before the PR is marked ready.
3. Any test that pins CLAUDE.md text (grep tests/ for "Certified Level 1") is updated or confirmed unaffected.

## Related Tickets
TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS. overlap scan: none duplicate.

## Related Docs
CLAUDE.md, docs/mechanics/README.md ("Compliance Status"), docs/mechanics/06_worldbuilding_foundation.md ("Compliance Status").

## Related Stored Artifacts
None.

## Related Code Areas
None (CLAUDE.md only).

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
CLAUDE.md overstates the Mechanics Bible: it calls chapter 05 certified when its own README says it is only partially verified.

## Approach
Reword the two sentences to match the README.

## Revert Path
Revert the one commit.

## Implementation Notes
Owner record read before the edit: #1093 7766804582 item 2 ("CLAUDE.md chapter-05 line: FIX it"). The Scope text replaces the two sentences verbatim.

## Test Summary
`git diff` of CLAUDE.md is the one line. No test under tests/ pins the old sentences (grep for "Certified Level 1").

## Files Changed
- CLAUDE.md

## Completion Summary
The two sentences now match docs/mechanics/README.md. The lead's byte check (AC2) happens on the PR before it is marked ready.
