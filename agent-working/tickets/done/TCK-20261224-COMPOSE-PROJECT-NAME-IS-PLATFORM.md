---
status: historical
layer: platform
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPOSE-PROJECT-NAME-IS-PLATFORM
phase: done
date: 2026-12-24
tags: [platform]
---

# TCK-20261224-COMPOSE-PROJECT-NAME-IS-PLATFORM

## Title
compose.yaml names its project `platform`, so every checkout uses the same volumes without `-p platform`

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
files 2; src 0; layers 0

## Request Summary
Compose names a project after the directory it runs from unless told otherwise. Each worktree has its own directory
name, so a plain `docker compose up` from a worktree makes a new project with new, empty volumes. Every proof run
since 11-11 has therefore passed `-p platform` by hand to reach the `platform_*` volumes that hold the real Redis
AOF, Grafana database, ntfy users and Prometheus TSDB. The main checkout once produced `rpg-based-simulation_*`
leftover volumes the same way (since removed). Held item from platform-planner's queue; lead-planner put it in the
same PR as the image updates (2026-12-24).

## Scope
- `compose.yaml`: a top-level `name: platform`, with a comment saying why (one project and one set of volumes for
  every checkout and worktree; `-p` or `COMPOSE_PROJECT_NAME` still override it).
- The run plan of TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF still passes `-p platform`, which
  matches the new name. The run also shows that `docker compose config` from the worktree reports `name: platform`
  with no `-p` (validated).
- Docs that tell a reader to pass `-p platform` or explain the directory-name default: update them (grep
  `docs/runbooks/` and `tools/loadtest/README.md`; historical records stay as written).

## Out of Scope
- Renaming or migrating any volume, container or image.
- The loadtest overlays (`tools/loadtest/compose.*.yaml`): they inherit the name from `compose.yaml`, which is wanted.

## Acceptance Criteria
- `docker compose config` (and `--profile observability config -q`) parses and prints `name: platform` from a
  worktree with no `-p` (validated).
- Compose hygiene tests (`tests/architecture/test_docker_compose_dependency_hygiene.py`,
  `tests/architecture/test_compose_frontend_api_key_boundary.py`) and the platform-domain tests pass.

## Related Tickets
- TCK-20261224-COMPOSE-IMAGE-BUMPS-GRAFANA-13-4-WITH-STACK-PROOF (same PR; its run uses the project).
- TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF (where `-p platform` was chosen by hand).

## Related Docs
docs/runbooks/records/2026-12-04-compose-image-bumps.md
tools/loadtest/README.md

## Related Stored Artifacts
None.

## Related Code Areas
compose.yaml

## Assumptions / Open Questions
- No tracked tool or workflow passes another project name (grep of tools/, tests/, .github/ on 2026-12-24 found no
  `-p`, `--project-name` or `COMPOSE_PROJECT_NAME`); only the proof-run kits pass `-p platform`.

## Durable state, lifecycle and clocks
No simulation state. Points every checkout at the existing `platform_*` volumes; creates, renames or deletes none.

## Problem
A plain `docker compose up` from a worktree makes a new project with empty volumes, so the stack starts with no
Grafana users, no ntfy grants and no Redis data, and each proof run has to remember `-p platform`.

## Approach
Name the project in `compose.yaml` itself (`name: platform`, Compose Specification top-level element), which is what
every run already passes by hand.

## Revert Path
Delete the `name:` line. Runs then need `-p platform` again; no volume changes either way.

## Implementation Notes
`name: platform` added at the top of compose.yaml with its reason. Two runbooks (docker-image-store-move.md, ntfy-topic-rotation.md) no longer say the project name comes from the directory.

## Test Summary
Compose hygiene, frontend API key boundary, repo-root allowlist and platform-domain session tests pass (validated, rerun 2026-12-25 after the planner-branch merge). `docker compose config` from the worktree with no `-p` prints `name: platform` and `config -q` exits 0 (validated, run preflight).

## Files Changed
compose.yaml; docs/runbooks/docker-image-store-move.md; docs/runbooks/ntfy-topic-rotation.md.

## Completion Summary
Every checkout now uses the `platform` project and its volumes without `-p`. No volume was created, renamed or deleted.
