---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS
artifact_type: plan
phase: open
date: 2026-12-20
tags: [testing]
---

# plan for TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS

## Design (one use-case coupling check: what is reusable, what is one question's)

Reusable: the probe host, the spy declaration, the checks (blind, twin, pins), the cells stage. One question's: a spy file and its summary file, plus a `cells.spies` line.

### Files (all under tools/, no src change)

- `tools/rpg_measure/behaviour_probes/spies/__init__.py`: `@dataclass(frozen=True) SpyDecl(name, kind, patch_targets, hooks)`; `kind` is `"patch"` or `"reader"`; `hooks` is a small object with `on_tick(kernel, tick)`, `on_call(target, args, kwargs, result)` (patch kind), `on_end(kernel) -> rows` (reader kind), `records() -> dict`. A spy module exposes `SPY: SpyDecl`. `load(name)` imports `tools.rpg_measure.behaviour_probes.spies.<name>`.
- `.../spies/hash.py`: the built-in `hash` spy (reader-less, tick hook): per-tick `CanonicalStateHasher.get_hash(kernel.state)` every `hash_every` ticks; summary lines in `hash_summary.py`.
- `.../spies/<name>_summary.py`: `summarise(records) -> List[str]`, stdlib only, importable on CI.
- `tools/rpg_measure/behaviour_probes/cell_probe.py <world> <seed> <ticks> <out.json> --spies a,b [--hash-every N]`: builds with `rpg_gate_run.build_kernel`, requires PINNED (same rule as `arm_child`), applies each patch spy's targets via a library wrapper that counts calls, runs ticks calling hooks, writes ONE json: `{world, seed, ticks, final_hash, spies: {name: {records, calls}}, blind: [...], runner}` and exits 0; a blind spy is recorded in `blind`, never silently dropped.
- `tools/test_architecture/behaviour_kit/cells_stage.py`: the stage (replaces the `NotAutomated` cells entry): builds the matrix from `cells.worlds x seeds` at `cells.ticks`, runs `cell_probe` per cell through `ctx.process` into its own `.out`, then the checks below, then the report lines. Its `.out` summary line ends the file.
- `tools/test_architecture/behaviour_kit/spy_pins.py`: stdlib only. `resolve_target(tree, dotted) -> Path`, `pin_for(tree, spy) -> {spy_file: sha, modules: {path: sha}}`, `compare(params_pins, tree) -> stops`.
- `tools/test_architecture/behaviour_kit/config.py`: `cells.spies` (list of names; empty allowed = hash only), `cells.hash_every` (positive int, default 1). Unknown spy names are validated against the directory listing at config time.
- `default.yaml`: `spies: []`, `hash_every: 100` as data.

### Library-owned checks (a spy cannot skip them)

(a) blind-spy: patch spy with zero calls on a cell that has bodies, or a target module path that does not resolve or was not patched; reader spy returning no rows for a cell with bodies. Result: STOP naming spy and cell.
(b) `hash` built-in; its final hash is the twin and AC2 comparison value.
(c) per-cell env: `PYTHONHASHSEED=0`, `python -B`, timeout, and a `resume` marker file per cell (skip a cell whose out json exists and whose params sha matches).
Pins: params carry `pins` per spy; mismatch is a STOP (`spy_pins.compare`), checked in the stage before any cell runs, from the tree under test.
Twin: after the matrix, run cell 0 with `--spies hash` only; final hashes equal or STOP; if the spy file sha differs from the recorded pin for the base side, run the twin over the whole matrix.

### Order and AC map

1. AC1 first: spy API + `spy_pins` + `cells_stage` with a fake process and fake probe outputs; unit tests listed in test_plan.md. No host.
2. `cell_probe` written against the API; its CI test uses a fake kernel (monkeypatch `build_kernel`, so no `src` import on CI).
3. AC3: mypy/code-health/architecture on CI via PR checks.
4. AC2: one host cell through the queue after rpg-planner's HOST GO; the job script comes from the existing job template once it supports `cells` (otherwise a hand script, flagged).

### Scope guards

No src change; no hunger/predation spy; no job template change in this ticket (note the template's cells support as a follow-up if needed); rpg-planner reads `spies/__init__.py` (what a spy may measure).

## Open questions for the planner

- Q1: `spies/hash.py` as a spy file inside the package vs built into `cell_probe` (the ticket says "built-in `hash` spy"). Plan: a package file, always loaded, so it is a plugin by the same API.
- Q2: `standard_behaviour_kit.md` is cited by the ticket but is not in this tree; confirm the intended path.
