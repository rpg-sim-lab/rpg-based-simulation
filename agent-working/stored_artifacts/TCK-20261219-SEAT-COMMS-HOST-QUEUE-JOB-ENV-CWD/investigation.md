---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD
tags: [process-improvement]
---

# Investigation

Read on 2026-12-25, main 7b7b0f1ea. Nothing was run.

- Today `run_job` starts the kit in a subshell that unsets `*_WANT`, `PYTHONPATH`, `HOST_QUEUE_DIR`, `HOST_QUEUE_REPO` and `SEAT`, and passes everything else. The live runner holds about 60 names, among them Claude session tokens and `SSH_AUTH_SOCK`. Its folder is `/tmp`, so a relative path in a kit writes there.
- 98 kits still on disk from the last 120 queue rows: of the common environment names searched for, they read only `HOME`. None names a `CLAUDE_` or `SESSION_ROLE` variable. rpg-planner searched 55 kits of the last 60 rows: none reads `GH_TOKEN`, `SSH_AUTH_SOCK`, `TMPDIR`, `SIM_*` or `QUALITY_*`; 47 already start their payload with `env -i`. Scripts called by the kits were not all followed.
- The shared gate script a kit sources assigns `RPG_HEAVY_WORDS`, `RPG_PROJECT_PATHS`, `RPG_LIGHT_MEM_MAX`, `RPG_LIGHT_MEM_FLOOR_MB` and `RPG_LIGHT_LOCK` itself, and reads `LIGHT_OK` and `RPG_LIGHT_LOCK_WAIT` with defaults. The live runner has none of them set. So they need no place on the list; `RPG_LIGHT_LOCK` needs `XDG_RUNTIME_DIR`, which is on it.
- `RPG_MEASURE_CACHE` and `UV_CACHE_DIR` are set in the live runner and point to the data disks. Dropping them would move large caches to the home folder, so they pass.
- No queue row and no kit on disk named in the ledger uses `TREE_WANT` today.
- `TREE_WANT` matches the queue's existing value pattern, so asking needs no change.
