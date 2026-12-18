---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: codebase report readers and hybrid default index use the shared loader

Written at plan stage. Tier standard, route R1, evidence tier SMALL. Design-fit: no trigger (no src change, no new durable record, no new shared mechanism; the loader already exists).

## Steps
1. Branch `agent-working-registry-cache-report-readers` off origin/main. Merge origin/main again after PR-A (#1168) merges and before step 4 (both touch tools/hybrid_retrieval.py). Do not branch off PR-A.
2. `codebase/reports/code_health_impact.py`: `load_registry_entries(registry_path: Path | None = None)`; None -> `registry_cache.registry_entries()`, else read the file as today (missing -> `[]`). Remove `DEFAULT_REGISTRY_PATH` only if nothing else uses it (grep says nothing does). Import `registry_cache` the way `registry_query.py` does (tools/ on sys.path).
3. `build_impact_report` (l.459): call `load_registry_entries()` with no path; catch `RegistryUnavailable`; add report field `registry_unavailable`; render it in `format_impact_report` as in investigation.md. Available case output unchanged.
4. `codebase/reports/pr_impact_report.py` l.55: `chi.load_registry_entries()` with no path, same catch; pass `registry_entries` and a new `registry_unavailable` keyword down; render a registry line per item in `format_pr_impact_report`.
5. `tools/hybrid_retrieval.py`: re-apply `load_default_registry_index()` from cec7cf7d9 (l.104-123) beside `load_registry_index`; keep the path-taking function. No change to any line of the current file other than the insertion.
6. Tests (below). Update tests/tools/test_registry_cache.py with t12 and f2 from cec7cf7d9.
7. Before Implement ends: `git grep -l` for each changed module name under tests/ (done at plan stage, list in test_plan.md) and run every file listed.
8. Docs: one line in docs/guides/delivery_process.md or the registry doc only if either names the old default path (grep `REGISTRY.yaml` in the two reports' docs at implement time; none expected). `generate_registry.py --check` last.

## Review notes (planner, lead-approved)
R1: step 5 and t12/f2/M8 are dropped: reverses lead ruling #1045 7461446384, no caller. R2: codebase/reports import `from tools.registry_cache import RegistryUnavailable, registry_entries`, no sys.path insert. R3: formatters print `registry: unavailable (<reason>)` on its own line, never a 0 count; one parsing test per report. The second call site (build_impact_report l.459) is covered by owner OK #1093 7836579723 item 1 (same file).

## Scope guards
No change to `registry_cache.py`, `codebase_health_baseline.py` or `codebase_health_snapshot.py`, to the pins, or to `DOWNWEIGHT_*`. Files: 2 report modules, hybrid_retrieval.py, 3 test files, ticket + artifacts.

## Acceptance map
AC1 owner OK #1093 7836579723 item 1 (cited in ticket). AC2 steps 2-4. AC3 tests R3, P3. AC4 steps 2-5. AC5 moot, shown in investigation.md. AC6 step 7.

## Revert path
Revert the PR; reports open the committed file again.
