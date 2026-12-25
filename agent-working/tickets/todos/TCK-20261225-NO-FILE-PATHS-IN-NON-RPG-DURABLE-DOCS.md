---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-NO-FILE-PATHS-IN-NON-RPG-DURABLE-DOCS
phase: open
date: 2026-12-25
tags: [process-improvement]
---

# TCK-20261225-NO-FILE-PATHS-IN-NON-RPG-DURABLE-DOCS

## Title
No new file paths in the prose of the living non-RPG docs

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Split off TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE on 2026-12-25 by agent-working-planner-u24, because one ticket cannot hold it: about 1,800 file paths in the non-RPG docs, against about 50 line numbers. Owner rule #1093 7899328498: durable prose names no file paths or line numbers; each rule has one home that others cite.

**Narrowed by the owner on 2026-12-25 (#1093 8067514804, answer 11):** "File paths in non-RPG documents: only in new and changed text, no bulk clean-up." The paths already in the docs stay until someone changes that text.

## Scope
1. Decide which paths are prose and which are the content: a command to run, a config file to edit, or a "where to look" table needs its path. Write the test for that into the plan.
2. Extend the line-reference scan so that it reports file paths in new and changed prose only, report-only.
3. State the rule once, in the guide that already holds the line-number rule.

## Out of Scope
Removing the about 1,800 paths that are already there. RPG docs (forward-only, owner decision 2 of the same rule), records (dated reports, results, behaviour-change log), plans, trackers.

## Acceptance Criteria
1. The plan states which paths stay, with an example of each kind.
2. A new prose path in a changed line is reported; an old path in an unchanged line, a command and a "where to look" table are not (one test each).

## Related Tickets
TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source")

## Related Stored Artifacts
None yet.

## Related Code Areas
tools/gate_checks/, non-RPG docs/

## Assumptions / Open Questions
None. Whether a bulk clean-up is worth it was answered by the owner: no.

## Durable state, lifecycle and clocks
None: docs, tests and a report-only check.

## Problem
A path in prose goes stale when a file moves, and makes each code PR edit extra docs.

## Approach
Hold code locations in the mechanism registry; prose names ids or symbols.

## Revert Path
Revert the PR; the scan is report-only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
