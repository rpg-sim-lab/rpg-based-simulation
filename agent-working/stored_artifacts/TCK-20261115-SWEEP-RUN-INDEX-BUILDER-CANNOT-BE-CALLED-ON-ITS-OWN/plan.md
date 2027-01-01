---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261115-SWEEP-RUN-INDEX-BUILDER-CANNOT-BE-CALLED-ON-ITS-OWN
tags: [observability]
---

# Plan: the sweep's run index can be built on its own

Source read at 14ed16c06. The world farm this waited for is on main (#926).

## Changes
1. New `src/observability/reporting/sweep_index.py`: `build_sweep_index(manifest: RunSetManifest, base_dir: str) -> None`, the block "5. Build Run Index and Sweep Summary" of `ScenarioSweeper.run_sweep`, moved. It writes `run_index.jsonl` and `sweep_summary.json`. The manifest already holds all it needs (`run_ids` in order, `seed_by_run_id`, `ticks_requested`, scenario name and type), so a caller with only a sweep dir loads `run_set_manifest.json` and passes it. Split into small helpers (one record, the summary, the anomaly counts).
2. `run_sweep` calls it with the final manifest and `config.output_dir`, keeping today's `try/except` and log line around the call. The import stays inside the function: `run_set_repository` imports `sweeper`, so a top-level import is a cycle.

## Same behaviour
- Index format, field values, run order, and the best and worst run tie-breaks are unchanged. `artifact_path` stays absolute.
- A missing or unreadable file falls back exactly as now, including that a broken `anomalies.json` keeps the counts read before the bad element.
- Catch the narrow errors a bad file gives (`OSError`, `ValueError`, and the wrong-shape case), not `Exception: pass`: a new file gets no code-health exceptions. If a narrow catch would change a result, keep the result and say so.
- The world farm's refusal and the index format are not touched.

## Key, lifecycle and seams
No new record. Seam called from outside its module: `build_sweep_index(manifest: RunSetManifest, base_dir: str) -> None`.

## Acceptance criteria map
AC 1: change 1 and test 2. AC 2: test 1. AC 3: the scoped run.

## Revert
Revert the commit.
