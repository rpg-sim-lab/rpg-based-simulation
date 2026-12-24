---
status: active
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING
phase: open
date: 2026-12-24
tags: [live-map, websocket, api-design]
---

# TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING

## Title
The review page follows a run that is still going, with rewind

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
files 9; src 61-150; layers 1

## Request Summary
The owner floated two modes, "review from a completed run, and review from a live run, just an idea" (#1093 8028699356). This is part 3: the live mode. It reads the same file while it is being written. There is no second data path.

Suggested seat: rpg-implementer-ubuntu-2, planned with rpg-planner-ubuntu.

## Scope
1. **One read-only route** on the run history API: the review record of a run id from a byte offset. It returns whole lines only, the next offset, and whether the file is closed. The answer has a size limit. It uses the existing API key and the existing run-id check.
2. The page can open a run by id, or "the run on this server now", as well as a file. This also serves completed runs.
3. The page asks again about once a second, adds the new rows, and has a "follow the newest tick" switch. The person can pause and go back while the run goes on.
4. After a world reset the server has a new run id. The page says so and offers the new run; it never mixes two runs.
5. Long runs: the page keeps a limited window of rows in memory and loads older parts again by offset.
6. When recording is off, the page says how to turn it on.

## Out of Scope
- Any change to the file format or the recorder.
- A push channel (websocket) for this data; asking once a second is enough.
- Turning recording on from the page, and controls that change the simulation.
- Replacing the live map page.

## Acceptance Criteria
1. API test: reading from offset to offset while a real kernel writes gives the same bytes as the closed file. No half line is ever returned.
2. API test: a bad run id, an offset past the end, and a run with no record each give a clear answer. No path outside the run folder can be read.
3. Frontend test: new rows are added; going back stops the follow; the switch starts it again.
4. Frontend test: a changed run id does not mix two runs. A gap in the file is shown as a gap.
5. The state hash is equal with a reader attached and without one (a pinned run).
6. It is watched once on a running server for at least one simulated day (2,400 ticks); the PR body says what was seen, the file size and the page's memory use.
7. CI green; one independent review. A security review looks at the route.

## Related Tickets
- TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE (the file; its flush, `seq` and size cap make this possible)
- TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY (**blocks this**: the page)
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Related Docs
- docs/engine/contracts/api_protocol_contract.md
- docs/engine/contracts/frontend.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE/investigation.md

## Related Code Areas
src/api/routes/run_reports.py, src/api/routes/history.py, src/observability/reporting/artifact_repository.py, src/api/engine_manager.py (read only), tests/api/test_server_http_surface_characterization.py, the review page

## Assumptions / Open Questions
- A live server at full speed (20 ticks a second) with 100 bodies writes about 100 MB an hour (estimate). The recorder's size cap stops it; the page shows that.
- The server's run id is in the health answer (`engine.run_id`); to check that the page can read it with its key.

## Durable state, lifecycle and clocks
None. The route reads the run's file; the page keeps a window in memory. Poll time is wall clock and never enters the simulation.

## Problem
A run can be reviewed only after it ends, or by saving a copy of an unfinished file by hand.

## Approach
Serve the same file by offset and let the page keep reading.

## Revert Path
Revert the PR. Completed-run review from a file keeps working.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
