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

- `tools/rpg_measure/behaviour_probes/spies/__init__.py`: `@dataclass(frozen=True) SpyDecl(name, kind, patch_targets, hooks)`; `kind` is `"patch"` or `"reader"`; `hooks` is a small object with `on_tick(ctx, tick)`, `on_call(ctx, target, args, kwargs, result)` (patch kind), `on_end(ctx) -> rows` (reader kind), `records() -> dict`. One `ctx` shape goes to every hook: `ctx.kernel`, `ctx.run_dir` (the run's output path, so a reader spy can read a written record such as the per-body cause record), `ctx.world`, `ctx.seed`, `ctx.ticks` (rpg-planner change 5). A spy module exposes `SPY: SpyDecl`. `load(name)` imports `tools.rpg_measure.behaviour_probes.spies.<name>`.
- `.../spies/state_hash.py`: the built-in `state_hash` spy (named so it does not shadow the builtin `hash`; always on) (reader-less, tick hook): per-tick `CanonicalStateHasher.get_hash(kernel.state)` every `hash_every` ticks; summary lines in `state_hash_summary.py`.
- `.../spies/<name>_summary.py`: `summarise(records) -> List[str]`, stdlib only, importable on CI.
- `tools/rpg_measure/behaviour_probes/cell_probe.py <world> <seed> <ticks> <out.json> --spies a,b [--hash-every N]`: builds with `rpg_gate_run.build_kernel`, requires PINNED (same rule as `arm_child`), applies each patch spy's targets via a library wrapper that counts calls, runs ticks calling hooks, writes ONE json: `{world, seed, ticks, final_hash, spies: {name: {records, calls}}, blind: [...], runner}` and exits 0; a blind spy is recorded in `blind`, never silently dropped.
- `tools/test_architecture/behaviour_kit/cells_stage.py`: the stage (replaces the `NotAutomated` cells entry): builds the matrix from `cells.worlds x seeds` at `cells.ticks`, runs `cell_probe` per cell through `ctx.process` into its own `.out`, then the checks below, then the report lines. Its `.out` summary line ends the file.
- `tools/test_architecture/behaviour_kit/spy_pins.py`: stdlib only. `resolve_target(tree, dotted) -> Path`, `pin_for(tree, spy) -> {spy_file: sha, modules: {path: sha}}`, `compare(params_pins, tree) -> stops`.
- `tools/test_architecture/behaviour_kit/config.py`: `cells.spies` (list of names; empty allowed = hash only), `cells.hash_every` (positive int, default 1). Unknown spy names are validated against the directory listing at config time.
- `default.yaml`: `spies: []`, `hash_every: 100` as data.

### Spy rules (rpg-planner review, 2026-12-20; written into the spy API docstring)

1. `on_tick` runs after the tick's authoritative apply (post-commit state) and every hook has read-only access; a spy that writes the kernel or state is a defect (the twin hash catches it).
2. A hook copies plain values, ids and kinds only, and never keeps a reference to a live state object past the hook, so records cannot change after the fact and the json never serialises live objects.
3. Patch spies patch apply-path or main-process functions. `src/engine/worker_manager.py` can run a `ProcessPoolExecutor`: a target that runs in a worker process shows 0 calls in the parent. For predation, patch the kill/death apply, not the attack decision (which can be refused).
4. The cell json records the kernel's executor class and pool kind (as `arm_child` does); the blind-spy STOP text says "target may run in worker processes" when the pool is a process pool.
5. A spy exception is counted per spy (`errors` and the first N texts in the cell json) and is never swallowed into a pass; `errors > 0` is a STOP unless the spy declares otherwise.

### Library-owned checks (a spy cannot skip them)

Base vs head (R1): the cells stage runs the matrix on both trees. The spy files and `cell_probe` load from one fixed place, the kit's own tools tree, for both sides, so base and head are measured by identical spies; only the patch targets resolve per side (inside each tree). A target module whose sha differs between base and head is expected in a behaviour PR: it is a note, not a STOP.

(a) Blind spy (R3): a patch spy with fewer than `min_calls` (default 1) calls on a cell, a target module path that does not resolve or was not patched, or a reader spy returning no rows for a cell with bodies is a STOP naming spy and cell. Zero calls can be legitimate (a predation spy in a world with no predators): `SpyDecl.exempt_worlds` maps a world to a reason, and an exempted silent spy is a note carrying the reason, not a STOP.
(b) `state_hash` built-in, always on; its final hash is the twin and AC2 comparison value.
(c) per-cell env: `PYTHONHASHSEED=0`, `python -B`, timeout.
Pins (R2): the job params carry the pins (sha256 of each spy file and of every target module) rendered at job time; the stage compares them with the tree at run time before any cell runs, so a reviewed job runs what was reviewed. A mismatch is a STOP. Pins guard against the job and the tree drifting apart; base-vs-head differences in target modules are the note above, never a pin failure.
Twin (R4): after the matrix, one twin cell per world (cell 0 of each world) with `state_hash` only; its per-tick hashes (at `hash_every`) must equal the spied run's, or STOP naming the first differing tick (as the q147 gate probe does); the final hash is also compared. A perturbing spy may touch only one world's code path, so one twin per world. No "rerun the whole matrix when a spy sha changes" clause; pins cover that.
Cell json (R5): every cell json carries `schema: 1` and the kit params sha. Resume only inside the same job dir and the same params sha; the report lists the resumed cells.

### Order and AC map

1. AC1 first: spy API + `spy_pins` + `cells_stage` with a fake process and fake probe outputs; unit tests listed in test_plan.md. No host.
2. `cell_probe` written against the API; its CI test uses a fake kernel (monkeypatch `build_kernel`, so no `src` import on CI).
3. AC3: mypy/code-health/architecture on CI via PR checks.
4. AC2 (R6): one host cell through the queue after rpg-planner's HOST GO. The job script is rendered by `behaviour_kit job --stages cells --spies state_hash ...` from the #1177 template, never hand-written; if the template lacks something the cells stage needs, stop and tell testing-planner.

### Scope guards

No src change; no hunger/predation spy; no job template change in this ticket (note the template's cells support as a follow-up if needed); rpg-planner reads `spies/__init__.py` (what a spy may measure).

## Open questions for the planner

- Q1: `spies/hash.py` as a spy file inside the package vs built into `cell_probe` (the ticket says "built-in `state_hash` spy"). Plan: a package file, always loaded, so it is a plugin by the same API.
- Q2: `standard_behaviour_kit.md` is cited by the ticket but is not in this tree; confirm the intended path.
