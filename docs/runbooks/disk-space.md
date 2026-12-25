---
status: active
layer: platform
authority: P2
audience: agent
tags: [platform, observability]
---

# Runbook: disk space (DiskSpaceLow, DiskWillFillIn24h)

Rules in group `base`, from node-exporter (`node_filesystem_*`) for the mounts `/` and `/data`, which are separate mounts on the local host. Both use `noDataState: OK` and `execErrState: OK` (a missing exporter is `TargetDown`).

| Rule | Condition | `for` | Why |
|---|---|---|---|
| `DiskSpaceLow` | free space below 15 percent of the mount | 10m | 15 percent leaves time to react on a disk that is about 70 percent used; 10m ignores short build or image-pull spikes |
| `DiskWillFillIn24h` | `predict_linear` over 6h of free bytes is below 0 at +24h, and free space is below 25 percent of the mount | 30m | catches a steady fill that the percentage rule would only see late; 30m filters transient growth; the 25 percent guard stops a short burst on a mostly free disk |

## Heavy local work and DiskWillFillIn24h
`predict_linear` over 6 hours projects the recent slope forward, and the stack is often up for only minutes, so an image pull or build can project a fill that will not happen. This was seen on 2026-10-19 for `/` from 17:14:51 to 17:29:51 UTC, during an image build and a 50-user soak (see the [2026-10-19 record](records/2026-10-19-api-slo-alert-fire-test.md)). Since `TCK-20261020-DISK-FILL-ALERT-TUNING` the rule returns nothing while a mount has 25 percent or more free, which is above the 15 percent of `DiskSpaceLow`, so a real fill still warns before the level alert. Below 25 percent free, a burst can still fire it: check `df -h` and whether a build or download just ran.

## First three checks
1. `df -h / /data`: which mount, and how full.
2. `docker system df`: images, containers, volumes and build cache.
3. `du -xh --max-depth=1 /data | sort -h | tail` (or `/`): what grew. `data/runs` and the Docker data root are the usual suspects.

## Known causes
Docker images and build cache; `data/runs` from simulation runs; the Prometheus, Loki and Tempo volumes (retention is short, 24h for Tempo); a runaway log file.

## Mitigation
`docker builder prune` and `docker image prune` for build and image space. Remove only your own run directories by run id, with `python3 tools/gate_checks/done_checker_static.py --clean-data-runs --path <run_id>`; never `rm -rf data/runs/*`. Root-owned run directories are the owner's to remove. Do not delete the Grafana, Prometheus, Loki or Tempo volumes to free space without the owner. If it is the root filesystem and the cause is Docker's containerd image store (`/var/lib/containerd`, which `data-root` does not move), see the owner-run [docker-image-store-move.md](docker-image-store-move.md) for the plan to move it to `/data`.

## Proof without filling a disk
The committed threshold stays 15 percent and there is no override. The expression is proven by query: run it in Explore or the Prometheus API with a threshold above the current free percent and record the output (see the drill record).

## Silence and escalate
See the README. Escalate to the owner if free space keeps falling after the mitigations.
