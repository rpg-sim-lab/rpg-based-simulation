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
**Host: ubuntu (the VM host of the 11-11 run), not u24desktop.** Revised 2026-12-04 after lead-planner-u24's host check
(the first plan, 66dda206b, assumed a `/data` that u24desktop does not have).

Why not u24desktop (inspected by platform-planner-u24, 2026-12-04): no `/data`; Docker 29.5.3 root is
`/var/lib/docker` on `/`; `/` is 48G with 3.9G free (92 %). None of the observability images is present there
(`docker images`: only redis 8.10.2/7.x and prometheus v2.50.0). Freeing space means pruning its 4.2 GB build cache,
a delete that is the user's, and `/` would still sit near Loki's throttle line. Not proposed.

Space needed (amd64, compressed layer sums read with `docker manifest inspect -v` on 2026-12-04):
| image | compressed MiB |
|---|---|
| grafana/grafana:13.3.2 | 484 |
| grafana/alloy:v1.22.0 | 214 |
| prom/prometheus:v3.16.0 | 110 |
| grafana/loki:3.7.11 | 47 |
| redis:8.12.0-alpine | 40 |
| grafana/tempo:3.1.1 | 39 |
| binwiederhier/ntfy:v2.38.3 | 35 |
| tecnativa/docker-socket-proxy:3.4 | 19 |
| prom/node-exporter:v1.13.1 | 13 |
| oliver006/redis_exporter:v1.99.0 | 4 |
| **total pulls** | **about 1,005** |

Extracted on disk, estimate 2.5 to 3 GiB if none is cached (some are on ubuntu from earlier runs; the implementer
records which). The backend image (also used by ai_worker; python:3.13.18-slim, `uv sync --no-default-groups`, no
torch) is an estimate of up to 1.5 GiB with its build cache. **Budget: up to 4.5 GiB** on the filesystem that holds
the Docker or containerd image store, plus the volumes' growth in a 15 to 30 min run (small: Loki, Prometheus, Tempo
WAL).

Disk rules (the implementer reads `docker info --format '{{.DockerRootDir}}'` and the containerd image-store path first,
then `df` on each of: that path, `/`, and the filesystem holding the named volumes):
- **Start** only if each of those filesystems is under 80 % used and the image-store one has at least 10 GiB free.
  Otherwise stop and report; don't prune anything (deletes are the user's).
- After pulls and the build, read `df` again; if any is at 85 % or more, don't start the stack; report.
- **During the run:** `stack_guard.sh` with `MAX_DISK_PCT=85` and `DISK_PATHS` set to those paths (Loki throttles at
  90 % by its own formula, which reads about 5 points below `df`, TCK-20261111-LOKI-REJECTS-EVERY-PUSH-ON-WAL-DISK-THROTTLE).
  Memory defaults stay (MIN_AVAIL_MIB 1500, MAX_SWAP_MIB 7500).

Gates, in order. Nothing starts before all three:
1. Owner go: #1045 issuecomment-7407581962 (fetched and read by platform-planner-u24 on 2026-12-04).
2. This plan's commit sha sent to lead-planner (ubuntu) before the run; it checks the sha. (Handed to the ubuntu seats
   2026-12-04: routing #1045 7407739275 and 7407759169, owner start 7417082241 item 2.)
3. The ubuntu host's slot and a GO on #1045, both from lead-planner (ubuntu). RPG runs go first. MemAvailable >= 3.5 GB at start,
   no pytest or measurement run on that host during the window.

Run:
- Outputs and evidence on the ubuntu host's data disk, never `/`.
- Build the backend image first if it doesn't exist locally or predates the last `src/` commit on main.
- Prove `tools/loadtest/stack_guard.sh` in dry mode first (a `WOULD DOWN` line), then run it in real mode with the
  disk settings above for the whole run.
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

A red check stops the run: take the stack down without -v, change nothing, report to platform-planner (ubuntu).
No fire test this time (the ntfy path was proven on 11-11; check 6 covers auth).

## Out of Scope
- Merging or closing #1038 or any other PR (user).
- `agent-working/lead/stack_seed_review.md` line 39, which lists the old versions (a lead-owned file; lead-planner-u24 notes it on #1045 for the other lead).
- redis-py or any `src/` change (rpg-planner).
- Historical records under `docs/runbooks/records/`: they stay as written.
- Image bumps beyond these 5.

## Acceptance Criteria
- `compose.yaml` has the 5 new pins, each a verified multi-arch index digest; `docker compose --profile observability config -q` parses (validated).
- No comment in compose.yaml still names a replaced version as current (validated by grep).
- Release notes for all 5 recorded, redis 8.12 in full, with no unhandled breaking change (validated).
- Checks 1-7 shown in the record with the stack_guard evidence, including the disk lines and the start/after-pull `df` reads (observed). Without the slot, the ticket stays open with the code change ready and does not close.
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
