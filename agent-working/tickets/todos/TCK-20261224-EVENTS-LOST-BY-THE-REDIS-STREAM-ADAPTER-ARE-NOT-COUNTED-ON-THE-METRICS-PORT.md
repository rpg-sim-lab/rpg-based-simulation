---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-EVENTS-LOST-BY-THE-REDIS-STREAM-ADAPTER-ARE-NOT-COUNTED-ON-THE-METRICS-PORT
phase: open
date: 2026-12-24
tags: [observability]
---

# TCK-20261224-EVENTS-LOST-BY-THE-REDIS-STREAM-ADAPTER-ARE-NOT-COUNTED-ON-THE-METRICS-PORT

## Title
Events lost by the Redis stream adapter are not counted on the metrics port, so event loss shows only in the log

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 4; src under 100 lines; layers 1

## Request Summary
Suggested by platform-planner on issue #622 after its Redis stop drill of 2026-10-19 (Redis stopped for 183 s): 184 offline warnings, one publish error, and no counter of the lost events. Still so on 2026-12-24 (source read, nothing executed): `RedisStreamAdapter` keeps `dropped_count` in memory, no metric reads it, and `_connect` logs a warning on every failed attempt.

## Scope
1. Expose the adapter's dropped and published event counts on the metrics registry that port 9109 serves.
2. Limit the "Redis offline or unreachable" warning to one per outage plus a periodic repeat with the number lost since the last line.

## Out of Scope
- Replaying lost events.
- The alert rule on the new counter (platform's).

## Acceptance Criteria
- With Redis unreachable, publishing N events raises the exposed dropped count by N.
- An outage with many failed publishes writes a bounded number of warnings, and the first line after recovery gives the total lost.
- The engine imports no metrics code it does not import today.

## Related Tickets
- TCK-20261018-BACKEND-SERVES-ITS-METRICS-REGISTRY-ON-INTERNAL-PORT-9109

## Related Docs
- docs/runbooks/records/2026-10-19-redis-stop-drill-under-load.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261224-EVENTS-LOST-BY-THE-REDIS-STREAM-ADAPTER-ARE-NOT-COUNTED-ON-THE-METRICS-PORT/ (plan.md, test_plan.md)

## Related Code Areas
- src/observability/stream/adapters.py
- src/api/metrics_port.py

## Assumptions / Open Questions
- The API process publishes through the singleton of `src/observability/stream/factory.py`, and the ai_worker only reads the stream, so it needs no counter (scoped 2027-01-01, plan.md).

## Durable state, lifecycle and clocks
No durable state. The counters live for the process.

## Problem
Event loss can be inferred only from the log. The stream keeps about 1,000 entries, so it cannot be checked afterwards.

## Approach
Read the counts the adapter already keeps from a metrics collector.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
