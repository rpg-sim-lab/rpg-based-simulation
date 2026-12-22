---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS
phase: done
date: 2026-12-20
tags: [testing]
---

# TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS

## Title
The cells stage runs spy plugins through one probe host that owns the blind-spy, twin-hash and pin checks

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Speed lever (lead, owner #1093 7884003786): per-ticket hand kits (the people-taboo ticket had 18 scripts and 5 versions of its main kit, 60-445 diff lines per review loop) re-implement the same harness each time. rpg-planner agreed on 2026-12-20 to split kit #2 (TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-...). This ticket is the library half, built in the testing lane. The hunger and predation spies stay in kit #2 (rpg lane) as the first plugins.

## Scope
1. Spy API, `tools/rpg_measure/behaviour_probes/spies/__init__.py` (rpg-planner reviews what spies measure; the API is testing's). A spy declares:
   - `name`;
   - `patch_targets` (dotted functions; may be empty);
   - `kind`: `patch` or `reader`. A reader spy calls an existing reader after the run with no patching, e.g. the per-body cause record from TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES once it lands;
   - its per-tick/per-day record hooks;
   - `summarise(records) -> lines` in a separate module with no `src` import, so it can be tested on CI.
2. Probe host, `tools/rpg_measure/behaviour_probes/cell_probe.py <world> <seed> <ticks> <out.json> --spies a,b`. It builds via `rpg_gate_run.build_kernel`, loads the listed spies, runs and writes one JSON. The library, never a spy, enforces:
   - (a) blind-spy FAIL: a patch spy with zero calls, or a target module not patched; a reader spy that returns no rows for a cell with bodies;
   - (b) the per-tick CanonicalStateHasher hash as the built-in `hash` spy;
   - (c) per-cell env (PYTHONHASHSEED=0, -B, timeout) and resume markers.
3. Pins: the job params carry, per spy, the sha256 of the spy file and of every module that holds a patch target, read from the tree under test. A mismatch is a STOP, so a spy can't silently go blind after a refactor (rpg-planner (b), the complexipy lesson).
4. Twin check in the library: a no-spy twin run of one cell per kit run must end on the same final hash as the spied run, on the full matrix when a spy file's sha changes.
5. Cells stage wiring in `behaviour_kit`: `cells.spies` in default.yaml (data edit); the stage runs the matrix after static, never alongside tests, and puts each spy's summarise lines in the report. Its summary line ends the `.out`.

## Out of Scope
The hunger and predation spies and their table rows (kit #2). The job-script generator (TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS). Any `src/` change.

## Acceptance Criteria
- AC1 (CI): unit tests with fake spies and a fake kernel cover each blind-spy FAIL case, a reader spy with no patch targets, the pin STOP on a changed module sha, the twin mismatch, and config validation of `cells.spies`.
- AC2 (host, rpg-planner's HOST GO): one cell (crowded_frontier, seed 42, 1000 ticks) with `--spies hash` plus its no-spy twin gives equal final hashes, and the run's hash list equals rpg_gate_run's own hash for that cell.
- AC3: mypy, code health and tests/architecture are clean.

## Related Tickets
TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN (rpg lane; its spies plug into this); TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT (#1166); TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES (rpg; the first reader spy).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
Lane B people-taboo kits (measurement disk) as the inventory of the repeated harness.

## Related Code Areas
tools/rpg_measure/behaviour_probes/, tools/test_architecture/behaviour_kit/, tools/test_architecture/rpg_gate_run.py

## Assumptions / Open Questions
None. rpg-planner agreed to the shape, the split and the pin rule on 2026-12-20.

## Durable state, lifecycle and clocks
None (run outputs only).

## Problem
On main the cells stage is registered as a hand step (`tools/test_architecture/behaviour_kit/stages.py:28`), so each measurement question gets a new hand-written kit that repeats tree setup, pins, env, resume and blind-spy guards, and each repeat costs a review loop.

## Approach
One probe host and spy API; the library owns the shared checks; a question becomes one spy file plus a config line.

## Revert Path
Revert the PR; the cells stage is not registered, and hand kits stay possible.

## Implementation Notes
- Spy API and loader: `tools/rpg_measure/behaviour_probes/spies/__init__.py` (a spy file is plain constants plus `make_hooks()`; it imports nothing from the library, so it loads by file path from the kit's own tree for both sides). Built-in `state_hash.py` and its summary.
- Probe host `tools/rpg_measure/behaviour_probes/cell_probe.py` (same PINNED rule as `arm_child`, one json per cell, blind spies in `blind`, spy errors counted). Pins `tools/test_architecture/behaviour_kit/spy_pins.py`. Stage `cells_stage.py` replaces the `NotAutomated` cells entry; config keys `cells.spies`, `cells.hash_every`, `cells.pins`.
- Template gap found and closed in scope (testing-planner ruling, 12-22): `host_job.sh.tmpl` had no way to render a one-cell job (it ran the whole default matrix, 21 cells x 7200 ticks). `behaviour_kit job` now takes optional `--worlds --seeds --ticks --spies`, validated through the config layer at render time, applied to the job config by one extra step that also records them (`overrides.json` and an `echo` line). With no overrides the render equals the old one except the four template/params sha header lines (pinned by a test on the old body's sha256); the golden was regenerated for the new template sha only.
- The existing run tests listed cells as a hand step; they now list only the stages that still are.
- AC2 needs the host: one cell via the queue, then the run's final hash is compared with `rpg_gate_run` for the same cell.

## Test Summary
- AC1: `tests/tools/test_behaviour_kit_cells_stage.py` (spy API refusals, probe host with a fake kernel, pins, config, stage with a fake process: blind, exempt, error, twin per world, pin STOP, schema, resume, host busy) and the job override tests in `tests/tools/test_behaviour_kit_job.py`; CI `Tests` green on the branch (AC1 head 1d8aad2ec; re-run on the PR head).
- AC2 (host, rpg-planner approved): q235, the cells stage on crowded_frontier s42, 1000 ticks, head fd19041ae, base 588b845a1: exit 0, cells PASS, no findings or stops; the no-spy twin's 10 per-100-tick hashes and its final hash equal the spied run; base and head share final hash ac4aa5d3bcdc2ca09c605a01df4dc3daadf39c771948cd2ebd11334836ada4fb. q236, one `arm_child.py` run (the gate arms' runner) of the same cell at the same head: HOST JOB ENDED rc=0 (hashes equal), so the probe host builds and steps the world as the gate's runner does. Outputs under /mnt/data2/rpg-measure/testing-branch-scope/testing-cells-spy-library_fd19041ae_r1 and _r2.
- AC3: CI `Tests` green on head fd19041ae (the architecture, tools and mypy jobs are part of that workflow).

## Files Changed
- `tools/rpg_measure/behaviour_probes/` (new: `cell_probe.py`, `spies/`), `tools/test_architecture/behaviour_kit/{cells_stage,spy_pins,config,job,stages}.py`, `default.yaml`, `templates/host_job.sh.tmpl`.
- `tests/tools/test_behaviour_kit_cells_stage.py` (new), `test_behaviour_kit_job.py`, `test_behaviour_kit_run.py`, the job golden fixture.

## Completion Summary
AC1 (unit tests, CI green), AC2 (q235 cells stage, q236 arm_child cross-check, hashes equal) and AC3 (CI green) met. The cells stage is registered; a measurement question is now one spy file plus a `cells.spies` line, with the blind-spy, twin-hash and pin checks owned by the library.
The first reader spy comes from the rpg lane. Planner review 1204#7934348588 B1 (pins silently off) fixed: `behaviour_kit job` renders pins into `cells.pins`; a patch spy without a pin is a STOP, a reader spy without one a note. N1 (twin on zero hashes, `hash_every` > ticks) is a STOP; N2 documented (a spy error always stops).
