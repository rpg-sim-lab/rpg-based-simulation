---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-QUEUE-WAIT-SHOWS-WHAT-FAILED-IN-A-RED-JOB
phase: done
date: 2026-12-27
tags: [process-improvement, agent-monitoring]
---

# TCK-20261227-THE-QUEUE-WAIT-SHOWS-WHAT-FAILED-IN-A-RED-JOB

## Title
Waiting for a queue job shows what failed in it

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
files 5; src 0; layers 1

## Request Summary
Reported by testing-planner on 2026-12-27; lead-planner-u24 suggested the ticket.

## Scope
The queue's wait script, its checksum, the worker check rules of u24, the queue guide, one test.

## Out of Scope
Any new permission for workers; the runner; ubuntu (no queue there).

## Acceptance Criteria
1. The wait script prints the last 100 log lines of a job that failed on stderr, and nothing for a job that passed (test).
2. Its stdout stays the one ledger line (same test).
3. The worker rules say that the log end is printed and that the log is never opened.

## Related Tickets
TCK-20261226-A-WORKER-KNOWS-THE-COMMAND-RULE-BEFORE-IT-OPENS-ITS-PACK

## Related Docs
docs/guides/host_queue.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/host_queue/v6/host_wait.sh

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
A worker saw only the verdict line of its red queue job (tests=1), not the failing test (tools/sessions/host_queue/v6/host_wait.sh:18 printed the ledger line alone). Reading the log lies outside its folder: run r20261226155954-8111ff was blocked on it, and a second run (r20261226161831-40a104, 0.24 USD, about 18 minutes) was needed.

## Approach
The wait script, which workers may already run, prints the end of the log of a job that failed.

## Revert Path
Revert the commit and copy the old wait script back into the queue folder.

## Implementation Notes
Written by the planner by hand. The log end goes to stderr, so a caller that reads the ledger line from stdout sees no change. The log is capped at 100 non-empty lines of 400 characters. The running queue uses an installed copy: the planner copies this one file there after the merge; the runner is not touched.

## Test Summary
Light script, the host queue and headless worker test files, selected cases for the changed parts: 44 passed, 1 skipped (298 not selected; CI runs them). Tried on a copy of the live queue table: q895 (red) shows its failing test, q880 (passed) shows nothing.

## Files Changed
- `tools/sessions/host_queue/v6/host_wait.sh`, `tools/sessions/host_queue/v6/SHA256SUMS`
- `registries/headless/limits.yaml`
- `docs/guides/host_queue.md`
- `tests/tools/test_host_queue_v6.py`

## Completion Summary
Whoever waits for a queue job sees what failed in it.
