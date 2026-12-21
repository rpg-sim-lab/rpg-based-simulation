---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
artifact_type: plan
phase: open
date: 2026-12-21
tags: [calibration, corpus]
---

# plan for the SimQ nightly

No code until rpg-planner approves this plan; the CI section (steps 3-5) goes to testing-planner, the BLOCKING reviewer of every CI part.

## Steps
1. **Comparator `tools/rpg_measure/simq_nightly.py`** (pure functions, no src import at compare time; `run` imports the calibrate recipe lazily).
   - `plan --shards N`: prints the key list dealt into N shards as JSON (sorted by ticks, round-robin).
   - `run --keys-file/--shard i/N --workers 2 --out rows.json`: per key, call the same recipe as `evaluate_simq` (`_parse_run_key`, `_resolve_world_name`, `calibrate_simq` in a fresh subprocess per key, `--audit-mode`, `--output` in a temp dir); read `quality_report.json`; require the host-independence sidecar; emit one row per (key, pillar): `{key, pillar, status, grade, score}`. A key that cannot be resolved or fails emits `{key, run_failure: reason}`; never skipped.
   - `compare --rows tonight.json --previous prev.json|none --pins ... --sha ... --previous-sha ...`: classification below; writes `result.json`.
   - `report --result result.json`: markdown (counts, MOVED lists, status flips, merge range, baseline line).
   - `merge-range --from --to`: the filtered first-parent listing.
   - `confirm --keys K --shas A B --seeds k1..k8`: median score and grade per pillar per sha, reports the median move.
   - `post-state --result --comments-json`: decides whether to post and the marker (pure, so it is unit-tested).
2. **Classification (per key, pillar)**:
   - `pin_move`: `compare_pillar(anchor, live)` not ok (the existing +-1 band, score tolerance, no-data/at_the_line rules).
   - `prev_move`: letter differs, or status flips (listed in its own section), or `|score - prev| > max(0.05, 0.20*|prev|)`.
   - **NEW** = `prev_move` (any pillar that moved against last night), or a `pin_move` whose previous-night row was not a `pin_move`. **KNOWN** = `pin_move` that was already a `pin_move` last night with no `prev_move`. No previous artifact: every `pin_move` is listed under "against the pins only (no baseline tonight)", none is NEW, and the job is green.
   - Red = any NEW, or any run failure; otherwise green.
3. **Workflow `.github/workflows/simq-nightly.yml`**: `schedule` (`37 3 * * *`) + `workflow_dispatch` (inputs `ref`, `confirm_keys`, `confirm_shas`, `inject_fixture` for AC4's demo run), never push/PR. `concurrency: simq-nightly-${{ github.ref }}`, `cancel-in-progress: false`. Jobs: `plan` -> `shard` (matrix 4, `timeout-minutes: 90`, uploads `simq-rows-<n>`) -> `aggregate` (`actions: read`, `issues: write`, `contents: read`; downloads the shards, finds the baseline run via `gh api` (event=schedule, branch=main, conclusion=success, id != this run), `gh run download` of `simq-nightly-rows`, compare, step summary, uploads `simq-nightly-rows` ONLY when `github.event_name == 'schedule'`, posts the comment, exits red on NEW/failure). A separate `confirm` job runs only when `confirm_keys` is set, uploads `simq-confirm-<run_id>`. Every `${{ }}` value reaches `run:` through `env:`; actions pinned by SHA like rpg-gate-report.yml. Artifact retention 14 days.
4. **Remove** `simq-grade-drift` from test.yml, the `needs` entry at l.1275, and fix the three test files listed in the ticket. Check `make simq-full-audit-full` stays (a developer target), only the CI step goes.
5. **Roster row** for `.github/workflows/simq-nightly.yml` under rpg in `registries/session_roles.yaml`, citing "lead-planner-u24 2026-12-21, #1093 7897963334", following the `rpg-stage.yml` row (#1124); regenerate role cards if the generator requires it.
6. **Doc**: a section in `docs/simulation_quality/` (cadence, tolerance rule, NEW vs KNOWN, merge-range rule, confirm_keys, where the post goes).
7. **Tests** per `test_plan.md`; `tests/tools/rpg_measure/test_simq_nightly.py` (new) plus the three updated files.
8. **Evidence**: one dispatch with `inject_fixture` (red) and one clean (green) on the PR branch (needs the workflow on the default branch to dispatch by name, or a dispatch via `--ref`; to confirm with planner/lead), AC1 wall time and row count (891) read from the summary.

## Not in this plan
Bisect beyond the listing, per-pillar spread tolerances, re-anchoring, host-run measurement.

## Risks
- A runner needs `uv sync` for the sim deps (~2-3 min per shard); cached.
- If the wall time of a shard passes 90 min, raise the shard count (a plan input, not a code change).
- The first scheduled run only happens after merge; AC4/AC8 are shown by dispatch runs and fixtures.

_Written before any code, 2026-12-21._

## Rulings from rpg-planner (2026-12-21): plan OK, code waits for testing-planner on steps 3-5
- Q1: any letter change plus the score tolerance. NEW AC9: two runs on the SAME sha (dispatch or shard re-run) give byte-identical rows for at least the 200t keys. If not, STOP and tell rpg-planner before choosing a band.
- Q2: one rolling issue labelled `simq-nightly`, rpg-gate-report.yml pattern. Only scheduled runs on main post; a dispatch writes the summary and the artifact only. Check whether `tools/test_architecture/rpg_gate_issue` takes a label/marker parameter and reuse it (ask testing-planner before changing it); else keep my own post-state function.
- Q3: cron `37 6 * * *` (after rpg-gate-report 05:23).
- Moves INTO the pins (back in band) get their own "improved" section; they count as NEW against last night but are never read as regressions.
- Step 8: workflow_dispatch needs the file on the default branch, so the red/green demo and AC1 wall time run AFTER merge, recorded as a ticket line "verified after merge: run ids ...". Pre-merge proof: unit tests on fixtures plus local `simq_nightly.py plan/compare/report` on fixture rows (no src import, no slot). Revert path: delete the workflow file.
- Step 4: keep `make simq-full-audit-full`.

## Changes from testing-planner's blocking review (2026-12-21, NEEDS_CHANGES, all adopted)
- B1 (needs rpg-planner's OK, changes ticket wording): baseline = newest COMPLETED scheduled run of simq-nightly.yml on main (by workflow id), other than this run, whose `simq-nightly-rows` artifact exists and is unexpired; conclusion does not matter. Reason: a red night (NEW move or run failure) would otherwise never become a baseline, so the move would stay NEW every night and never turn KNOWN. The rows upload is `if: always() && github.event_name == 'schedule'`, placed BEFORE the step that exits red. Test 7a: a failed scheduled run with the artifact IS chosen; a run with no artifact is skipped; a dispatch run is skipped.
- B2: `aggregate` runs `if: ${{ !cancelled() }}`, downloads the shard artifacts that exist, and turns every planned key without a row into `{key, run_failure: "shard <n> <result>"}` (night red).
- B3: `plan` resolves the commit once (`git rev-parse HEAD` after checkout of inputs.ref or github.sha) and outputs the full SHA; shards check out that SHA; compare and report record it, never inputs.ref.
- B4: only scheduled runs on main post. A dispatch writes the summary and its own artifact only. Static test on the post step's `if:`.
- N1: concurrency group `simq-nightly-${{ github.event_name }}-${{ github.ref }}`. N2: `timeout-minutes` on plan, aggregate and confirm. N3: no temporary push trigger; demos run on main after merge, the PR body lists them as pending evidence.
- N4: test_post_close_check.py keeps the synthetic fixture at :77-96 (rename ok), drops the real-file test at :951-957 with a one-line note; tell agent-working-planner-u24 that post_close_check's event-limited rule has no real job left. test_ci_step_summary_reporting.py: remove the id.
- Issue post: reuse `tools/test_architecture/rpg_gate_issue.py` (testing's file; I may change it in this PR, testing reviews): lift the core of `run_issue` into a function taking label, marker, title function, tracked dict and rendered markdown; the rpg-gate wrapper keeps its behaviour, and tests/unit/tools/test_rpg_gate_workflow_support.py and tests/static/test_ci_rpg_gate_workflow_shape.py pass unchanged. Tracked keys are key/pillar/kind fingerprints, so the same move posts nothing next night and a fixed one posts RESOLVED. This replaces my own marker/fingerprint post-state function.
- rpg-planner on B1 (agreed): per key, a missing or run_failure baseline row, or a missing shard, means pins-only for that key, listed as "no baseline row", never a move. New AC2 fixture case: partial baseline.
