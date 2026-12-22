---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS
artifact_type: test_plan
phase: open
date: 2026-12-20
tags: [testing]
---

# test_plan for TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS

## Proof Plan

- Level: unit tests on GitHub CI (no `src` import: fake spies, fake kernel, fake process); one host cell for AC2 through the queue.
- Proof kind: one positive and one negative case per library rule; a negative control per check (the check bites when the fault is present).
- Oracle source: the ticket's AC1 list; for AC2, `tools/test_architecture/rpg_gate_run` / `arm_child.final_hash` for the same cell as the independent hash.
- Expected effect: every blind-spy case, the pin mismatch, the twin mismatch and a bad `cells.spies` each end as a STOP with the spy and cell named; a clean run passes and prints each spy's summarise lines; AC2's hash list equals the gate run's hash for crowded_frontier seed 42, 1000 ticks, and equals its no-spy twin.
- Selected commands: `gh workflow run test.yml --ref <branch>` (Tools a-e/f-z run tests/tools; Architecture runs tests/architecture); host: one queued job for AC2.

## Cases
- Blind spy: patch spy with zero calls; patch target module path that does not resolve; target not patched (call count 0 while another spy fires); reader spy with no rows on a cell with bodies; reader spy on an empty cell (not blind); reader spy with no patch targets (valid).
- Pins: unchanged sha passes; changed spy file sha is a STOP; changed target-module sha is a STOP; target dotted path resolving to a package `__init__.py`.
- Twin: equal final hash passes; unequal is a STOP; one twin per world (count of twin runs = number of worlds, asserted); a spy that perturbs only one world is caught by that world's twin.
- Blind exemptions: `min_calls` 0 for an exempted world gives a note with its reason; a silent spy in a non-exempt world is a STOP; zero exemption reason is a config error.
- Base vs head: a target module whose sha differs between base and head is a note, not a STOP; base and head load the same spy file.
- Cell json: `schema: 1` and params sha present; resume skips only a cell in the same job dir with the same params sha, and the report lists resumed cells.
- Config: `cells.spies` unknown name, wrong type, duplicate; `hash_every` zero; empty list valid.
- Resume: a cell with an out json and matching params sha is skipped; a different params sha re-runs.
- Report: each spy's summarise lines appear; the `.out` ends with the stage summary line; a missing summary is a failed step (runner rule).
- Probe host (fake kernel): hash spy records every N ticks; one json written; a blind spy lands in `blind`; non-PINNED kernel refused.
- Import guard: `*_summary.py` modules import without `src` (asserted by importing them in a subprocess with `src` shadowed).
- Spy rules: a spy that raises is counted, `errors > 0` is a STOP, the first N texts are in the cell json; a hook that stores a live object is caught by a json round-trip check (the cell json must serialise with plain types); a process-pool kernel makes the blind STOP text say "target may run in worker processes"; the executor class and pool kind are in the cell json.
- Twin divergence: a twin whose per-tick hashes differ names the first differing tick.
- Hook context: `on_end(ctx)` reaches `ctx.run_dir`; one ctx shape goes to `on_tick`, `on_call` and `on_end`.
