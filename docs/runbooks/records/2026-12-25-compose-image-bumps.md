---
status: active
layer: platform
authority: P2
audience: agent
tags: [platform, observability]
---

# Compose image bumps with Grafana 13.4 and redis 8.12.2 proven on the observability stack (2026-12-25)

**Label: running locally** (VM host ubuntu). Ticket: `TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF` (replaces Dependabot #1196). The same run proves `TCK-20261020-DISK-FILL-ALERT-TUNING` and `TCK-20261224-COMPOSE-PROJECT-NAME-IS-PLATFORM`. Raw files: `agent-working/stored_artifacts/TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF/run-2026-12-25/` (run 2 under `run2/`). Kit: `.../run-plan/`.

## 1. Result in one paragraph
Run 2 passed checks 1-9, and step 10 then removed the seven replaced pins. redis 8.12.2 opened the existing AOF, ai_worker kept consuming `simulation:events` with lag 0, redis_exporter v1.100.0 reads redis 8.12.2, Loki accepted every push from Alloy, ntfy v2.38.4 still denies anonymous access, and Grafana 13.4.0 started healthy with all 11 rules `ok`. No container was OOM-killed or restarted, `stack_guard.sh` never triggered, and no `mem_limit` changed. Run 1 stopped red at check 5 because the kit lacked its JSON probe; nothing was wrong with the stack.

## 2. What changed
Seven pins in `compose.yaml`, each `tag@sha256:<multi-arch index digest>`: redis 8.12.0 to 8.12.2, Prometheus v3.16.0 to v3.17.0, ntfy v2.38.3 to v2.38.4, redis_exporter v1.99.0 to v1.100.0, Grafana 13.3.2 to 13.4.0, Alloy v1.22.0 to v1.23.0, Tempo 3.1.1 to 3.1.2. The comments next to them name the new versions. The release notes needed no config, redis-py or `src/` change (ticket Implementation Notes). Also: `compose.yaml` now sets `name: platform`, and `DiskWillFillIn24h` returns nothing while a mount has 25 percent or more free.

## 3. The runs (12 services, profile observability, project `platform`)
backend, redis, ai_worker, prometheus, grafana, loki, alloy, docker-socket-proxy, node-exporter, ntfy, redis-exporter, tempo. Left out: watchdog, frontend.

| Run | Up | Down | Outcome |
|---|---|---|---|
| 1 | 08:52:56Z | 08:56:40Z | Red at check 5: the services write plain text, so no stream carried `level` or `component`. The kit lacked the JSON probe that the 2026-10-28 record used (platform-planner ruled it in). Stopped and taken down, nothing changed. |
| 2 | 09:26:17Z | 09:41:42Z | About 15 minutes. Checks 1-9 passed with the probe. |

- **Gate (observed, `gate.txt`).** Run 1 started when it held at 08:49:01Z; no load waiver was used. Earlier reads from 04:53Z to 06:59Z did not hold.
- **Project name (validated).** `docker compose config` from the worktree prints `name: platform` with no `-p`.
- **Disk, `/data` in GiB (observed).** Start of run 1 72.60; after step 0a (seven untagged old images removed by id) 69.49; end of run 1 74.10; start of run 2 74.11; before step 10 74.22; after step 10 70.78 (about 3.45 freed). `df` Use% was 80 at most after the pulls and the build, under the 85 stop line.
- **Run 2 started at 74.11 GiB, over the ticket's 73.98 line after step 0a.** The 73.98 GiB line budgets 6 GB for pulls and builds; run 2 needed neither, so a 74.11 start left the run far under the 85 % stop line (df 80 % at most). lead-planner and platform-planner gave 76.31 GiB, the pre-0a figure; the guard stayed at 85 % throughout.
- **Guard (observed).** Dry mode first: a memory `WOULD DOWN` and a disk `WOULD DOWN` (`guard_dry.txt`). Real mode in both runs with MIN_AVAIL_MIB 1500, MAX_SWAP_MIB 7500, MAX_DISK_PCT 85: no trigger. Lowest MemAvailable 4191 MiB (run 1) and 4046 MiB (run 2); highest swap 3858 and 3730 MiB.
- **Images.** `platform-backend` and `platform-ai_worker` were rebuilt from the merged branch (`build.txt`, 661 MB each). The old untagged backend and ai_worker images were already gone after the build, so step 10 had only the seven pins to remove.
- **Redis copies before `up` (observed).** In `/data/vboxuser/platform-backups/TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF/`, outside git and never committed: `redis_data_before.tgz` (only 8.12.0 had written the AOF; sha256 `42231ce675bea18cdea2ff6f3d32fb30423f1cb885ecb1d53cc77846b55f435a`) and `redis_data_before_run2.tgz` (sha256 `877f7f61cf1e5f640b02f105d96e7d71f994c2fcab67ba3e784c40918a5aef30`).

| # | Check | Label | Result |
|---|---|---|---|
| 1 | Running image ids equal the 10 pins | validated | All `MATCH` in both runs (`checks_1`). |
| 2 | Exporter reads redis 8.12.2 | observed | `redis_instance_info{redis_version="8.12.2"}` = 1, `redis_up` = 1. |
| 3 | ai_worker, stream group, AOF | observed | Healthy, 0 restarts, `sim_stream_consumer_up 1.0`. `XINFO GROUPS simulation:events`: pending 0, lag 0; entries-read 138553 at 09:29Z and 140353 at 09:38Z. `appendonly yes`, `aof_last_write_status:ok`. Run 1 is the open of an AOF written by 8.12.0; run 2 opens one that 8.12.2 wrote. |
| 4 | Prometheus targets, WAL, Grafana | observed | 10 of 10 up; the WAL replayed on the existing TSDB. 4 groups, 11 rules, health `ok`, no `lastError`. Datasources Loki, Prometheus, Tempo; dashboards `api-v1`, `sim-v2`. |
| 5 | Loki accepts Alloy's pushes | observed | 424 push requests at 09:38Z, all 204; `loki_write_sent_entries_total` 1702; dropped 0 for every reason. The probe stream's labels are `container`, `job`, `level`, `component` (plus Loki's own `service_name`, `detected_level`), with no tick or message label. 11 containers had lines at the 3-minute read, 8 at the 12-minute read (three log only at start). |
| 6 | ntfy v2.38.4 deny-all | observed | Anonymous publish **403**, anonymous read **403**, Grafana token publish **200**. |
| 7 | Memory | observed | Section 4. |
| 8 | Grafana 13.4 start | observed | Healthy, 0 restarts, HTTP listening about 4.5 s after start; the Assistant Onboarding app plugin registered. One `level=error` line: the `provisioning/plugins` directory is missing. |
| 9 | DiskWillFillIn24h | observed | Section 5. |

## 4. Memory (run 2, sampler every 10 s, 86 samples per container; MiB)
| service | limit | anon max | anon + active_file max | % of limit | memory.current max |
|---|---|---|---|---|---|
| alloy | 384 | 69.1 | 378.9 | 99 | 383.9 |
| grafana | 1024 | 253.6 | 974.7 | 95 | 1022.6 |
| loki | 512 | 110.7 | 199.1 | 39 | 269.8 |
| prometheus | 512 | 100.9 | 167.4 | 33 | 198.0 |
| redis | 256 | 5.9 | 74.7 | 29 | 76.8 |
| redis-exporter | 32 | 10.7 | 16.3 | 51 | 21.9 |
| ntfy | 96 | 26.3 | 70.2 | 73 | 85.0 |
| tempo | 512 | 40.7 | 137.7 | 27 | 152.1 |
| backend, ai_worker | | all under 20 % | | | |
| node-exporter | 32 | 7.3 | 23.4 | 73 | 29.0 |
| docker-socket-proxy | 64 | 18.7 | 36.2 | 57 | 38.6 |

No OOM kill and no restart, and none is over its limit, so no `mem_limit` changes. alloy and grafana are close on anon + active_file while their anon is low (on 2026-12-04: alloy 345.1 with anon 76.9, grafana 865.4 with anon 292.7); the rest is file pages the kernel can reclaim. The long-run re-measure that judges them on anon is held in `TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON`.

## 5. DiskWillFillIn24h
- Grafana loaded the guarded expression, health `ok`. Run 1: state Pending (both mounts about 20 percent free, under the guard, and the pull and build had just run). Run 2: inactive.
- At 09:29Z both mounts were 20-21 percent free, so the guarded query returned the same series as the unguarded one. Controls: bound 10 returned nothing, bound 101 returned both mounts. A synthetic falling series stayed negative and was kept by the guard (run 2; run 1's synthetic query failed with no data in its reply).
- The oldest `node_filesystem` sample kept was 08:53:29Z, so the 2026-10-19 range cannot be replayed.
- **Limit.** Today both mounts are about 20 % free, so the 25 % guard suppresses nothing and a build burst can still make the rule Pending (run 1). The guard is proven only by the bound-10/bound-101 controls and the synthetic series; the 10-19 range cannot be replayed. That is intended: under 25 % free a fast fill is worth an alert. The guard's job is to stop alerts when the disk has room.

## 6. Not covered
- A downgrade read-back: nothing shows that redis 8.12.0 can read the AOF 8.12.2 has now written. The copies above are the way back (ticket Revert Path; ask first).
- No fire test: check 6 covers auth only.
- Grafana now holds 2 access tokens for user `grafana` (the old one and run 1's); removing the old one is the owner's decision. The Grafana admin password was reset. Secret values live only in `/data/vboxuser/platform-secrets`; no evidence file contains one.
- The containers of other projects were not touched; `down` removed no volume (all 6 `platform_*` volumes kept).
