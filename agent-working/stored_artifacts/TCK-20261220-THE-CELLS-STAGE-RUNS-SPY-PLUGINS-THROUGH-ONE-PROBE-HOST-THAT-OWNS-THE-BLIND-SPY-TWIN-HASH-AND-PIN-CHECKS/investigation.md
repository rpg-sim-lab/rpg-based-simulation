---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS
artifact_type: investigation
phase: open
date: 2026-12-20
tags: [testing]
---

# investigation for TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS

## Read (all on origin/main f294d0dca+, merged into this branch)

- `tools/test_architecture/rpg_gate_run.build_kernel(world, seed, run_id)`: the pinned kernel (PROD_SMALL, PinnedNormalGovernor, LocalSequentialExecutor, audit_mode, no_frame_pacing). The probe host builds through it; it is the one place that decides what a pinned cell is.
- `tools/rpg_measure/arm_child.py` (`main`): the existing one-cell child. It builds the kernel, refuses a non-pinned kernel (`pinned_runner.require_pinned`), takes start and final hash with `CanonicalStateHasher.get_hash(kernel.state)`, ticks, shuts down, writes one JSON and removes its run dir. The probe host copies this skeleton and adds the spy loop; it does not re-derive the pin rules.
- `tools/rpg_measure/cognition_rerun_tally_spy.py` and the other `*_spy.py` files: each hand spy patches functions (`wrap_*` that return a wrapper), keeps counters, and writes into the out json. This is the repeated harness: the patching, the "did it fire" check and the pin of the spy's own sha are redone in every kit.
- `tools/rpg_measure/pinned_check.py` and `kit_preflight.py`: host pinning and tree checks; they stay in the kit templates, not in the probe host.
- `tools/test_architecture/behaviour_kit/`: `stages.py` registers `cells` as `NotAutomated`; `config.py` validates `cells` with keys `worlds, seeds, ticks, timing` and rejects any other key; `runner.py` runs one command into a `.out` and judges it by file (non-empty, last line = summary regex, rc allowed); `static_stage.py` holds `Context` (repo, python, base, head, trees, out, config, process, git, gate). The tests stage (#1180) is the model for a stage with a fake `process`.
- `docs/plans/test_architecture/standard_behaviour_kit.md` (named in the ticket) is not in this tree; the kit's design is in its README and the merged tickets. Flagged for the planner.

## Findings that shape the plan

1. The spy API must keep `summarise` in a module with no `src` import (ticket), so a spy is two files: `<name>.py` (runtime: hooks, patch targets; imports `src`) and `<name>_summary.py` (stdlib only). The library, not the spy, loads the runtime file inside the host child only.
2. A patch spy's blind-spy check needs the number of calls through each patch target; the library wraps the target itself (the spy supplies a `make_wrapper`-free declaration: target path plus a record callback), so zero calls is counted by the library and a spy cannot forget to count. That makes (a) a library guarantee instead of a convention.
3. Pins: the sha256 of the spy file and of every module that holds a patch target is read from the tree under test and compared with the job params. A target's module is found from the dotted path by `importlib.util.find_spec` inside the child, but the pin must also be checkable by the stage without importing `src`: the stage resolves `a.b.c.func` to `<tree>/a/b/c.py` (or `a/b/c/__init__.py`) by path. A path that does not resolve is a STOP.
4. Twin check: one no-spy run of one cell per kit run (the matrix's first cell), compared by final hash; on a changed spy-file sha (against the pin recorded in the params for the base tree) the twin runs on the full matrix. The twin is just `cell_probe` with `--spies hash`.
5. Cost: one cell at 7200 ticks per world/seed in the default matrix is 9 cells; the twin adds 1 (or 9). Timing cells are out of scope here.

## Risks

- A patch spy that wraps a function imported by name (`from x import f`) in another module is not reached by patching `x.f`. The pin check only proves the declared target module is unchanged; the call-count check is what catches this, so blind-spy FAIL is not optional.
- Hash spy cost: `CanonicalStateHasher.get_hash` every tick is slow. The built-in `hash` spy records every `hash_every` ticks (config, default 1 for AC2's 1000-tick cell; the matrix may set a coarser value by data). The twin compares the final hash only.
