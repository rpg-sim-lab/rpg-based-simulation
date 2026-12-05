---
status: active
layer: platform
authority: P2
audience: agent
tags: [platform, observability]
---

# Compose image bumps with redis 8.12 proven on the observability stack (2026-12-04)

**Label: running locally** (VM host ubuntu). Ticket: `TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF` (supersedes Dependabot #1038). Raw files: `agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/run-2026-12-04/`. Run plan and scripts: `.../run-plan/` at 2a6b85106. Owner go: #1045 issuecomment-7407581962; GO for this run: #1045 issuecomment-7418104246 (lead-planner, ubuntu).

## 1. Result in one paragraph
All seven checks passed, and nothing stopped the run. redis 8.12.0 opened the existing 8.10.x AOF in place, ai_worker kept consuming `simulation:events` with lag 0, redis_exporter v1.99.0 reads redis 8.12.0, Loki accepted every push from Alloy, and ntfy v2.38.3 still denies anonymous access. The stack was up 15 minutes 19 seconds (up 16:56:20Z, down 17:11:39Z), and `stack_guard.sh` never triggered. No `mem_limit` changes.

## 2. What changed
Five pins in `compose.yaml`, each `tag@sha256:<multi-arch index digest>`, read with `docker buildx imagetools inspect` on 2026-12-04 and equal to #1038's: `redis:8.12.0-alpine` (`sha256:5af80107...3483`), `binwiederhier/ntfy:v2.38.3` (`sha256:874299b2...ea51`), `oliver006/redis_exporter:v1.99.0` (`sha256:2c0cdc24...ebad`), `grafana/grafana:13.3.2` (`sha256:81556409...5101`), `grafana/loki:3.7.11` (`sha256:4c86f2ad...781e`). The redis, redis_exporter and ntfy comments name the new versions. Release notes were read for all five, redis 8.12 in full; none needed a config, redis-py or `src/` change (details in the ticket's Implementation Notes).

## 3. The run (12 services, profile observability, project `platform`)
backend, redis, ai_worker, prometheus, grafana, loki, alloy, docker-socket-proxy, node-exporter, ntfy, redis-exporter, tempo. Left out: watchdog, frontend. `-p platform` reused the platform_* volumes of the 11-11 and 11-12 runs, so redis started on its existing data. `docker/secrets` was a gitignored symlink to the `platform` worktree's copy for the run; it was removed afterwards (`end_state.txt`). No secret value appears in any evidence file (counted with `grep -F`, 0 files per secret).

- **Disk and memory gates (observed).** Start (`preflight.txt`, 16:53:32Z): `/` 67 %, `/data` 66 % with 33G free (Docker root `/data/docker`, containerd root `/data/containerd`, volumes under `/data/docker/volumes`), MemAvailable 5299 MiB, no platform container running. After pulls and the build (`df_after_pull.txt`): `/data` 70 %, 29G free. After the redis copy: unchanged.
- **Guard (observed).** Dry mode first (`guard_dry.txt`): a memory `WOULD DOWN` (MIN_AVAIL_MIB 999999) and a disk `WOULD DOWN` (MAX_DISK_PCT 1 on /data). Real mode for the whole run with MIN_AVAIL_MIB 1500, MAX_SWAP_MIB 7500, MAX_DISK_PCT 85, DISK_PATHS `/ /data/docker /data/containerd` (`guard.txt`): no trigger, lowest MemAvailable 4814 MiB, highest swap 2054 MiB, disk 67/70/70 % throughout.
- **Images.** Ten pulled (`pull.txt`); `platform-backend` and `platform-ai_worker` rebuilt from 2a6b85106 because the old image predated the last `src/` commit (`build.txt`, 656 MB each).
- **Redis copy before `up` (observed, `redis_backup.txt`).** `docker run --rm --entrypoint tar -v platform_redis_data:/d:ro` with the pinned `redis:8.12.0-alpine` image, with no platform container running. Output `/data/vboxuser/platform-backups/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/redis_data_before.tgz`, sha256 `31b6fe16930e539df10843f795ea8facb1ad145a8ee0b0fa1366264a998c419a`, 2633079 bytes, owned root:root, outside the git tree; it holds `appendonlydir/` (base rdb from 2026-10-26, incr aof 35.9 MB from 2026-11-13, manifest) and `dump.rdb`. Kept; never committed.

| # | Check | Label | Result |
|---|---|---|---|
| 1 | Running image ids equal the 5 pins | validated | All 5 `MATCH` (`checks_1_images.txt`). |
| 2 | Exporter reads redis 8.12 | observed | `redis_instance_info{redis_version="8.12.0"}` = 1, `redis_up` = 1 (`checks_2`). |
| 3 | ai_worker, stream group, AOF | observed | ai_worker healthy, 0 restarts, `sim_stream_consumer_up 1.0`. `XINFO GROUPS simulation:events`: group `observatory:consumers`, 6 consumers, pending 0, lag 0; entries-read 118633 at 16:57Z and 125926 at 17:08Z, so the worker kept consuming on 8.12. `appendonly yes`, `aof_last_write_status:ok`. Redis log: `Loading RDB produced by version 8.10.2`, base and incr AOF loaded in 0.46 s, `Ready to accept connections`. (`checks_3_*`). |
| 4 | Prometheus targets and Grafana rules | observed | 10 of 10 up: ai_worker, alloy, grafana, loki, node-exporter, ntfy, prometheus, redis, rpg-backend, tempo. Grafana: 4 groups, 11 rules, all health `ok`, no `lastError`, all inactive at both reads (`checks_4_*`). |
| 5 | Loki accepts Alloy's pushes | observed | At 17:08Z: 355 push requests, all status 204; `loki_write_sent_entries_total` 3035; dropped 0 for every reason. Loki query, last 10 minutes: 12 streams returned (the 1000-entry query limit was reached), from 10 containers at the 16:57Z read (`checks_5_*`). |
| 6 | ntfy v2.38.3 deny-all | observed | Anonymous publish **403**, anonymous read **403**, Grafana write-only token publish **200**. Credentials over stdin, topic never printed (`checks_6`). |
| 7 | Memory | observed | Section 4. |

## 4. Memory (sampler every 10 s, about 14 minutes, 83-84 samples per container; MiB; judged on anon + active_file)
| service | limit | anon max | anon + active_file max | % of limit | memory.current max |
|---|---|---|---|---|---|
| redis | 256 | 6.0 | 59.1 | 23 | 77.0 |
| redis-exporter | 32 | 9.8 | 15.3 | 48 | 22.1 |
| ntfy | 96 | 24.3 | 31.2 | 33 | 81.3 |
| grafana | 1024 | 292.7 | 865.4 | 85 | 1023.9 |
| loki | 512 | 117.7 | 127.6 | 25 | 277.1 |
| alloy | 384 | 76.9 | 345.1 | 90 | 383.8 |
| ai_worker | 512 | 53.5 | 57.0 | 11 | 72.8 |
| backend, prometheus, tempo, node-exporter, docker-socket-proxy | | all under 40 % of their limits | | | |

No container was OOM-killed or restarted (`stats_at_12min.txt`). None is over its limit, so no `mem_limit` changes. Two to watch, as on 11-11: alloy at 90 % of its 384m on anon + active_file (its anon is 77 MiB; the rest is file pages the kernel can reclaim), and grafana at 85 % (anon 293 MiB). Full table: `memory_summary.txt`; raw samples: `cgroup_mem.csv`.

## 5. Not covered
- A downgrade read-back: nothing here shows that redis 8.10.x can read the AOF that 8.12.0 has now written to `platform_redis_data`. If a revert is needed, use redis 8.10.4 or later and the copy above (ticket Revert Path; ask first).
- No fire test: the ntfy delivery path was proven on 11-11; check 6 covers auth only.
- The first checks ran 50 seconds after `up`, not about 3 minutes as planned: the wait loop read `16:59:30` as local time (+07) and passed at once. The 17:08Z re-runs of checks 3, 4 and 5 cover the settled stack. Also, `env.sh` did not export `WT`, so the first `checks.sh` call stopped before checking anything; fixed in `env.sh` and re-run at 16:57:08Z.
- 9 containers from other projects were running on the host and were not touched; `down` was scoped to project `platform` and removed no volume (`down.txt`, `end_state.txt`: all 6 platform_* volumes kept). End: `/` 67 %, `/data` 70 % (29G free), MemAvailable 5910 MiB.
