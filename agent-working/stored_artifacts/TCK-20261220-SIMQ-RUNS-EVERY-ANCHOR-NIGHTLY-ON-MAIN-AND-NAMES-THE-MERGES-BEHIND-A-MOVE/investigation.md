---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
artifact_type: investigation
phase: open
date: 2026-12-21
tags: [calibration, corpus]
---

# investigation for the SimQ nightly

## What exists today
- `simq-grade-drift` in `.github/workflows/test.yml` (l.1118): one `make simq-full-audit-full || true` step with `continue-on-error`, on push to main, schedule and dispatch. The Make target re-runs only keys of 500 ticks or fewer, so the 1000t and 2000t anchors are never measured, and the job cannot go red.
- `tools/evaluate_simq.py` already holds the recipe: `_parse_run_key` (profile, seed, ticks), `_resolve_world_name` (profile prefix to world dir), then `tools.calibrate_simq --name <world> --profile <profile> --seed --ticks --output data/calibration/<key> --audit-mode`. It then reads `quality_report.json` and a host-independence sidecar (`require_host_independent`).
- `tools/test_architecture/simq_pillar_compare.py` already holds the judgement: `parse_anchor`, `parse_report_pillar`, `compare_pillar` (band +-1 letter, `within_score` = `max(0.05, 0.20*|anchor|)`, no-data / at_the_line / threshold-changed codes). The comparator reuses it rather than copying the rule.
- `grade_anchors.json` has 81 run keys (11 pillars each, so 891 pillar rows); `at_the_line_cells.json` lists the held cells that accept no-data.
- Pattern for a scheduled, non-cancelling workflow with a rolling issue: `.github/workflows/rpg-gate-report.yml` (gate job, shard jobs, aggregate job, `issues: write` only in the aggregate).

## Dependents of the old job (all change in the same PR)
- `test.yml:1275` sdlc-close aggregate `needs` list.
- `tests/static/test_ci_step_summary_reporting.py:419-439` expected job names.
- `tests/tools/test_post_close_check.py:77-96` fixture needs-list, `:596` and `:951-957` read the real job's `if:`.
- NOT touched: `docs/plans/test_architecture/reference/current_test_system_overview.md:330`, `roadmap.md:151` (testing-planner after merge).

## Findings that shape the design
1. Moved-against-pins reuses `compare_pillar` unchanged, so the nightly and the pytest anchor tests can never disagree on what a pin move is. Held at_the_line cells come from the same parse.
2. Moved-against-previous-night has no existing rule. Runs are audit_mode, so two runs of one sha are identical; any letter change, status flip or score change above the tolerance is a real code effect. The tolerance is the same `max(0.05, 0.20*|previous score|)`.
3. A GitHub runner has 2 vCPU. 81 keys cost about 2.5k CPU-s, but one 2000t key is the longest single run; a matrix of 4 shards (keys sorted by ticks, dealt round-robin) keeps each shard well under 90 min and any single run far under the job timeout.
4. The previous night must come from the artifact API (`actions: read`), filtered to `event=schedule`, `branch=main`, `conclusion=success`, excluding the current run. A dispatch, a failed run, a `confirm_keys` run is never a baseline because only the schedule path uploads the artifact named `simq-nightly-rows`; confirm uses `simq-confirm-<run_id>`.
5. Merge range: `git log --first-parent --format=... <prev_sha>..<sha>` plus `git diff-tree --name-only -m --first-parent -r` per merge; keep a merge only if a path starts with `src/`, `data/` or `config/simulation_quality/`; flag it as its own cause if a path is under `src/simulation_quality/`, or is `tests/simulation_quality/fixtures/grade_anchors.json` / `at_the_line_cells.json`. The job needs `fetch-depth: 0` (or a fetch of the previous sha).
6. The comment post needs a stable "already posted" test: a hidden marker `<!-- simq-nightly-new:<fingerprint> -->` in the comment, where the fingerprint is a hash of the sorted NEW (key, pillar, kind) set. The job reads the newest comment by the workflow on the rolling issue (label `simq-nightly`) and posts only if the fingerprint differs and the set is non-empty.

## Open points for rpg-planner
- Q1: "grade band changes" against the previous night: any letter change (my plan) or only outside +-1? Plan: any letter change, because the run is deterministic.
- Q2: which issue carries the comments? Plan: a rolling issue with label `simq-nightly`, created by the job if absent (as rpg-gate-report does), planner subscribed.
- Q3: nightly hour. Plan: `37 3 * * *` (off the hour, clear of slow suite 02:41/08:41/14:41/20:41 and rpg-gate 05:23).

_Written before any code, 2026-12-21._
