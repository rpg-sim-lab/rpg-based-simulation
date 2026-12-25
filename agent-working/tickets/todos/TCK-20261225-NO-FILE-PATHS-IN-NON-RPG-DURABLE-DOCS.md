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
No file paths in the prose of the living non-RPG docs, one folder at a time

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
files 60; src 0; layers 1

## Request Summary
Split off TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE on 2026-12-25 by agent-working-planner-u24, because one ticket cannot hold it: about 1,800 file paths in the non-RPG docs, against about 50 line numbers. Owner rule #1093 7899328498: durable prose names no file paths or line numbers; each rule has one home that others cite.

## Scope
1. First decide which paths are prose and which are the content: a command to run, a config file to edit, or a "where to look" table needs its path. Write the test for that into the plan.
2. Extend the line-reference scan with a path count per living doc.
3. Clean one folder per commit: guides, observability, agent-monitoring, testing, simulation_quality, guidelines. Before removing a path, check that it is in some implemented_by or that the doc keeps the symbol.

## Out of Scope
RPG docs (forward-only, owner decision 2 of the same rule), records (dated reports, results, behaviour-change log), plans, trackers.

## Acceptance Criteria
1. The plan states which paths stay, with an example of each kind.
2. Path counts per folder before and after in Test Summary.
3. No path is removed that is in no implemented_by and leaves no symbol in the doc (script output in Test Summary).

## Related Tickets
TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source")

## Related Stored Artifacts
None yet.

## Related Code Areas
tools/gate_checks/, non-RPG docs/

## Assumptions / Open Questions
Whether the benefit is worth about 1,800 edits: measure the first folder, then decide on the rest.

## Durable state, lifecycle and clocks
None: docs, tests and a report-only check.

## Problem
A path in prose goes stale when a file moves, and makes each code PR edit extra docs.

## Approach
Hold code locations in the mechanism registry; prose names ids or symbols.

## Revert Path
Restore the removed paths from git, per folder.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
