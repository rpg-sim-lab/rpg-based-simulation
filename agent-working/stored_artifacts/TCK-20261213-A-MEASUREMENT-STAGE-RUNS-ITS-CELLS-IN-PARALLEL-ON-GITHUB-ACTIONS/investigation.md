---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS
artifact_type: investigation
tags: []
---

# Investigation: TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS

Written at close (2026-12-14), from the work as done; not a pre-implementation record.

- A day/night stage takes about 13 h on the one shared host, one cell at a time.
- The host kit depends on busy_gate, systemd-run, a frozen venv and absolute paths; a portable copy needs only an interpreter, a tree and a kit directory.
- `rpg-gate-report.yml` and `paired-arms.yml` give the shape: manual dispatch, pinned actions, env-passed context, refusal of shas on no repo branch.
- GitHub dispatches `workflow_dispatch` only for workflows on the default branch, so calibration must follow the merge.
- `setup-uv` defaults `enable-cache` to `auto`, which caches on hosted runners.
