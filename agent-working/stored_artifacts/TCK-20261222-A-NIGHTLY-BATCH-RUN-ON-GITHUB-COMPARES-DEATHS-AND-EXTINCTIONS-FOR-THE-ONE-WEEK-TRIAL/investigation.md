---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL
artifact_type: investigation
tags: [testing]
---

# Investigation

2026-12-22, main 55c9314ce. Sources read; nothing run.

- **Harness** (`tools/test_architecture/rpg_gate_harness.py`, `rpg_gate_run.py`): `--config`, `--metrics-module`, `--only-world`; no seed filter. `compute(artifacts)` gets world, seed, ticks, final state and the run directory, which the harness deletes after the child. A `pool(docs)` is required. A failed run or metric is a `no-data` document. The harness exits 0.
- **Cause record**: `OBS_CAUSE_RECORD_DIR` reaches each child; the file is `cause_record_<run_id>.jsonl`, run_id = the run directory's name. `body` rows: first tick seen, species, culture. Bodies present at the start get tick 1. `death` rows include `REMOVED`. No person flag.
- **Person**: `src/ai/goals/kind_group.is_person` -> `src/engine/serves.keeps_coin`: the species' `natural_traits` holds the trade trait.
- **Hard laws**: the kernel appends each violation to `<run_dir>/hard_law_violations.jsonl` (`src/engine/kernel.py:830`, initial and per tick). In mode OFF no check runs. In DEBUG and CERTIFICATION it raises instead (a `run_error`).
- **Workflow patterns**: `.github/workflows/simq-nightly.yml` (find the previous night's artifact, one resolved sha), `rpg-gate-report.yml` (shards).
- **Cost**: one 7,200-tick cell with the record took 4:54 on the development host (q188), RSS 161 MB. Not measured on GitHub.
