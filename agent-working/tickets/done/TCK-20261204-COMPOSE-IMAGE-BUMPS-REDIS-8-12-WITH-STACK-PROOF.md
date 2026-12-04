---
status: historical
layer: platform
authority: P1
audience: agent
ticket_id: TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF
phase: done
date: 2026-12-04
tags: [platform, observability]
---

# TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF

## Title
Take Dependabot #1038's five compose image bumps by hand, with the redis and exporter comments updated and a short live proof run

## Status
DONE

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
Revert the PR's compose.yaml hunk to the previous pins for ntfy, redis_exporter, grafana and loki. Redis does not go back to
8.10.3: it goes to redis 8.10.4 or later, with its multi-arch index digest verified at revert time. A downgrade from 8.12 is not
documented, and the 8.10.4 notes (#16110) say listpack entries of certain exact lengths written by 8.8.0-8.10.3 can't be read
by other Redis versions (8.10.4 converts them on load). Volumes are untouched by the run, but redis 8.12 may rewrite the AOF; if
the reverted redis can't read it, restore the volume from the run's pre-`up` copy,
`/data/vboxuser/platform-backups/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/redis_data_before.tgz`
(sha256 and size in the run record). Stop and ask first: deleting or overwriting a volume is the user's.

## Implementation Notes
### Phase 1 (platform-implementer, 2026-12-04, no containers started)
**Digests (validated).** `docker buildx imagetools inspect` on 2026-12-04; each is an index (OCI index or Docker manifest list) and equals #1038's:
redis:8.12.0-alpine `sha256:5af80107c1eeecb484a2269b80a26d12bfa6521787da4663bd9f19f60a163483` (amd64, arm64, arm v6/v7, 386, ppc64le, riscv64, s390x);
ntfy:v2.38.3 `sha256:874299b207a9815e7a0cf551b3a094241db7604fa2d274bbd86f569154b6ea51`; redis_exporter:v1.99.0
`sha256:2c0cdc2452096b5af460d870e72fa6ee2ebb971780f443a616885685d2c0ebad`; grafana:13.3.2
`sha256:81556409ba48b2b922e0adb69a2511337d8ba7578f11962eefa6149a2d815101`; loki:3.7.11
`sha256:4c86f2ad5003304c8da84d29da2279b04eb999d716f8089c88e4fa4a44b0781e`. No mismatch.

**Comments.** redis block: 8.12.0, verified 2026-12-04, redis-py 8.2.0 (uv.lock). redis_exporter block: v1.99.0 and
"this file's redis:8.12.0 is proven by the live run in docs/runbooks/records/2026-12-DD-compose-image-bumps.md"; `DD`
becomes the run's day when the record is written. ntfy block (line 182): it said "binwiederhier/ntfy v2.37.2" as current
although the pin was already v2.38.1; it now says v2.38.3 (platform-planner, in scope under this ticket's own rule). Line 16
cites "cmd/access.go, ntfy v2.37.2" as a source reference and stays as written.

**Release notes (validated by reading; sources fetched 2026-12-04).**
- redis 8.12.0 (https://redis.io/docs/latest/develop/whats-new/8-12/ in full, GitHub releases 8.12-rc1..8.12.0; there is
  no 8.11). "Behavior changes" lists only Redis Search and Probabilistic items, none core. No new or changed default in an
  existing config parameter (new ones `stream-stats`, `bitmap-default-roaring`, `json-*` are off by default). Streams: no
  syntax or reply change for XADD, XREADGROUP, XINFO GROUPS, XACK, XAUTOCLAIM, XDELEX; fixes only (#15569 XDELEX DELREF
  propagation to AOF, #15815 XTRIM/RDB load, #15489 XSETID/RDB load, #15955 XADD IDMP lost on AOF replay, #15930
  XCLAIM-created consumers propagation). AOF: no format change; fixes #16175 (double replay after a write error),
  #15916 (legacy AOF upgrade). `redis-cli ping`: unchanged. INFO: no field renamed or removed (additions: opt-in
  `INFO STREAMS`, stream sizes in `INFO keysizes`); client memory now counts watched keys and pub/sub names (#16069).
  RESP/HELLO/CLIENT: no change; one fix, a protocol error now reaches a client when a malformed command spans reads
  (#15795). Core default: x86 uses the processor monotonic clock (#15018). Security: TLS-only and Search-only fixes.
  **Verdict: no config, redis-py or src/ change needed.**
  Two notes for the planner: (1) downgrade from 8.12 to 8.10 is not documented anywhere, and the 8.10.4 notes (#16110)
  say listpack entries of certain exact lengths written by 8.8.0-8.10.3 can't be read by other versions; the Revert Path
  should name 8.10.4 or later rather than 8.10.3 if a revert is ever needed. (2) redis 8.12.1 came out 2026-12-04 (only a
  TLS handshake fix, #16307; this stack runs no TLS), so 8.12.0 stays as #1038 has it. Both confirmed by platform-planner
  2026-12-04: the Revert Path now names 8.10.4 or later; 8.12.0 is kept.
- redis_exporter v1.98.0, v1.99.0: no metric rename or flag change. v1.98.0 #1215 stops reporting unknown stream-group lag
  and entries-read as 0; no rule or dashboard under `docker/` reads `redis_stream_*` (grep, 2026-12-04), so nothing moves.
  v1.98.0 #1214 changes latency-histogram sums for commands containing `_` or `-`. v1.99.0: scrape-error text fix only.
- ntfy v2.38.2, v2.38.3: security releases (go-smtp GO-2026-7029; reservation and wildcard-ACL fixes; X-Forwarded-For rate
  limiting; web push endpoint host validation, GHSA-j5px-666m-5p3f, GHSA-h4w9-5cmv-92hv). Nothing changes
  `auth-default-access deny-all`, tokens or the metrics listener; this stack uses no SMTP, reservations or web push. No config change.
- grafana 13.3.2: CVE-2026-107561, CVE-2026-88960; provisioning keeps folder identities (#137552). No alerting or
  contact-point change. No config change.
- loki 3.7.11: bug fixes (loghttp time bounds, pattern push retries, compactor FD leak, querier reconnect) and a
  containerd dependency security bump. No ingester, WAL or limits change. No config change.

**Disk, read-only (observed 2026-12-04).** `DockerRootDir` /data/docker (daemon.json `data-root`), driver overlayfs on the
containerd snapshotter, containerd root /data/containerd (`/etc/containerd/config.toml`); named volumes under
/data/docker/volumes. `df`: /data (sdb1, holds all three) 99G, 60G used, 35G free, **64 %**; / (sda2) 49G, 16G free,
**67 %**. Start rule (each under 80 %, at least 10 GiB free on the image store) holds today; it is read again at start.
MemAvailable 5056 MiB at the read. Cached on the host: only untagged older redis, ntfy, grafana, alloy, tempo,
redis_exporter, prometheus, node-exporter and socket-proxy images, and loki 3.7.9; none of the 5 new tags.
`platform-backend:latest` was built 2026-11-12 23:59 +07, before the last `src/` commit on main (7c8a8503a,
2026-12-04 20:38 +07), so step 3 rebuilds it.

**Tests (validated).** `docker compose --profile observability config -q` parses. Compose hygiene, repo-root and
platform-domain tests: `tests/architecture/test_docker_compose_dependency_hygiene.py`,
`tests/architecture/test_compose_frontend_api_key_boundary.py`, `tests/codebase/test_repo_root_allowlist.py`,
`tests/tools/test_session_platform_domain.py`: 21 passed.

### Run plan, step by step (phase 2; gated, nothing runs before lead-planner's GO on #1045)
Scripts in `agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/run-plan/`:
`env.sh` (project, services, guard settings), `sampler.sh` (memory every 10 s), `checks.sh` (checks 1-6),
`mem_summary.py` (check 7). Evidence goes to `RUN=.../run-2026-12-<dd>/` on /data (the worktree is on /data).
Two choices in it, for the planner to confirm with the sha:
- **Project `-p platform`.** This worktree's directory name would make a new project with new, empty volumes. `-p platform`
  reuses the platform_* volumes of the 11-11/11-12 runs, so redis 8.12 really opens the 8.10.3 AOF (the ticket's
  durable-state line) and no volume is created. It also overwrites the `platform-backend` image with the rebuild.
- **Secrets.** `docker/secrets/` is gitignored and absent here; step 0 makes a gitignored symlink
  `docker/secrets -> ../../platform/docker/secrets` (that worktree has grafana_admin_password, ntfy_topic, ntfy_token;
  names listed, contents never read, never copied). The symlink is removed after the run and the record says so. If the
  platform worktree is gone on run day (it is on the owner's delete list), stop and report to platform-planner.
Both confirmed by platform-planner 2026-12-04.

0. `source run-plan/env.sh` with RUN set; `mkdir -p $RUN`; symlink as above. Gate reads into `$RUN/preflight.txt`:
   `df -h / /data/docker /data/containerd`, `docker info` root, MemAvailable (>= 3.5 GB), `docker ps` of other projects,
   no pytest or measurement process on the host. Any start rule failing: stop, report.
1. `MIN_AVAIL_MIB=999999 tools/loadtest/stack_guard.sh $RUN dry` -> `guard_dry.txt` must show `WOULD DOWN`; then
   `MAX_DISK_PCT=1 DISK_PATHS=/data tools/loadtest/stack_guard.sh $RUN dry` must show a disk `WOULD DOWN` (proves the disk path).
2. `$DC pull redis ntfy redis-exporter grafana loki alloy prometheus tempo node-exporter docker-socket-proxy` -> `pull.txt`.
3. `$DC build backend ai_worker` -> `build.txt` (image dates recorded).
4. `df` again -> `df_after_pull.txt`; any filesystem at 85 % or more: don't start, report.
4a. Read-only copy of `platform_redis_data` before `up` (lead-planner, 2026-12-04: main keeps 8.10.3 until the PR merges,
   and an 8.12 -> 8.10.x read-back isn't documented). First confirm no container of project `platform` is running
   (`docker ps --filter label=com.docker.compose.project=platform` empty), so the AOF is at rest. Then, with
   `BK=/data/vboxuser/platform-backups/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF` (on /data, outside
   the git tree): `mkdir -p $BK`;
   `docker run --rm --entrypoint tar -v platform_redis_data:/d:ro -v $BK:/o redis:8.12.0-alpine@sha256:5af80107c1eeecb484a2269b80a26d12bfa6521787da4663bd9f19f60a163483 -C /d -czf /o/redis_data_before.tgz .`
   The image is the one the step-2 pull already made local (it has tar; no extra pull). `--entrypoint tar` keeps
   docker-entrypoint.sh from running; the real volume is mounted read-only at /d, off the image's `VOLUME /data`, whose
   anonymous volume `--rm` removes. The tarball is owned by root (the container's user); left as is.
   Then `tar -tzvf` (list only, contents not printed beyond names and sizes), `sha256sum` and `stat -c %s` of the
   tarball -> `$RUN/redis_backup.txt` with the image used, the path, sha256 and size only. `df` again into the same
   file; 85 % or more: don't start, report. The tarball holds real redis data: it is never committed, never copied into
   stored_artifacts, and never deleted by me (deletes are the user's).
5. Start the guard in real mode (setsid, its own log) with env.sh's settings: MIN_AVAIL_MIB 1500, MAX_SWAP_MIB 7500,
   MAX_DISK_PCT 85, DISK_PATHS "/ /data/docker /data/containerd", COMPOSE_ARGS "-p platform --profile observability".
6. `$DC up -d $SERVICES` -> `up.txt` (12 services, no watchdog, no frontend); start `sampler.sh` (setsid).
7. After about 3 min (Grafana first start, Alloy first push): `checks.sh all`. Checks 1-6 as in the ticket's Run plan.
   A red check: `touch $RUN/guard.stop $RUN/sampler.stop`, `$DC down` (no -v), report to platform-planner, change nothing.
8. About 12 min in: `checks.sh 5` and `checks.sh 3` again (Loki still accepts; ai_worker still healthy), `docker stats --no-stream`.
9. At 15 min (never past 30): `touch $RUN/sampler.stop`, `python3 run-plan/mem_summary.py $RUN/cgroup_mem.csv > $RUN/memory_summary.txt`
   (check 7), `$DC down` (no -v, scoped to project platform) -> `down.txt`, `touch $RUN/guard.stop`, `df` and
   `docker volume ls` -> `end_state.txt`, remove the secrets symlink.
10. Record `docs/runbooks/records/2026-12-<dd>-compose-image-bumps.md` in the 11-11 shape, fix `DD` in the exporter comment,
    raise a `mem_limit` only if check 7 measures one over its limit.

## Test Summary
- **Live run (observed, 2026-12-04, up 16:56:20Z, down 17:11:39Z, 15 min 19 s; GO #1045 issuecomment-7418104246; record
  `docs/runbooks/records/2026-12-04-compose-image-bumps.md`, evidence `agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/run-2026-12-04/`):**
  all seven checks passed and stack_guard never triggered (min MemAvailable 4814 MiB, max swap 2054 MiB, disk 67/70/70 %).
  1 validated: all 5 running image ids equal the pins. 2: `redis_instance_info{redis_version="8.12.0"}` 1, `redis_up` 1.
  3: redis 8.12.0 loaded the 8.10.x AOF in place; ai_worker healthy, `sim_stream_consumer_up 1.0`, group lag 0, entries-read
  118633 -> 125926; `appendonly yes`. 4: 10 of 10 targets up; Grafana 11 rules health ok, no lastError. 5: 355 pushes all 204,
  3035 entries sent, 0 dropped, Loki returns streams. 6: ntfy anon publish 403, anon read 403, token publish 200.
  7: no container over its limit (alloy 90 %, grafana 85 % of limit on anon + active_file, as on 11-11); no mem_limit change.
- Redis copy before `up`: `/data/vboxuser/platform-backups/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/redis_data_before.tgz`,
  sha256 31b6fe16930e539df10843f795ea8facb1ad145a8ee0b0fa1366264a998c419a, 2633079 bytes (outside git, kept).
- Script defects found during the run, both fixed or recorded: `env.sh` did not export `WT` (first `checks.sh` call stopped
  before any check; fixed, re-run at 16:57:08Z); the pre-check wait read `16:59:30` as local time, so the first checks ran
  50 s after `up` (re-runs of 3, 4, 5 at 17:08Z cover the settled stack).
- **validated:** `docker compose --profile observability config -q` parses; compose hygiene, repo-root and platform-domain tests: 21 passed.

## Files Changed
- `compose.yaml`: five image pins; the redis, redis_exporter and ntfy comments.
- `docs/runbooks/records/2026-12-04-compose-image-bumps.md`: the record.
- `agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/`: `run-plan/` scripts and `run-2026-12-04/` evidence.

## Completion Summary
Done 2026-12-04. The five #1038 image bumps are in compose.yaml with verified index digests and updated comments, and one
15-minute live run on ubuntu proved them together: all seven checks green, no mem_limit change, stack_guard never
triggered (record docs/runbooks/records/2026-12-04-compose-image-bumps.md). Supersedes Dependabot #1038, which closes
when this PR merges (user). Left open, stated in the record: no 8.12 -> 8.10.x read-back was tried; the revert goes to
8.10.4 or later with the pre-run copy of platform_redis_data. Watch items as on 11-11: alloy 90 % and grafana 85 % of
their limits on anon + active_file.
