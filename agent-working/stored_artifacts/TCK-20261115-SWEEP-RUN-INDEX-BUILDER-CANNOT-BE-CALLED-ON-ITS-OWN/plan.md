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
- Missing and unreadable are not the same, so no shared "load or None" helper. For a COMPLETED or ANALYZED run a missing report gives health 100.0 and an unreadable one gives 0.0.
- A broken `anomalies.json` keeps the counts read before the bad element and ignores the rest.
- Around the file reads only, catch `OSError`, `ValueError`, `AttributeError` (a list where a dict is expected) and `TypeError` (`null`, a number, an unhashable `rule_id`), not `Exception: pass`: a new file gets no code-health exceptions.
- An explicit `null` for `ticks_completed` or `health_score` fails `RunIndexRecord` validation, and the sweep then writes no index and logs the error. Keep that.
- The in-function import stays inside the `try`, so an import failure is still logged and not raised.
- The world farm's refusal and the index format are not touched.

## Key, lifecycle and seams
No new record. Seam called from outside its module: `build_sweep_index(manifest: RunSetManifest, base_dir: str) -> None`.

## Acceptance criteria map
AC 1: change 1 and test 2. AC 2: test 1. AC 3: the scoped run.

## Revert
Revert the commit.

## Review (2027-01-01)
Rule review: APPROVED_WITH_NOTES; its five notes are in the text above and in test_plan.md. No design-fit review: no new record, mechanism or domain seam.
