---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-PURSUIT-NUMBERS-ARE-MISSED-AT-LOAD-AND-NOT-IN-THE-RUN
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-THE-PURSUIT-NUMBERS-ARE-MISSED-AT-LOAD-AND-NOT-IN-THE-RUN

## Title
A content folder without the pursuit numbers fails at load

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
The numbers of a held chase are an optional content family. A content folder without them loads, and the run then stops with an error at the first chase. No shipped folder lacks them, so this hits only a new or reduced content folder. The fallback catalog path of a worker also depends on the folder the program was started in.

## Scope
1. The family is required, so that the load names the missing file.
2. The fallback path comes from the content root and not from the folder the program was started in; the same for the sibling settings that use the same fallback.

## Out of Scope
The numbers themselves.

## Acceptance Criteria
- A content folder without the file fails at load with the file's name; test fixtures with reduced content carry it or state that they do not need it.
- The fallback works from another working folder.

## Related Tickets
- TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS (its item 5)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
the content repository; the pursuit settings

## Assumptions / Open Questions
- Low in effect; take it with the next change of the same files.
