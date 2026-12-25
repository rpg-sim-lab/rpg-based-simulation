---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261020-DISK-FILL-ALERT-TUNING
phase: done
date: 2026-10-20
tags: []
---

# TCK-20261020-DISK-FILL-ALERT-TUNING

## Title
Tune DiskWillFillIn24h so short bursts of heavy local work don't trip it

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
In the 2026-10-19 SLO run (slot b, R1/R2 batch), the `base` rule DiskWillFillIn24h fired for `/` from 17:14:51 to 17:29:51 UTC. An image rebuild, CI downloads and the load-test soak had moved free space on `/` enough for `predict_linear(node_filesystem_avail_bytes[6h], 86400)` to project a fill. The alert worked on a real trend, but heavy local work makes it noisy. Lead decision (2026-10-20): add a runbook note in the R1/R2 batch, file this follow-up, and change nothing until there is evidence.

## Scope
- Collect evidence first: the `/` and `/data` free-space series around heavy runs (builds, load tests, CI downloads), from at least two more occurrences or a stated observation window.
- Then choose one, or both if the evidence supports it:
  - a longer prediction window;
  - a minimum-free-space guard, so it only fires when the projection crosses zero and current free space is below N GB or N %.
- Edit `docker/grafana/provisioning/alerting/rules-base.yaml` and `docs/runbooks/disk-space.md`.
- Re-prove the rule: the provisioning loads, a query shows the new expression, and it stays Normal during a heavy run.

### Planner update (platform-planner, 2026-12-24): rides the compose image-bump PR
lead-planner put this in the same PR as TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF, so that
ticket's live run proves the rule. What changed since 10-20, read on 2026-12-24:
- **The stack is not always on.** No `platform` container is running on ubuntu now; the stack runs only for proof
  runs of 15-70 minutes. node-exporter and Prometheus are up only then, so `predict_linear(...[6h], 86400)` usually
  sees under an hour of samples and projects a minutes-long slope (a pull, a build, a prune) 24 hours ahead. That is
  the 10-19 pattern, and it is structural, not rare.
- **No older series to replay.** Prometheus runs with the default 15-day retention (no `--storage.tsdb.retention`
  flag in `compose.yaml`), so the 10-19, 11-11, 11-12 and 12-04 series are gone. The implementer confirms this with one
  range query in the run and records it; that and this run's own series are the evidence.
- **Levels now:** `/data` 84 % used (16 % free), `/` 78 % (22 % free). DiskSpaceLow fires below 15 % free.

Proposed change (the second option above), for the implementer to confirm against the run's series and report to
platform-planner before closing:
- refId A becomes `predict_linear(node_filesystem_avail_bytes{mountpoint=~"^(/|/data)$"}[6h], 86400)
  and (100 * node_filesystem_avail_bytes{mountpoint=~"^(/|/data)$"} / node_filesystem_size_bytes{mountpoint=~"^(/|/data)$"} < 25)`.
  Below 25 % free the rule behaves as now; above it the query returns no series, which is Normal
  (`noDataState: OK` is already set). `for: 30m` and the 6h window stay. Both sides carry the same node_filesystem
  labels, so `and` matches them one to one.
- 25 % sits above DiskSpaceLow's 15 %, so a real fill trend still warns before the level alert does.

Proof in the same run (no env override, by query against the running Prometheus):
1. Provisioning loads the edited rule (Grafana rule API shows the new expression, health ok, no `lastError`).
2. The guarded query returns no series for a mount above 25 % free and the same series as the unguarded one for a
   mount below it (today `/` and `/data` are both below 25 % free, so also show the guard removes them when its bound
   is set to 10 in a copy of the query: positive and negative control).
3. A real fill trend still fires: the unguarded `predict_linear` over a window that holds the run's pull or build (or
   a `predict_linear` over a synthetic falling series from `vector()`/`time()` arithmetic) is below 0, and the guarded
   form keeps it where free space is under 25 %.
4. The rule's state during the run is recorded (Normal or Pending, and why).

## Out of Scope
- DiskSpaceLow thresholds.
- Other alert rules.
- Any host disk cleanup.

## Acceptance Criteria
- The decision cites the measured series (dates, free-space deltas).
- The rule no longer fires on the 2026-10-19 pattern: the query is replayed over that range, or the next heavy run is observed.
- A real fill trend still fires: proven by query (no env override, the same approach as the S4 disk proof).
- The runbook section is updated.

## Related Tickets
- devops-s4-base-alerts-local (DiskWillFillIn24h origin)
- TCK-20261018-API-SLO-ALERT-NTFY-RUNBOOK (the run that observed it)

## Related Docs
- docs/runbooks/disk-space.md
- docs/runbooks/records/2026-10-18-target-down-drill.md

## Related Stored Artifacts
None.

## Related Code Areas
- docker/grafana/provisioning/alerting/rules-base.yaml

## Assumptions / Open Questions
- `/` had 13 GB free (74 % used) on 2026-10-20. Was the 10-19 trend transient? Evidence decides.

## Implementation Notes
DiskWillFillIn24h's query now also requires free space below 25 percent of the mount; `for` and the 6h window are unchanged. docs/runbooks/disk-space.md updated.

Measured series (2026-12-25, observed): free 20.8 % on `/` and 19.9 % on `/data` at 08:56Z, 20.8 % and 19.8 % at 09:29Z; `/data` used 72.60 GiB at run 1's start, 74.10 at its end (+1.50 GiB, pulls and build), 74.11 at run 2's start. Run 1's projection for `/data` was 0.67 GB free at +24h (lowest of run 2: 1.14 GB). The oldest node_filesystem sample kept was 08:53:29Z.

## Test Summary
Live stack (observed): the rule loads with the guard, health `ok`; Pending in run 1, inactive in run 2. Bound 10 returns nothing and bound 101 returns both mounts; a synthetic falling series stays negative and is kept by the guard. Compose hygiene, frontend API key boundary, repo-root allowlist and platform-domain session tests pass (validated, rerun 2026-12-25 after the planner-branch merge).

## Files Changed
docker/grafana/provisioning/alerting/rules-base.yaml; docs/runbooks/disk-space.md.

## Completion Summary
Closed with a stated limit (platform-planner ruling, 2026-12-25). Today both mounts are about 20 % free, so the 25 % guard suppresses nothing and a build burst can still make the rule Pending (run 1). The guard is proven only by the bound-10/bound-101 controls and the synthetic series; the 10-19 range cannot be replayed, so the acceptance line about the 10-19 pattern is not shown by observation. That is intended: under 25 % free a fast fill is worth an alert. The guard's job is to stop alerts when the disk has room.
