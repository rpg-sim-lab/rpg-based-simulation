---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-STATUS-QUEUE-NOT-READ-SHOWS-ZEROS
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# TCK-20261222-SEAT-STATUS-QUEUE-NOT-READ-SHOWS-ZEROS

## Title
seat_status.py prints zero queue counts when it did not read a host queue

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
files 3; src 0; layers 0

## Request Summary
Finding of lead-planner-u24, 2026-12-22, on main 4f8cd6f2a. With no `--queue` and `HOST_QUEUE_ROOT` unset the view says `asked=0 approved=0 running=0 ended=0`; with `--queue` pointing at the live queue it shows four approved jobs and one running.

## Scope
- `_queue` in tools/sessions/seat_status.py: with no path, the note says the queue was not read and names `--queue` and `$HOST_QUEUE_ROOT`; when the ledger cannot be read, the note says so and names the path.
- In both cases, and for an unrecognised ledger, `counts` is null in the JSON, so no reader takes zeros for an empty queue.
- The module docstring and the seat_status text in docs/guides/cross_session_messages.md say how the queue path is given.

## Out of Scope
A default path in the code or the registry: registries/host_queue.yaml keeps host paths out of the repo, and the env var is how a host names its queue. Setting that variable on u24 is a host step, not this ticket.

## Acceptance Criteria
1. No path: the text line and the JSON note say the queue was not read; no zero counts are printed.
2. A path that does not exist or cannot be read: the note names that path; no zero counts are printed.
3. A readable ledger with only its header still prints zero counts and no note, so an empty queue looks different from an unread one.
4. Exit code stays 0 in all three cases, and nothing is written.
5. Each case has a test; the tests for 1 and 2 fail on the old code.

## Related Tickets
TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS (added the view), TCK-20261219-SEAT-COMMUNICATION-EPIC (parent)

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/seat_status.py, tests/tools/test_seat_status.py

## Assumptions / Open Questions
`test_missing_state_root_and_queue_print_an_empty_view` pins the present behaviour for a missing queue path; it changes with the behaviour.

## Durable state, lifecycle and clocks
N/A: a read-only view; no src change.

## Problem
`_queue` (tools/sessions/seat_status.py:64 at 4f8cd6f2a) returns its zero counts with no note when the path is None and on OSError, so a queue that was not read looks empty.

## Approach
Set the existing `note` in both cases and leave the counts out.

## Revert Path
Revert the commit.

## Implementation Notes
`counts` is null until the ledger has been read and recognised, so the zero counts exist only for a real empty queue.

## Test Summary
Light jobs (rpg_light.sh). New tests against origin/main's seat_status.py: 5 failed, 5 passed (criteria 1 and 2, plus the null-counts check on an unrecognised ledger). With the change: test_seat_status.py, test_status_lines.py and test_agent_working_paths_guard.py, 72 passed. ruff passes on both files.

## Files Changed
tools/sessions/seat_status.py, tests/tools/test_seat_status.py, docs/guides/cross_session_messages.md

## Completion Summary
seat_status.py now says the queue was not read, naming --queue, $HOST_QUEUE_ROOT or the unreadable path, and gives null counts instead of zeros. Setting HOST_QUEUE_ROOT on a host is still a host step.
