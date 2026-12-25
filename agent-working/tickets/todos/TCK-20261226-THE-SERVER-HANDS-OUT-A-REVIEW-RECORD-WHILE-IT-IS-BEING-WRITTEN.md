---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN
phase: open
date: 2026-12-26
tags: [api-design]
---

# TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN

## Title
The server hands out a review record while it is being written

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 61-150; layers 2

## Request Summary
Split from TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING: its page part is on hold (#1093 8028516695), its server part is not. Plan by rpg-implementer-ubuntu-2, accepted by rpg-planner-ubuntu on 2026-12-26.

## Scope
1. One read-only route on the run history API: the review record of a run id from a byte offset, the file's own bytes, whole lines only. Headers say the next offset, the file size, open or closed and why, how long the file has been silent, and whether a later file exists.
2. A completed run is served the same way.
3. The existing API key, admission limit and run-id check; the resolved path must lie under the runs folder.

## Out of Scope
- The page: TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING.
- Any change to the file format or the recorder; a push channel.

## Acceptance Criteria
1. A real kernel writes while a reader follows from offset to offset: the joined bytes equal the closed file, and no half line is ever returned.
2. Each has a clear answer and a test: a bad run id, an unknown run, a run without a record (says how to turn it on), an empty file, an offset at the end, past the end and inside a line, a line longer than the limit. A symlink and `../` are refused.
3. The state hash is equal with a reader and without one (a pinned run).
4. A security review looks at the route; CI green; one independent review.

## Related Tickets
- TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING (needs this)
- TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE (the file)
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Related Docs
- docs/engine/contracts/api_protocol_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/api/routes/run_reports.py, src/observability/reporting/, tests/api/test_server_http_surface_characterization.py

## Assumptions / Open Questions
- On an unpinned live server a reader spends CPU, and tick time feeds the governor, as the recorder itself does.

## Durable state, lifecycle and clocks
None. The route reads the run's file. The silence of the file is wall clock and never enters the simulation.

## Problem
A run can be reviewed only after it ends, or by copying an unfinished file by hand.

## Approach
Serve the same file by offset; a small pure reader, tested without a server, behind one route.

## Revert Path
Revert the PR; the record files are untouched.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
