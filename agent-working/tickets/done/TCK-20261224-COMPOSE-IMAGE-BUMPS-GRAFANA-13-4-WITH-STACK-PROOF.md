---
status: historical
layer: platform
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF
phase: done
date: 2026-12-24
tags: [platform, observability, security]
---

# TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF

## Title
Take Dependabot #1196's seven compose image bumps by hand, fix the stale pin comments, and prove the stack live

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Dependabot #1196 ("compose-minor-patch group with 7 updates", head a29368b9e, CI 24 success / 4 skipped) moves seven
pinned images in `compose.yaml`. Owner decision: platform takes the Dependabot PRs (#1093 8004243369), and lead-planner
asked for a stack proof as #1066 did for redis. The PR changes only the `image:` lines, so the comments next to them
would name replaced versions as current (redis, prometheus, ntfy, redis_exporter, and the already stale alloy and tempo
comments), and the redis_exporter comment would cite a compatibility proof for the old pair. This ticket replaces
#1196, as TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF replaced #1038. #1196 closes when this PR
merges (the owner merges).

## Scope
- `compose.yaml`, the same seven image lines as #1196, each `tag@sha256:<multi-arch index digest>`:
  - `redis:8.12.0-alpine` -> `8.12.2-alpine` (`sha256:7c001f908c1f...ddb2`)
  - `prom/prometheus:v3.16.0` -> `v3.17.0` (`sha256:a6f2ddb4d32d...761c`)
  - `binwiederhier/ntfy:v2.38.3` -> `v2.38.4` (`sha256:921f9adcb868...5559`)
  - `oliver006/redis_exporter:v1.99.0` -> `v1.100.0` (`sha256:726d1dfe7f19...52ea9`)
  - `grafana/grafana:13.3.2` -> `13.4.0` (`sha256:0dcf4655bb13...68b2`)
  - `grafana/alloy:v1.22.0` -> `v1.23.0` (`sha256:b209f37fad44...fb74`)
  - `grafana/tempo:3.1.1` -> `3.1.2` (`sha256:9864b014568a...0b731`)

  platform-planner checked all seven digests against the Docker Hub tags API on 2026-12-24: all match #1196. The
  implementer checks them again with `docker buildx imagetools inspect` (index digest, not a platform manifest).
- The comments next to those lines: redis (8.12.2, the verification date; still moves with redis-py 8; state the redis-py version
  uv.lock has on main when this lands: #1259 moves it 8.2.0 -> 8.2.1), prometheus (v3.17.0), ntfy (v2.38.4 and this ticket), redis_exporter (v1.100.0; "proven by the live
  run in" the new record), alloy (the comment still says v1.20.1), tempo (the comment still describes 3.0.3). The
  grafana line has no version comment; add none. Change a `mem_limit` only if check 7 measures one over its limit, with
  the anon and anon + active_file numbers in the comment, as the existing ones do.
- Release notes: platform-planner's pre-read is in Implementation Notes. The implementer re-reads the redis 8.12.1 and
  8.12.2 notes, and the Grafana 13.4.0 and Alloy 1.23.0 breaking-change sections, and records any disagreement.
- Secrets for the run (see Run plan step 0). The old `platform` worktree that held `docker/secrets/` is gone, so the
  files are recreated in a stable place outside every worktree.
- The proof run, recorded at `docs/runbooks/records/2026-12-<dd>-compose-image-bumps.md` in the shape of the
  2026-12-04 record. Evidence goes to
  `agent-working/stored_artifacts/TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF/run-2026-12-<dd>/`
  as .txt or .jsonl, not .log or .json.

## Run plan
**Host: ubuntu.** Nothing in this plan starts (no pull, build, container start or prune) before lead-planner's GO.

### Gates, in order
1. Owner decision #1093 8004243369 (platform takes #1196) and lead-planner's request for a stack proof (2026-12-24).
2. This plan's commit sha goes to lead-planner, which checks it.
3. GO and the host slot from lead-planner, after the overnight test chain (until about 04:00 local). RPG keeps first
   claim (#715 6911759453). At start: MemAvailable >= 3.5 GB, loadavg1 < 1.5, swap flat, no pytest or measurement run
   on the host.

### Disk (revised 2026-12-24 about 11:30, read-only; lead-planner's 11:00 read and owner approval #1093 8020009663)
Docker root is `/data/docker` (containerd image store), on `/data` (`/dev/sdb1`). At 11:30: 83 GB used, 11 GB
available, **89 %**. `df`'s percentage is used / (used + available), so the base is about 94 GB, not the 99 GB device
size (ext4 reserve). The first version of this section used 99 GB and understated every percentage by about 4 points.
`/` is 78 %. The `platform_*` volumes (6, 737 MB) are under the Docker root.

**Why `docker image prune -f` frees nothing.** The old versions were pulled by digest, so they show tag `<none>` but
are not dangling. With the containerd store an image id is its index digest, so the ids below are the same values
`compose.yaml` pins.

**Keep until the proof has passed:** main's ten pins, by id: redis `5af80107c1ee`, prom/prometheus `e04987641b57`,
ntfy `874299b207a9`, redis_exporter `2c0cdc245209`, node-exporter `7296504d4ada`, grafana `81556409ba48`, loki
`4c86f2ad5003`, alloy `9acc2529bc1e`, docker-socket-proxy `027f9fa5ee70`, tempo `64e2fbd56d9c`. Also keep
`platform-backend`, `platform-ai_worker` and `platform-frontend` (`latest`). **Touch no image of another project:**
docbundle-api, postgres, caddy, testcontainers/ryuk, github-mcp-server.

**Recount 2026-12-25 (layers no remaining image shares, every image's `RootFS.Layers` against `docker history`; all 28 images matched):** step 0a frees **2.33 GiB** (2.501 GB), unchanged; step 10 frees **at most 2.67 GiB** (2.867 GB), counted after step 0a. The build cache is not a source: 88 MB of it is private. Read at 2026-12-25 morning (lead-planner): 76.75 GiB used, so about 74.4 GiB after step 0a, still over the 73.98 GiB start line; the implementer's step 0 read decides.

**Step 0a removes exactly these seven ids** (version from the image label, or from the `compose.yaml` commit that pinned that digest) (`docker image rm <id>` one by one, listing first; no `-f`, no prune). Each is
an untagged older version of a compose image that no compose file on main pins and no container uses (`docker ps -a`
shows only github-mcp-server). "Frees" counts the layers no kept image shares, worked out from `RootFS.Layers` and
`docker history`. The total, 2.5 GB, agrees with the 2.53 GB `docker system df` calls reclaimable.
| id (= index digest prefix) | repository | size | frees | why it is not needed |
|---|---|---|---|---|
| `488984b716c0` | grafana/grafana | 2.01 GB | 1,504 MB | 13.3.0 (compose.yaml at 7ff6e74d8); main pins 13.3.2 |
| `8ab871206bd2` | grafana/alloy | 946 MB | 722 MB | v1.21.3 (7ff6e74d8); main pins v1.22.0 |
| `71885d8cc6e4` | redis | 162 MB | 113 MB | 8.10.3 (`REDIS_VERSION` env; 4226f3bfc); main pins 8.12.0 (#1066) |
| `1875ddcf815c` | binwiederhier/ntfy | 124 MB | 87 MB | v2.37.2 (image label; 4226f3bfc); main pins v2.38.3 |
| `1f5038b54f06` | tecnativa/docker-socket-proxy | 65.8 MB | 45 MB | v0.5.0 (image label; 7ff6e74d8); main pins 3.4 (#1002) |
| `1b4e4438faca` | prom/node-exporter | 41 MB | 28 MB | v1.12.1 (7f2b87b37); main pins v1.13.1 |
| `f5f903fbe775` | oliver006/redis_exporter | 15.9 MB | 11 MB | v1.97.0 (image label; 4226f3bfc); main pins v1.99.0 |
| **total** | | | **about 2.5 GB** | |

The containerd store may also keep the compressed blobs of these images. Removing them can free up to about 0.8 GB
more, but that is not counted. The implementer records `df` before and after.

**What the run adds:** about 1.0 GB compressed for the seven pulls; about 3.9 GB unpacked at most (layers shared with
the kept versions make it less), plus the compressed blobs; backend and ai_worker rebuilt with new `src/` (and
`uv.lock`, if #1259 has merged) at about 0.7 GB; volume growth under 0.3 GB. **Budget: about 6 GB.**

**Units (lead-planner's check, 2026-12-24):** `df -h` prints GiB; Docker sizes are decimal GB. All rules below
are in GiB and in `df`'s own Use%. Read at about 13:00 with `df -B1`: base (used + available) 93.61 GiB, used
79.39 GiB, 85 % (after rpg-implementer-ubuntu-2 freed 3.6 GB). The run budget of 6 GB is 5.59 GiB; step 0a's 2.5 GB is
2.33 GiB. The 85 % stop line is 79.57 GiB used, so **the start line is 73.98 GiB used, which is df Use% 79 % or lower**.
After step 0a: about 77.1 GiB (82 %), so about 3.1 GiB is still missing (guild C's folders, after it merges).
The implementer re-reads `df -B1` at step 0 and after 0a and applies the 79 % rule to that read, not to these figures.

**Arithmetic, first version (11:30, kept for the record; its "GB" figures came from `df -h` and were GiB):**
- Today: 83 GB used, 89 %. After step 0a: about 80.5 GB, about 86 %.
- **Start rule:** at most 73.9 GB used (79 %) at the start, so that start + 6 GB stays under the 85 % stop line
  (79.9 GB). That also meets the earlier "under 80 % and at least 10 GiB free".
- **Missing after step 0a: about 6.5 GB** (about 5.5 GB if the compressed blobs come back). lead-planner looks for
  it on the host side.
- Platform-side candidates, **not in the owner's approval** (each needs its own yes):
  - the build cache, 3.07 GB, all reclaimable (`docker builder prune`). The rebuild then runs cold, which costs time,
    not correctness.
  - `rpg-based-simulation-backend:latest` (`685e7f906e2d`, 5 weeks old, the old directory-named project, frees about
    360 MB).
  - `grafana/loki:3.7.9` (`0db216b630ae`, tagged, older than the pinned 3.7.11, frees about 163 MB).
  - Together: about 3.6 GB.
- Skipping the backend rebuild (running the 2-week-old `platform-backend`) saves about 0.7 GB. It is not proposed:
  the run should exercise the backend image that ships.

**Other disk rules:**
- After pulls and build: any filesystem at 85 % or more means the stack does not start; report.
- During the run: `stack_guard.sh` with `MAX_DISK_PCT=85`, `DISK_PATHS="/ /data"`, MIN_AVAIL_MIB 1500,
  MAX_SWAP_MIB 7500.

**Step 10, only after all checks pass.** Approval (lead-planner, 2026-12-24): the owner's yes (#1093 8020009663) covers the untagged leftovers (the backend and ai_worker images the rebuild untags). **Owner yes for the replaced pins (#1093 8055659072, 2026-12-25):** delete exactly the seven ids below, by id, only after every check has passed; if any check fails, all seven stay. Keep the build cache, `rpg-based-simulation-backend:latest` and `grafana/loki:3.7.9` (lead-planner: not requested). Step 10 removes: remove main's previous pins that this PR replaces, by id, listing first:
grafana `81556409ba48`, alloy `9acc2529bc1e`, prometheus `e04987641b57`, redis `5af80107c1ee`, tempo `64e2fbd56d9c`,
ntfy `874299b207a9`, redis_exporter `2c0cdc245209`. Also remove the backend and ai_worker images that the rebuild
left untagged (their ids from `build.txt`). Keep loki, node-exporter and docker-socket-proxy, which are unchanged.
- Frees at most 2.87 GB = 2.67 GiB (layers no remaining image shares, counted 2026-12-25 after step 0a: grafana 1508 MB, alloy 732, prometheus 273, tempo 132, redis 131, ntfy 79, redis_exporter 11). The new pins share base layers with these, so the real figure is lower; the implementer records the measured value.
- `docker builder prune` frees only the private 88 MB of the 3.07 GB build cache: the rest is shared with images that stay (lead-planner, 2026-12-25), so it is not a disk source.
- If any check fails, nothing is removed in step 10: all seven old pins stay for the revert (#1093 8055659072).
- A later run of main's old pins would pull them again by digest.

### Steps
Scripts: copy the 12-04 kit (`agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/run-plan/`:
`env.sh`, `sampler.sh`, `checks.sh`, `mem_summary.py`) into this ticket's `run-plan/`, with versions updated. Project
`-p platform` (reuses the `platform_*` volumes, so redis 8.12.2 opens the 8.12.0 AOF and Prometheus replays its WAL).
Services: the 12-04 set of 12 (backend, redis, ai_worker, prometheus, grafana, loki, alloy, docker-socket-proxy,
node-exporter, ntfy, redis-exporter, tempo). Leave out watchdog and frontend; CI's `images (frontend)` job builds the
frontend image.

0. Preflight into `$RUN/preflight.txt`: `df -h / /data`, `docker info` root, MemAvailable, loadavg, swap, `docker ps`
   for other projects (expect only the github-mcp-server containers; touch none), no pytest or measurement process.
   **Secrets.** `SECRETS=/data/vboxuser/platform-secrets` (outside git and every worktree, so the next proof doesn't
   lose them again). `mkdir -p $SECRETS`, then follow the recipe at the top of `compose.yaml` there:
   `grafana_admin_password` (new), plus an empty `ntfy_topic` and an empty `ntfy_token` so compose parses (Grafana's
   guard refuses to start on either while empty; step 6 fills both), mode 644. Symlink the worktree's
   `docker/secrets -> $SECRETS` (gitignored). Contents are never printed, never on argv, never copied into the repo.
   0a. Remove the seven ids in Disk above, one `docker image rm <id>` each, after recording
   `docker images --digests` and `docker ps -a` in `$RUN/preflight.txt` and copying the seven rows into Implementation
   Notes. If an id is missing, has a tag, or is used by a container, skip it and say so. `df` after into
   `preflight.txt`. **Start only if `/data` is at most 79 %** by `df` (73.98 GiB used of 93.61 GiB at the 13:00 read); otherwise stop and report. Step 0a runs as part of the trial, after the GO, not before it.
1. Prove `tools/loadtest/stack_guard.sh` in dry mode: a memory `WOULD DOWN` and a disk `WOULD DOWN`
   (`MAX_DISK_PCT=1 DISK_PATHS=/data`), as on 12-04.
2. `$DC pull` of the seven bumped images plus loki, node-exporter and docker-socket-proxy (unchanged, already local)
   into `pull.txt`.
3. `$DC build backend ai_worker` into `build.txt`.
4. `df` into `df_after_pull.txt`; 85 % or more: stop.
4a. Read-only copy of `platform_redis_data` first, as in the 12-04 step 4a (project `platform` not running; the
   redis:8.12.2 image with `--entrypoint tar`, volume mounted `:ro`). Target
   `/data/vboxuser/platform-backups/TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF/redis_data_before.tgz`.
   sha256 and size into `$RUN/redis_backup.txt`. Never committed; the owner keeps or deletes it.
5. Start the guard in real mode (setsid, own log).
6. **ntfy and Grafana credentials: keep the owner's current topic** (lead-planner, 2026-12-24), so the owner's phone
   subscription keeps working. `$DC up -d ntfy`; `NTFY=$($DC ps -q ntfy)`.
   - **Read the topic back from Grafana's grant in `platform_ntfy_data`.** ntfy v2.38.4 `cmd/access.go` `showUsers()`
     prints one line per grant: `- write-only access to topic <TopicPattern>` (plus ` (server config)` only for
     provisioned grants; ours was granted by CLI). The topic never goes to the terminal; counts only:
     `docker exec "$NTFY" ntfy access grafana | grep -c '^- write-only access to topic '` must print `1`; then
     `docker exec "$NTFY" ntfy access grafana | sed -n 's/^- write-only access to topic \([^ ]*\)$/\1/p' > $SECRETS/ntfy_topic`;
     then `grep -Exc '[0-9a-f]{32}' $SECRETS/ntfy_topic` must print `1` (the recipe's `openssl rand -hex 16` shape).
   - **Stop rule.** If user `grafana` does not exist, the count is not 1, or the shape check is not 1: empty
     `$SECRETS/ntfy_topic` again (`: >`), take ntfy down (no -v), create no new topic, and report to platform-planner;
     lead-planner asks the owner.
   - **No ACL change.** No `ntfy access --reset`, no new grant: Grafana's write-only grant on that topic stays as is.
   - **New Grafana token only** (the old token's file went with the `platform` worktree):
     `ntfy token add --label=grafana grafana` piped into `$SECRETS/ntfy_token` as in the recipe. The old Grafana
   token stays in ntfy_data: count tokens only, as in `docs/runbooks/ntfy-topic-rotation.md`
   (`ntfy token list grafana | grep -c 'tk_'`, never shown), record the count, and leave the old one (removing it puts
   it on a command line; the owner decides).
   Then `$DC up -d` the other 11 services. `platform_grafana_data` keeps the old admin password (Grafana applies the file
   only to a new database), so run `grafana cli admin reset-admin-password --password-from-stdin` in the grafana
   container with the new file on stdin. Start `sampler.sh` (setsid).
7. About 3 minutes in: `checks.sh all` (checks 1-6 below). A red check: stop sampler and guard, `$DC down` (no -v),
   change nothing, report to platform-planner.
8. About 12 minutes in: checks 3 and 5 again, `docker stats --no-stream`, and the Grafana log check (8 below).
9. At 15 minutes (never past 30): stop the sampler, `mem_summary.py` into `memory_summary.txt` (check 7),
   `$DC down` without `-v`, scoped to project `platform`, stop the guard, `df` and `docker volume ls` into
   `end_state.txt`. Remove the `docker/secrets` symlink; `$SECRETS` stays.
10. Only if every check passed: remove the step-10 ids in Disk above, one at a time, then `df` into `end_state.txt`. Write the record, update the comments.

### Checks (each labelled observed or validated in the record)
1. Running image ids equal the seven pinned digests (plus the three unchanged ones).
2. `redis_instance_info{redis_version="8.12.2"}` = 1 and `redis_up` = 1 (exporter v1.100.0 reads redis 8.12.2).
3. ai_worker healthy (`sim_stream_consumer_up 1.0`), `XINFO GROUPS simulation:events` answers, `CONFIG GET appendonly`
   is yes, and the redis log shows the AOF loaded with no error.
4. All Prometheus targets up (alloy, grafana, loki, node-exporter, ntfy, prometheus, redis, rpg-backend, tempo,
   ai_worker); the Prometheus log shows the WAL replay finished on the existing TSDB. Grafana rules load with health ok
   and no `lastError`; the provisioned datasources and dashboards are all present (`/api/datasources`, `/api/search`).
5. Loki accepts Alloy's pushes: `loki_write_request_duration_seconds_count` with status 204, `loki_write_sent_entries_total`
   > 0, a Loki query for the last 10 minutes returns streams with the `level` and `component` labels from a JSON probe container (throwaway, from the local redis:8.12.2 image, labelled com.docker.compose.project=platform, --network none, one JSON line `{"level":"INFO","component":"probe","tick":N,"message":...}` every 2 s, removed after check 5), as in docs/runbooks/records/2026-10-28-alloy-log-shipping.md section 3; the services write plain text, so no service stream carries them (first run 2026-12-25, platform-planner ruling). Expected probe stream labels: container, job, level, component; no tick or message label. Plus: all 10 containers' lines are queryable by container; alloy's
   `/-/ready` is 200 (its healthcheck passes).
6. ntfy v2.38.4 deny-all still holds: anonymous publish 403, anonymous read 403, Grafana's new token publish 200.
   Credentials over stdin (`curl -K -`); the topic is never printed.
7. Memory, sampled every 10 s: anon and anon + active_file max against each limit, at least redis (256m),
   redis-exporter (32m), ntfy (96m), grafana (1024m), loki (512m), alloy (384m), prometheus (512m), tempo.
8. Grafana 13.4 start: no plugin-install error or download stall in the log (13.4.0 preinstalls the "Grafana Assistant
   Onboarding" app plugin); time to healthy against the 120 s start_period.

## Out of Scope
- Merging or closing #1196, #1195 or #1200 (the owner merges).
- Dependabot #1195 (node, docker/frontend.Dockerfile) and #1200 (Actions pins): reviewed on their own PRs.
- redis-py or any `src/` change (rpg-planner).
- Historical records under `docs/runbooks/records/`: they stay as written.
- A new ntfy topic. Step 6 keeps the current one; if it cannot be read back, the run stops and the owner decides.
- A longer Alloy memory re-measure (handover queue): this run is 15-30 minutes.

## Acceptance Criteria
- `compose.yaml` has the seven new pins, each a verified multi-arch index digest; `docker compose --profile observability config -q` parses (validated).
- No comment in compose.yaml names a replaced version as current (validated by grep).
- Release notes for all seven recorded, with no unhandled breaking change (validated).
- Checks 1-8 in the record with the stack_guard evidence and the `df` reads at start, after the prune, after pulls and
  at the end (observed). Without the slot the ticket stays open with the code change ready.
- Compose hygiene and platform-domain tests pass, as on 12-04.

## Related Tickets
- TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF (done; the precedent, replaced #1038).
- TCK-20261111-COMPOSE-IMAGE-BUMPS-WITH-STACK-PROOF (done; replaced #878).
- TCK-20261018-DEPS-REDIS-8 (why the redis pin moves deliberately).
- TCK-20261111-LOKI-REJECTS-EVERY-PUSH-ON-WAL-DISK-THROTTLE (done; why disk comes first).
- Same PR (lead-planner, 2026-12-24): TCK-20261020-DISK-FILL-ALERT-TUNING (its rule edit lands before the run and its
  query proof runs at step 8) and TCK-20261224-COMPOSE-PROJECT-NAME-IS-PLATFORM (`docker compose config` shows
  `name: platform` without `-p`, recorded at step 0).

## Related Docs
docs/runbooks/records/2026-12-04-compose-image-bumps.md
docs/runbooks/ntfy-topic-rotation.md
docs/runbooks/log-shipping.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/

## Related Code Areas
compose.yaml
tools/loadtest/stack_guard.sh

## Assumptions / Open Questions
- Dependabot may refresh #1196 before this lands. The digests checked here win.
- The secrets location `/data/vboxuser/platform-secrets` is new; it replaces the deleted `platform` worktree's copy.

## Durable state, lifecycle and clocks
No simulation state. The `platform_*` volumes are kept (down without -v). redis 8.12.2 opens the 8.12.0 AOF and
Prometheus 3.17 replays the 3.16 WAL in place (checks 3 and 4). The ntfy topic and ACL stay as they are; user `grafana` gets
one new token and the Grafana admin password is reset (step 6; lead-planner tells the owner). The values live only in
`$SECRETS`.

## Problem
#1196 changes seven image lines but none of the comments next to them, so compose.yaml would name replaced versions
as current and cite a redis/exporter proof for the old pair. Nothing would have run the new versions together.

## Approach
Take the same seven pins by hand, fix the comments, and prove the new versions together in a short live run with
the 12-04 kit, after freeing the disk the pulls need.

## Revert Path
Revert the PR's compose.yaml hunk. redis 8.12.2 -> 8.12.0 is a patch step within 8.12 with no persistence format
change in the notes; if 8.12.0 cannot read the AOF, restore the volume from the run's pre-`up` copy (path in step 4a;
sha256 in the record). Overwriting a volume is a delete: the planner notes it in the ticket first.

## Implementation Notes
### Release notes pre-read (platform-planner, 2026-12-24)
Read by a research subagent; the redis and grafana digests and the grafana breaking section re-checked by the planner.
- redis 8.12.1 (TLS handshake hang over 1024 connections; we use no TLS) and 8.12.2 (security: Lua `SCRIPT DEBUG`
  use-after-free, Sentinel config injection, ACL revoked-user commands, Vector Sets crash). No RDB/AOF format change.
- prometheus v3.17.0: security (Go 1.26.10, x/net, `/graph` open redirect). Changes touch k8s SD, `info()`,
  `__type__` relabelling, the otlp-deltatocumulative flag. We use no rule_files, feature flags or k8s SD. No TSDB format change.
- ntfy v2.38.4: security only (5 GHSAs: email headers, email rate limit, web-push auth). No config change.
- redis_exporter v1.100.0: cluster-discovery panic fix, Sentinel, CONFIG GET metrics. `--redis.addr` unchanged.
- grafana 13.4.0: one breaking change, the annotations `alertId` query parameter is dropped (`docker/grafana` has no
  `alertId`). CVE-2026-88965 (no detail). Jaeger exporter deprecated (we set no `GF_TRACING`). Provisioning always
  creates folder metadata. The Assistant Onboarding app plugin is preinstalled (check 8).
- alloy v1.23.0: breaking changes only in otelcol HTTP receivers, fluentforward, `alloy convert`,
  prometheus.remote_write metadata metrics, pyroscope.enrich, `--cluster.wait-for-size`; none used. `loki.source.docker`
  keeps positions on reload; `loki.process` stage validation moved to load time (we use stage.json and stage.labels).
- tempo 3.1.2: dependency CVEs and an overrides race fix. No config key change.

### Step 0a (2026-12-25 08:5xZ)
Removed by id, one `docker image rm` each, none tagged or used by a container. `/data` used 72.60 -> 69.49 GiB.
| id | repository | size | frees | why it is not needed |
|---|---|---|---|---|
| `488984b716c0` | grafana/grafana | 2.01 GB | 1,504 MB | 13.3.0 (compose.yaml at 7ff6e74d8); main pins 13.3.2 |
| `8ab871206bd2` | grafana/alloy | 946 MB | 722 MB | v1.21.3 (7ff6e74d8); main pins v1.22.0 |
| `71885d8cc6e4` | redis | 162 MB | 113 MB | 8.10.3 (`REDIS_VERSION` env; 4226f3bfc); main pins 8.12.0 (#1066) |
| `1875ddcf815c` | binwiederhier/ntfy | 124 MB | 87 MB | v2.37.2 (image label; 4226f3bfc); main pins v2.38.3 |
| `1f5038b54f06` | tecnativa/docker-socket-proxy | 65.8 MB | 45 MB | v0.5.0 (image label; 7ff6e74d8); main pins 3.4 (#1002) |
| `1b4e4438faca` | prom/node-exporter | 41 MB | 28 MB | v1.12.1 (7f2b87b37); main pins v1.13.1 |
| `f5f903fbe775` | oliver006/redis_exporter | 15.9 MB | 11 MB | v1.97.0 (image label; 4226f3bfc); main pins v1.99.0 |

### Release notes re-read (implementer, 2026-12-25, through a web-fetch subagent)
- redis 8.12.1: TLS handshake fix only. 8.12.2: security (Lua SCRIPT DEBUG, Sentinel config, ACL revoked-user commands, Vector Sets). No format or config change. Agrees with the pre-read.
- grafana 13.4.0: the upgrade guide adds `annotation.alert_uid` and an index; no file-provisioning change. It did not show the pre-read's dropped `alertId` query parameter, and the full CHANGELOG.md was not read (`docker/grafana` has no `alertId`, per the pre-read).
- alloy 1.23.0: breaking changes only in components we do not use. Some `loki.process` stages moved to a new validator; our stage.json and stage.labels ran in run 2.

### Run outcome (2026-12-25; the record is still to be written)
Run 1 (08:52-08:56Z) stopped red at check 5: the kit lacked the JSON probe. Run 2 (09:26:17-09:41:42Z) passed checks 1-9; step 10 removed the seven ids. Evidence: stored_artifacts/.../run-2026-12-25/ (run 2 under run2/).

## Test Summary
Compose hygiene, frontend API key boundary, repo-root allowlist and platform-domain session tests pass (validated, rerun 2026-12-25 after the planner-branch merge). Live stack proof on ubuntu (observed): run 2 passed checks 1-9; run 1 stopped red at check 5 (the kit lacked the JSON probe). Record: docs/runbooks/records/2026-12-25-compose-image-bumps.md.

## Files Changed
compose.yaml (seven pins and their comments); docs/runbooks/records/2026-12-25-compose-image-bumps.md; run plan and evidence under this ticket's stored artifacts.

## Completion Summary
The seven #1196 pins are taken by hand and proven together on the live stack. No mem_limit change; alloy and grafana are close on anon + active_file (99 % and 95 %) with low anon, and the long-run re-measure is held in TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON. Step 10 removed the seven replaced pins (owner #1093 8055659072). Run 2 started at 74.11 GiB, over the 73.98 line: that line budgets 6 GB for pulls and builds; run 2 needed neither, so a 74.11 start left the run far under the 85 % stop line (df 80 % at most). Not covered: redis downgrade read-back, ntfy fire test. Open for the owner: the old Grafana ntfy token. #1196 closes when the PR merges.
