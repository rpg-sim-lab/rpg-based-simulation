---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NO-BUILD-CLOSE-THAT-CHANGED-TOOLS-PASSES-BOTH-CLOSE-CHECKS
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-NO-BUILD-CLOSE-THAT-CHANGED-TOOLS-PASSES-BOTH-CLOSE-CHECKS

## Title
A no-build close of a ticket that changed tools/ passes both close checks

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Found by agent-working-planner-u24 when reviewing #1393 (comment 8067978023). A ticket closed with `## Disposition` says that nothing was built. The done-checker verified that for `src/` only. Until #1393 the close command caught the other folders by accident, for standard tickets.

## Scope
1. The done-checker refuses a no-build close when the ticket changed src, tools, tests, frontend, data, config or .github.
2. The rule in the delivery guide says the same.
3. The two wording corrections of the same review, in TCK-20261116-SDLC-CODEX-TRACK-MARKED-LEGACY and TCK-20261116-SDLC-WORK-CLOSE-CLI.

## Out of Scope
Documents and ticket files: a no-build close may still correct those.

## Acceptance Criteria
1. A committed change in each of the seven folders makes the no-build close fail and names the file.
2. A committed change under docs/ does not.
3. Another ticket's commit is not counted.

## Related Tickets
TCK-20261225-CLOSE-TICKET-REFUSES-A-NO-BUILD-CLOSE-OF-A-STANDARD-TICKET, TCK-20260930-DONE-CHECKER-DISPOSITION-CLOSURES

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/gate_checks/done_checker_static.py

## Assumptions / Open Questions
An uncommitted change in one of these folders also counts, whoever's ticket it belongs to, as it already did for src. Commit other work before closing.

## Durable state, lifecycle and clocks
N/A: a check with no stored state.

## Problem
A false "nothing was built" went unnoticed when the change was outside `src/`, which matters most for the seats whose code is in `tools/`.

## Approach
One list of folders replaces the single `src/` test.

## Revert Path
Revert the commit.

## Implementation Notes
None of the 40 no-build closes on main (459b8f929) lists a file in these folders under Files Changed, so the wider rule would not have refused one. That reads the tickets' own text; their commits are squashed and cannot be replayed.

## Test Summary
Done-checker, close-command and docs tests: 329 passed, 2 skipped, 1 xfailed; 7 cases for the folders (6 new) and 1 for docs.

## Files Changed
tools/gate_checks/done_checker_static.py, tests/tools/test_done_checker_static.py, docs/guides/delivery_process.md

## Completion Summary
The done-checker now refuses a no-build close when the ticket changed code, tests or data anywhere, and names the files.
