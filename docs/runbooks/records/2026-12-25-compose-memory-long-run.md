---
status: active
layer: platform
authority: P2
audience: agent
tags: [platform, observability]
---

# Compose memory limits over a 63-minute run (2026-12-25)

**Label: running locally** (VM host ubuntu). Ticket: `TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON`. Judged by
[memory-limits.md](../memory-limits.md). Raw files:
`agent-working/stored_artifacts/TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON/run-2026-12-25/`. Kit: `.../run-plan/`.

## 1. Result
**No `mem_limit` changed.** Every limit is at least 1.5 x the service's anon peak (lowest: redis_exporter at 2.86 x),
`oom_kill` stayed 0 for every container, and none restarted. alloy (5.41 x) and grafana (3.83 x) reached their limits
with file cache, as on the shorter run of the same day.

## 2. The run
- **Stack (observed).** 12 services, profile observability, project `platform`, plus the JSON probe container. Images as
  pinned on main; no pull and no build, so backend and ai_worker are the build from `4994068d2`
  ([image bumps record](2026-12-25-compose-image-bumps.md)).
- **Times (observed).** Up 12:39:49Z, down 13:43:13Z (63 minutes), without `-v`; the six `platform_*` volumes are kept.
  Sampled 12:39:49Z to 13:42:41Z, 359 samples per service (about every 10.5 s).
- **Gate (observed).** Held at 12:39:21Z with the load waiver: MemAvailable 4933 MiB, load 1.72 (falling from 4.23), 86 %
  idle, no pytest, `/data` 79 % used.
- **Load (observed).** Light: every 3 minutes both dashboards and one Prometheus and one Loki query through Grafana (21
  rounds, every call 200), and the probe's one JSON line every 2 s. The engine ran as it does by default in the stack.
- **Guard (observed).** Dry mode showed `WOULD DOWN` for memory; real mode did not trigger. Lowest MemAvailable
  2949 MiB, highest swap 4098 MiB, `/data` and `/` 79 % throughout.

## 3. Memory (observed; MiB)
"Cache share" is `active_file` as a part of anon + active_file at that column's peak. `max` is the `memory.events` count
at the first and last sample.

| service | limit | anon peak | limit / anon | anon + active_file peak | cache share | memory.current peak | max first / last | oom_kill |
|---|---|---|---|---|---|---|---|---|
| alloy | 384 | 71.0 | 5.41 | 290.1 | 78 % | 382.0 | 1580 / 1580 | 0 |
| grafana | 1024 | 267.5 | 3.83 | 808.2 | 67 % | 1023.9 | 0 / 543 | 0 |
| backend | 1024 | 172.4 | 5.94 | 173.3 | 1 % | 318.8 | 0 / 0 | 0 |
| loki | 512 | 143.9 | 3.56 | 175.6 | 61 % | 305.6 | 0 / 0 | 0 |
| prometheus | 512 | 109.8 | 4.66 | 190.1 | 57 % | 210.0 | 0 / 0 | 0 |
| ai_worker | 512 | 53.6 | 9.55 | 57.3 | 30 % | 76.7 | 0 / 0 | 0 |
| tempo | 512 | 42.6 | 12.02 | 139.6 | 73 % | 154.7 | 0 / 0 | 0 |
| ntfy | 96 | 24.9 | 3.86 | 53.4 | 60 % | 83.2 | 0 / 0 | 0 |
| docker-socket-proxy | 64 | 18.8 | 3.40 | 36.4 | 48 % | 38.5 | 0 / 0 | 0 |
| redis_exporter | 32 | 11.2 | 2.86 | 19.6 | 43 % | 22.8 | 0 / 0 | 0 |
| node-exporter | 32 | 7.6 | 4.21 | 22.3 | 69 % | 28.8 | 0 / 0 | 0 |
| redis | 256 | 5.9 | 43.39 | 76.2 | 92 % | 77.2 | 0 / 0 | 0 |

`high` and `oom` were 0 everywhere. alloy's 1580 `max` events had all happened by the first sample, at start; grafana's
543 came after its first sample and had stopped moving by 12:47Z.

The ticket is about alloy and grafana; the other rows are recorded for reference and all pass the rule too.

## 4. Not covered
- One hour under light load. A heavier load (dashboards over long ranges, high log volume) was not run.
- The first sample is taken after `compose up` returns, so the earliest seconds of each container are seen only through
  the cumulative `memory.events` counts.
- Loki's push results were not re-checked in this run (see the image bumps record, check 5).
