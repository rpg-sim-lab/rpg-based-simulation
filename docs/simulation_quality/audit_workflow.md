---
status: active
layer: observability
authority: P1
audience: developer
tags: [simulation-quality, workflow, audit, tooling, process]
---

# SimQ Audit Workflow

**Ticket:** TCK-20260703-SIMQ-UPLIFT3-AUDIT-WORKFLOW
**Last updated:** 2026-07-04

---

## 1. What this replaces

Across SimQ Uplift Batches 1-3 (`TCK-20260702-SIMQ-UPLIFT2-FACTION`, `-INFORMATION`,
`TCK-20260703-SIMQ-INFORMATION-BELIEF-TRIGGER`, `TCK-20260703-SIMQ-UPLIFT3-WORLD-CORPUS`, and others),
the same manual sequence was repeated by hand each time: re-run the calibration corpus, diff grade
movement against `tests/simulation_quality/fixtures/grade_anchors.json`, decide which movements were
expected vs. genuine regressions, update `docs/simulation_quality/eval_matrix_results.md` and
`docs/audits/D20_simq_integration.md`, and check `docs/parity_ledger/*.yaml` for staleness. The process
had no single entry point — it was re-derived by whoever picked up the next SimQ ticket, and at least one
step (updating `FAST_ANCHOR_KEYS`/`SLOW_ANCHOR_KEYS` whenever a new anchor key was added) was never
written down anywhere and was only caught by reading the test file directly.

This workflow — `make simq-full-audit` (mechanical phase) + `.claude/workflows/simq-audit.js` /
`.claude/skills/simq-audit/SKILL.md` (full 7-phase orchestration) — formalizes that sequence so a future
session can trigger `/simq-audit` and get the same complete, consistent result without re-deriving the
process or missing a step.

## 2. The 7-phase pipeline

Defined in `.claude/workflows/simq-audit.js`; invoked via `/simq-audit` (see `.claude/skills/simq-audit/SKILL.md`).

1. **Recalibrate** — runs `make simq-full-audit` (or `-full`/`-slow` per `mode`) via Bash. This is the
   workflow's only non-judgment phase: it diffs current calibration data against anchors
   (`tools/evaluate_simq.py --dry-run`), runs the fast-tier grade regression tests, and cross-checks
   anchor/parity coverage gaps (`tools/simq_audit_gaps.py`). Captures REGRESS rows, pytest pass/fail
   counts, uncovered anchor keys, and parity ledger candidates verbatim for the next phase.
2. **Classify Drift** — for every REGRESS row, uncovered anchor key, and parity candidate, an agent
   classifies it as `EXPECTED_DRIFT` (must cite a specific commit/ticket ID — never "matches a recent
   pattern"), `REGRESSION`, `DA_NEEDED`, or `NO_ACTION`, then computes a rollup `verdict`:
   `no_regression` / `regression` / `needs_da_decision`.
3. **Update Anchors** — edits `grade_anchors.json` and, for genuinely new run_keys,
   `FAST_ANCHOR_KEYS`/`SLOW_ANCHOR_KEYS` in `tests/simulation_quality/test_grade_regression.py`, for
   `EXPECTED_DRIFT` items only. Re-runs a targeted pytest subset as a gate
   (`targeted_test_passed: boolean`) — if it fails, the workflow stops with `ANCHORS_STILL_FAILING`.
   `REGRESSION`/`DA_NEEDED` items are never anchor-edited — their anchor value is left as-is so the
   regression test keeps failing/flagging them until the spawned follow-up ticket resolves them.
4. **Sync Docs** — updates `docs/simulation_quality/eval_matrix_results.md` (dated NOTE callouts + grade
   distribution counts), `docs/audits/D20_simq_integration.md` (Dimension Profile date, new
   `## SimQ Uplift Batch N` section, Module Health rows), conditionally
   `docs/simulation_quality/event_type_coverage.md` (only if calibration_hits counts changed), and
   conditionally `docs/guidelines/v2_intentional_divergences.md` (only if a DA ruling is made in the same
   run — in the common case this is instead updated by the spawned follow-up ticket).
5. **Parity Check** — updates `docs/parity_ledger/*.yaml` entries flagged by `tools/simq_audit_gaps.py`'s
   candidate scan, using the same verified/divergent/missing status semantics and P0 `test_path`
   requirement as `implement-ticket.js`'s Parity phase.
6. **Verify** — a DoD-style check: fast-tier regression tests pass, `tools/simq_audit_gaps.py` reports
   zero uncovered anchor keys, every doc file Sync Docs was instructed to touch was actually touched or
   explicitly skipped with a stated reason. `BLOCKED` stops the workflow for human resolution.
7. **Report** — a deterministic branch on `verdict` (no `agent()` call for the branch decision itself).
   See the governance decision below.

## 3. Governance decision

`simq-audit` is invocable standalone — it does not require an open ticket, and by default does not
create one. The **Report** phase (7) branches on the Classify Drift verdict:

- **`no_regression`** — every flagged item was classified `EXPECTED_DRIFT` (cites a named, already-landed
  change) or `NO_ACTION`, with no `REGRESSION` or `DA_NEEDED` items. The workflow does **not** create a
  ticket. It emits a suggested lightweight commit message —
  `` chore: SimQ audit <date> — <N> anchors refreshed, no regressions `` — and returns `DONE_NO_TICKET`.
  This mirrors the historical precedent of three doc-sync passes (`79ba7d05`, `cf53674c`, `85922428`)
  that landed with no ticket ID at all.
- **`regression` or `needs_da_decision`** — at least one item was classified `REGRESSION` (unexplained
  grade drop, no known cause) or `DA_NEEDED` (a design-acknowledged ruling is required, e.g. an
  archetype-correctness call like the historical `AGENCY=C` precedent). The workflow does **not** attempt
  to fix the regression or make the DA ruling itself. It spawns one ticket via the `ticket-scoper` role
  (same `TICKET_SCHEMA` shape `implement-ticket.js`'s Scope phase uses), pre-seeded with the specific
  run_key/pillar/cause items Classify Drift found, and returns `NEEDS_TICKET` with a
  `/implement-ticket ticket_id=<new-id>` hand-off instruction.

This choice does **not** change *when* docs/anchors get updated — Update Anchors and Sync Docs still run
for every `EXPECTED_DRIFT`-classified item regardless of the overall verdict. It only changes *how the
run is finalized*: a direct chore commit vs. a full ticket-workflow hand-off for the unresolved items.

## 4. Usage

```
/simq-audit
/simq-audit mode=full
/simq-audit mode=slow
/simq-audit mode=full worlds=frontier_extended,wilderness_survival
```

- `mode=fast` (default) — `--dry-run` diff only; assumes `data/calibration/` is already populated from a
  recent local run. If `data/calibration/` is empty or every `quality_report.json` is stale (>24h), the
  Recalibrate phase auto-escalates to `mode=full` for that run rather than silently diffing against
  nothing.
- `mode=full` — re-runs the engine for all fast (<=500t) scenarios first.
- `mode=slow` — runs the fast tier, then the slow (1000t/2000t) tier.
- `worlds` — optional comma-separated scope for calibration re-runs (only meaningful with `mode=full`).

### Mechanical-only path (no agent session)

A human or CI can run the mechanical phase alone, without any Claude Code session:

```
make simq-full-audit        # fast diff + fast-tier regression tests + coverage/parity scan
make simq-full-audit-full   # same, but re-runs the engine for fast scenarios first
make simq-full-audit-slow   # slow-tier (1000t/2000t) regression check
```

`tools/evaluate_simq.py`'s engine re-run mode (no `--scenario`, no `--dry-run`) defaults to
fast-tier scenarios only (<=500t), matching `simq-full-audit-full`'s own contract above — pass
`--include-slow` to also re-run the SLOW tier in the same invocation (expect a much longer wall
-clock time; `TCK-20260810-SIMQ-EVALUATE-SLOW-TIER-SCOPE-LEAK` found the un-scoped SLOW-tier
re-run alone adds ~450s+ of engine compute across the corpus).

`tools/simq_audit_gaps.py` can also be run directly for just the coverage/parity scan:

```
python3 tools/simq_audit_gaps.py
```

It always exits 0 — it is an informational gap-finder, not a pass/fail gate (the pytest step in
`make simq-full-audit` is the gate). It never writes to `grade_anchors.json`, `test_grade_regression.py`,
or any `docs/parity_ledger/*.yaml` file.

## 5. Do not

- Do not use this workflow to change SimQ scoring formulas, pillar logic, or grade thresholds
  (`src/simulation_quality/*` is out of scope for every phase).
- Do not let the Update Anchors phase edit anchors for a `REGRESSION`- or `DA_NEEDED`-classified item —
  its anchor value must stay as-is so the regression test keeps flagging it until a follow-up ticket
  resolves it.
- Do not skip the `cause`-citation requirement in Classify Drift — every `EXPECTED_DRIFT` classification
  must name a specific commit/ticket ID, never "matches a recent pattern."
- Do not assume `data/calibration/` is committed to git — it is not tracked (matching the repo's
  `data/runs/` cleanup convention); `mode=fast` requires a recent local calibration run to already exist.

## 6. The nightly (TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE)

`.github/workflows/simq-nightly.yml` replaces test.yml's old informational `simq-grade-drift` job (fast keys only, `|| true`, never red). Comparator: `tools/rpg_measure/simq_nightly.py`.

- **Cadence:** every day at 17:37 UTC on main (schedule; GitHub usually starts it several hours late), or by dispatch. It runs every anchored key at k0 under audit_mode on GitHub runners (4 shards, one commit resolved once by the plan job). Rows go to the `simq-nightly-rows` artifact (scheduled runs only, 14 days); a dispatch or a `confirm_keys` run never becomes a baseline.
- **Baseline:** the newest completed scheduled main run whose rows artifact is unexpired, whatever its conclusion (a red night must be able to become the next baseline). First night, or no artifact: nothing is compared, so the night is red for that reason; its moves are judged against the pins only, and it uploads its rows, so the next night has one. A baseline LOOKUP that fails (API error, an artifact that is listed but will not download) is not "no baseline": the night is red as a `baseline` run failure and uploads no baseline rows, so the next night keeps the last good one. A key whose baseline row is missing or failed is judged against the pins only (listed "no baseline row"), never as a move.
- **Against the pins:** `simq_pillar_compare.compare_pillar`, the rule the pytest anchor tests use: grade within ±1 band, score within max(0.05, 20% of the anchor), no-data and at-the-line cells as pinned.
- **Against last night:** a pillar moved when its grade letter changes, its status flips (own section) or its score moves by more than max(0.05, 20% of last night's score).
- **NEW vs KNOWN:** NEW = moved against last night, or out of the pins now but not last night. KNOWN = out of the pins both nights with no move between. A move back inside the pins is listed as improved. These are listings and raise no alarm.
- **Red:** only for a dramatic change, a failed run of a pinned key, or no earlier night to compare with, whether the lookup failed or found none (owner #1093 8052442722). Dramatic, per pillar over the pinned keys that ran both nights: **data lost**, at least half of the runs that had data have none (all of them when fewer than 10 had data); **grade moved**, at least half of the runs with data both nights moved a grade or more in the same direction (10 runs or more). The report starts with the reason: pillar, rule, how many of how many. Known limit: a slow slide over several nights does not fire.
- **Merge range:** on a NEW, improved or status-flip night the report lists the first-parent merges on main between last night's head and tonight's that touch `src/`, `data/` or `config/simulation_quality/`; one touching a scorer (`src/simulation_quality/`) or the anchors is flagged as its own cause.
- **Seat-readable post:** scheduled runs on main keep one rolling issue (label `simq-nightly`) tracking the reasons for a red night; it opens or updates on a red night, not on a move, comments NEW/RESOLVED only when the set of reasons changes, and closes on a green night (the core is `rpg_gate_issue.run_tracker`).
- **Keys without a pin:** the plan also runs each anchored 200-tick key at 1,000 ticks (same world, profile and seed), unless that key is anchored itself. Their rows are marked `unpinned` in the rows file. They are never compared with a pin or with the night before and never make the night red; the report has a short section with, per pillar, how many of them have a score beside the same number for the 200-tick keys, and names the failed runs (TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS).
- **Confirm:** dispatch with `confirm_keys` and two SHAs reruns each key at seed offsets k=1..8 on both and reports the median score move. It runs a copy of the dispatch ref's script, so it works on shas that predate the script; the earliest supported sha is df3cb7256 (the checkout must carry `simq_run_record`, `simq_pillar_compare` and `evaluate_simq`).
- Re-anchoring stays with `tools/test_architecture/simq_reanchor.py` after a planner ruling; the nightly never writes pins.

A tracked id is `pillar/(all keys)/rule` or `key/(all)/failure`.
