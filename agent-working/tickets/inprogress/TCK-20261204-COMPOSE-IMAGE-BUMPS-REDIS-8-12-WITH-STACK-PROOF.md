---
status: active
layer: platform
authority: P1
audience: agent
ticket_id: TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF
phase: open
date: 2026-12-04
tags: [platform, observability]
---

# TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF

## Title
Take Dependabot #1038's five compose image bumps by hand, with the redis and exporter comments updated and a short live proof run

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P2

## Request Summary
Dependabot #1038 ("compose-minor-patch group with 5 updates", head 9fb5f70bd, 23 CI success) moves 5 pinned images
in `compose.yaml`. One of them is a minor redis bump (8.10.3 -> 8.12.0), and the redis pin's comment says "Bump
deliberately" (it moves with redis-py 8, TCK-20261018-DEPS-REDIS-8). The redis_exporter comment cites a live proof of
exporter-vs-redis compatibility for redis 8.10.3 + exporter v1.97.0 (`docs/runbooks/records/2026-11-11-compose-image-bumps.md`);
#1038 moves both. A plain merge would leave both comments stale, and nothing would have run the new versions together.
The owner chose "Yes, live check (Recommended)" on 2026-12-04 (#1045 issuecomment-7407581962). This ticket supersedes
#1038, as TCK-20261111-COMPOSE-IMAGE-BUMPS-WITH-STACK-PROOF superseded #878. #1038 closes when this PR merges (user).

## Scope
- `compose.yaml`, the same 5 image lines as #1038, each pinned `tag@sha256:<multi-arch index digest>`:
  - `redis:8.10.3-alpine` -> `8.12.0-alpine` (#1038: `sha256:5af80107c1ee...3483`)
  - `binwiederhier/ntfy:v2.38.1` -> `v2.38.3` (#1038: `sha256:874299b207a9...ea51`)
  - `oliver006/redis_exporter:v1.97.0` -> `v1.99.0` (#1038: `sha256:2c0cdc245209...bad`)
  - `grafana/grafana:13.3.1` -> `13.3.2` (#1038: `sha256:81556409ba48...101`)
  - `grafana/loki:3.7.10` -> `3.7.11` (#1038: `sha256:4c86f2ad5003...781e`)

  Verify each digest yourself with `docker buildx imagetools inspect <tag>` (or the registry API): it must be the
  multi-arch index digest. Don't copy it from #1038 unchecked. Note any mismatch.
- Comments next to these lines: the redis block (8.12.0, the digest verification date, still moving with redis-py 8;
  uv.lock has redis-py 8.2.0) and the redis_exporter block (v1.99.0, "this file's redis:8.12.0 is proven by the live
  run in" the new record). Leave the ntfy, grafana and loki comments alone unless they name a replaced version as
  current. Change no `mem_limit` unless the proof run measures one over its limit; if so, raise it with the measured
  anon and anon+active_file numbers in the comment, as the existing ones do.
- Release notes, recorded in Implementation Notes:
  - **redis 8.12.0, read in full**, including the "Behavior changes" section of
    https://redis.io/docs/latest/develop/whats-new/8-12/ and the GitHub releases 8.12-rc1..8.12.0. Look for anything
    touching streams (XADD, XREADGROUP, consumer groups, XDELEX), AOF (`--appendonly yes`), `redis-cli ping`, INFO
    fields the exporter reads, and client protocol/RESP changes redis-py 8.2 would see. **If one needs a config or
    redis-py change, stop and report to platform-planner before the run** (redis-py and src/ are rpg's).
  - redis_exporter v1.98.0 and v1.99.0, ntfy v2.38.2 and v2.38.3, grafana 13.3.2, loki 3.7.11: any breaking or
    config-affecting change.
- **Proof run** (see "Run plan" below). Record: `docs/runbooks/records/2026-12-<dd>-compose-image-bumps.md` in the
  shape of the 2026-11-11 record. Evidence in
  `agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/run-2026-12-<dd>/`
  (.txt/.jsonl, not .log/.json).

## Run plan
Gates, in order. Nothing starts before all three:
1. Owner go: #1045 issuecomment-7407581962 (fetched and read by platform-planner-u24 on 2026-12-04).
2. This ticket's commit sha sent to lead-planner-u24 before the run.
3. rpg-planner's host slot (RPG first; MemAvailable >= 3.5 GB at start). No pytest on the host during the run.

Run:
- Outputs on /data only, never the root disk. Read `df -h /` first; if / is over 90 %, stop and report (Loki's WAL
  check read the root disk on 11-11).
- Build the backend image first if it doesn't exist locally or predates the last `src/` commit on main.
- Prove `tools/loadtest/stack_guard.sh` in dry mode first (a `WOULD DOWN` line), then run it in real mode with its
  defaults for the whole run.
- `docker compose --profile observability up -d` with the services of the 11-11 run plus **ai_worker** (it is the
  stream consumer on redis 8.12): backend, redis, ai_worker, prometheus, grafana, loki, alloy, docker-socket-proxy,
  node-exporter, ntfy, redis-exporter, tempo. Leave out watchdog and frontend.
- Target 15 minutes, never more than 30. Take the project down with `docker compose ... down` **without `-v`**, scoped
  to this project; touch no other project's containers.

Checks (label each in the record: observed / validated):
1. Running image ids equal the 5 pinned digests.
2. `redis_instance_info{redis_version="8.12.0"}` = 1 and `redis_up` = 1 (redis_exporter v1.99.0 reads redis 8.12).
3. ai_worker healthy: its healthcheck passes (`sim_stream_consumer_up 1.0`), and `XINFO GROUPS simulation:events`
   answers on redis 8.12. redis `appendonly` is on (`CONFIG GET appendonly`).
4. All Prometheus targets up (expect alloy, grafana, loki, node-exporter, ntfy, prometheus, redis, rpg-backend, tempo,
   ai_worker). Grafana loads its rules with health ok and no `lastError`.
5. Loki accepts pushes from Alloy: `loki_write_request_duration_seconds_count` has status 204 lines,
   `loki_write_sent_entries_total` > 0, and a Loki query for the last 10 minutes returns streams.
6. ntfy v2.38.3 deny-all still holds: anonymous publish 403, anonymous read 403, the Grafana token publish 200.
   Credentials over stdin (`curl -K -`), never argv; the topic is never printed.
7. Memory (sampler every 10 s): anon and anon + active_file max against each limit, at least redis (256m),
   redis-exporter (32m), ntfy (96m), grafana (1024m), loki (512m).

A red check stops the run: take the stack down without -v, change nothing, report to platform-planner-u24.
No fire test this time (the ntfy path was proven on 11-11; check 6 covers auth).

## Out of Scope
- Merging or closing #1038 or any other PR (user).
- `agent-working/lead/stack_seed_review.md` line 39, which lists the old versions (lead-planner-u24's file; platform-planner tells the lead).
- redis-py or any `src/` change (rpg-planner).
- Historical records under `docs/runbooks/records/`: they stay as written.
- Image bumps beyond these 5.

## Acceptance Criteria
- `compose.yaml` has the 5 new pins, each a verified multi-arch index digest; `docker compose --profile observability config -q` parses (validated).
- No comment in compose.yaml still names a replaced version as current (validated by grep).
- Release notes for all 5 recorded, redis 8.12 in full, with no unhandled breaking change (validated).
- Checks 1-7 shown in the record with the stack_guard evidence (observed). Without the slot, the ticket stays open with the code change ready and does not close.
- Compose hygiene, repo-root and platform-domain tests pass, as on 11-11.

## Related Tickets
- TCK-20261111-COMPOSE-IMAGE-BUMPS-WITH-STACK-PROOF (done; the precedent, supersedes #878).
- TCK-20261018-DEPS-REDIS-8 (redis-py 8, the reason the redis pin moves deliberately).
- TCK-20261111-LOKI-REJECTS-EVERY-PUSH-ON-WAL-DISK-THROTTLE (done; why the root-disk check comes first).

## Related Docs
docs/runbooks/records/2026-11-11-compose-image-bumps.md
docs/runbooks/records/2026-11-12-loki-volume-and-api-dashboard.md
docs/runbooks/records/2026-10-26-ai-worker-lag-alert.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261111-COMPOSE-IMAGE-BUMPS-WITH-STACK-PROOF/

## Related Code Areas
compose.yaml
tools/loadtest/stack_guard.sh

## Assumptions / Open Questions
- redis-py 8.2.0 works with redis 8.12.0 with no change. The release-note read checks this; if it doesn't hold, stop.
- Dependabot may refresh #1038 before this lands. If it does, the digests checked here win.

## Durable state, lifecycle and clocks
No simulation state. The redis_data, loki_data, grafana_data and ntfy_data volumes are kept (down without -v); redis
8.12 opens the 8.10.3 AOF in place, which check 3 shows.

## Problem
#1038 bumps redis by a minor version and the exporter together, but the compose comments say redis moves deliberately
and cite a compatibility proof for the old pair. Merging it as-is leaves both comments stale and unproven.

## Approach
Take the same 5 pins by hand, update the two comments, read the release notes, and prove the new versions together in
a short live run on the observability stack (owner go #1045 7407581962).

## Revert Path
Revert the PR's compose.yaml hunk to the previous 5 pins. Volumes are untouched by the run, but redis 8.12 may rewrite
the AOF; if 8.10.3 can't read it after a revert, stop and report before removing any volume (deletes are the user's).

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
