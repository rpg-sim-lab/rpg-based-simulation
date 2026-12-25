---
status: historical
layer: platform
authority: P1
audience: agent
ticket_id: TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON
phase: done
date: 2026-12-25
tags: [platform, observability]
---

# TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON

## Title
Compose memory limits: measure alloy and grafana on a long run and judge headroom on memory that cannot be freed

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 3; src none; layers 1

## Request Summary
lead-planner, 2026-12-25: the second run of TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF had alloy at
99 % and grafana at 95 % of their memory limits, counted as anon + active_file. Rule on it: raise the limits, or say
why it is safe, with a ticket. platform-planner ruled "safe, with this ticket" (reasons in Problem).

## Scope
- On the next long platform run (at least 60 minutes), sample alloy and grafana every 10 s: anon, active_file,
  inactive_file, memory.current, and `memory.events` (`high`, `max`, `oom`, `oom_kill`) at the start and end.
- Judge headroom on anon (memory the kernel cannot free) and on `oom_kill` staying 0, with anon + active_file kept as a
  reference column. Write that rule once in `docs/runbooks/` (the records' "judged on anon + active_file" headings
  point to it) and in the sampler kit.
- Set alloy's and grafana's `mem_limit` from the long-run anon peak plus margin; change them only if that says so.

## Out of Scope
- Other services' limits. Raising limits without a measurement.

## Acceptance Criteria
- A record with the long-run figures and `memory.events`, labelled observed.
- The judging rule is written in one place and the kit samples `memory.events`.
- Any `mem_limit` change cites that record.

## Related Tickets
- TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF (the run that raised it).
- TCK-20261021-PROMTAIL-TO-ALLOY-LOG-SHIPPING (alloy 256m -> 384m).

## Related Docs
- docs/runbooks/records/2026-12-25-compose-image-bumps.md (run 2 memory table).
- docs/runbooks/records/2026-12-04-compose-image-bumps.md section 4; docs/runbooks/records/2026-11-12-loki-volume-and-api-dashboard.md.

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF/run-plan/ (sampler, mem_summary.py).

## Related Code Areas
- compose.yaml (alloy, grafana `mem_limit`).

## Assumptions / Open Questions
- Assumes cgroup v2 on the host (memory.stat and memory.events present), as in earlier runs.

## Durable state, lifecycle and clocks
None: compose configuration and a run record.

## Problem
Run 2 on 2026-12-25 (15 minutes): alloy anon + active_file 378.9 of 384 MiB, anon 69 MiB; grafana 974.7 of 1024 MiB,
anon 254 MiB. No OOM kill and no restart. Most of the gap is file cache: about 310 MiB for alloy and about 721 MiB for
grafana. The kernel frees clean file pages inside a cgroup before it OOM-kills, so cache grows towards any limit.
Judged on anon + active_file, every limit looks full; judged on anon, alloy uses 18 % and grafana 25 %. The records
count only the anon + active_file sum and do not read `memory.events`, so this is shown for 15 minutes, not for a long run.

## Approach
Long-run sample with `memory.events`, judging rule written once, limits from the anon peak.

## Revert Path
Revert the commit; limits and the judging rule go back to today's.

## Implementation Notes
- 2026-12-25: kit in `stored_artifacts/<ticket>/run-plan/` (`run.sh gate|up|down`); the judging rule is in `docs/runbooks/memory-limits.md`
  with platform-planner's margin (1.5 x anon peak and `oom_kill` delta 0, else 2 x rounded up to 64 MiB). The long run ran the same evening.

## Test Summary
Live run on ubuntu, 2026-12-25 12:39:49Z to 13:43:13Z (observed): alloy anon peak 71.0 of 384 MiB, grafana 267.5 of 1024,
`oom_kill` 0 and 0 restarts on all containers. Record: `docs/runbooks/records/2026-12-25-compose-memory-long-run.md`.
No `compose.yaml` or `src/` change, so no test suite applies.

## Files Changed
`docs/runbooks/memory-limits.md`, `docs/runbooks/records/2026-12-25-compose-memory-long-run.md`, `docs/runbooks/README.md`,
`docs/runbooks/target-down.md`, and the kit and evidence under `agent-working/stored_artifacts/<ticket>/`.

## Completion Summary
No `mem_limit` changed: every limit is at least 1.5 x its anon peak with no OOM kill over 63 minutes under light load. The
judging rule is in `docs/runbooks/memory-limits.md`; the kit samples `memory.events`.
