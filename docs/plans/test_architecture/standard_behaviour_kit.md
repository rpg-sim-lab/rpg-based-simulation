---
status: active
layer: testing
authority: P2
audience: agent
tags: [testing, architecture, planning]
---

# Standard behaviour kit: one reusable base-vs-head run per PR (plan)

Status: APPROVED_WITH_NOTES by lead-planner-u24 on 2026-12-18 (see "Lead rulings"); ticket 1 filed. Basis: owner #1093 7836193209 (delivery speed-ups; a frozen-list exception because it is a speed-up), relayed by lead-planner-u24 on 2026-12-18. **Owner rule #1093 8024911069 (2026-12-24) replaced the per-PR run this plan was written for:** before a behaviour PR merges it needs green CI, one
real-kernel scenario and one review, with no full-world run. The kit is run when a planner asks for it. Rules it was written to meet:

- the four per-day hunger rows before a food-touching merge (#715 6999193768, 6999218200; no longer required, 8024911069);
- @slow tests: no sweep per PR (#1093 8024911069, which replaced 7709730784); a job config can still ask for them;
- every host run takes a slot.

## Problem

Each behaviour PR today gets a hand-written kit (lane B's q92 for item 6 R1, q94 for R2). These kits live only on the measurement disk, with base, head, worlds, seeds and ticks hard-coded, and each prints its own summary. Writing and reviewing a kit costs a seat about a day per PR, and kits drift: q92 and q94 already differ in sections and table versions.

## What exists (inventory 2026-12-18, read-only)

| Block | Exists | Gap |
|---|---|---|
| Per-tick state hash, first-diff tick | `CanonicalStateHasher` (src/engine/checkpoint.py); lane B `leash_twin_probe.py` per-tick hashes; `first_difference()` in lane B `hunger_rows_table_v2.py` | disk-only; first-diff only inside the hunger cells |
| Four per-day hunger rows, unresolved crossings vs base | lane B `hungerkit/hunger_spy.py` + `hunger_rows_table_v2.py`; a GitHub Actions copy on `evidence/measurement-stage-ci-kit` (`tools/rpg_measure/measurement_stage_ci/`) | not tracked on main; worlds hard-coded; tied to a directory layout |
| Predation by kind pair | lane B `food_taboo_pair_probe_v2.py` (run mode wraps `hostility.relation`), table section D, STOP lines | mixed with taboo-only sections |
| SimQ k0 grades | `grade_anchors.json`, `simq_audit_rows.py --key`, `simq_pillar_compare.py` | anchor-key sample undefined (TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS, closed without implementation, owner #1093 8067514804) |
| Touched-domain tests | `route_scope.py` / `impact_report --route` | excludes @slow by design; maps 5 domains; q94 hand-lists domains |
| mypy, code health, ruff, import contracts | q94 section 1 (fresh mypy cache, `mypy_baseline filter`) | disk-only; base hard-coded |
| Host slot | `lib/busy_gate.sh` v4, host queue (`host_ask/approve/wait/runner`) | kit must take `BASE_WANT`/`HEAD_WANT` |

## Shape

One command: `kit run --base <40-hex> --head <40-hex> [--config <yaml>] --out <dir>`. It runs inside a host slot (it checks the host queue and busy_gate itself; rc 9 is a stop), builds base and head as detached worktrees off the root disk, and writes one report (`report.md` plus `report.json`). A stopped run may be restarted in the same `--out`: only its passed cells are reused (details: `tools/test_architecture/behaviour_kit/README.md`, "Restarting a stopped run").

1. **Preflight.** Full shas only. Pinned helper shas, tool versions and the config hash go into the report header. The tree is checked clean before and after the run, including `data/runs`.
2. **Static, base vs head.** ruff, mypy with a fresh cache through `mypy_baseline filter`, code health, import contracts. A new finding on head is a FINDING.
3. **Cells.** For each (world, seed) in the config, one instrumented run per side. A single pass records:
   - the per-tick canonical hash;
   - the hunger spy's per-day data;
   - predation events by (predator kind, prey kind).

   Outputs:
   - the first-diff tick per cell (or "identical");
   - the four per-day hunger rows per side, plus unresolved crossings on head that base lacks (each is a FINDING);
   - predation pair counts, base vs head, with generic STOP lines: a new same-kind or person-on-person pair appears. A kind that goes extinct on head and not on base is a finding to disclose, not a STOP (owner #1093 7883066824).

   A spy-neutrality control (instrumented final hash equals the uninstrumented final hash) runs on one cell per kit run. The full matrix runs only when a probe version changes.

   As built (TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS): the stage runs `tools/rpg_measure/behaviour_probes/cell_probe.py` per cell with spy plugins from `tools/rpg_measure/behaviour_probes/spies/` (`state_hash` always on; more by `cells.spies`). The library owns the checks no spy can skip: a blind spy (too few calls, an unresolved target, an empty reader) is a STOP, a spy error is always a STOP, a spy-file or target-module sha that differs from the job's pins is a STOP (a patch spy without a pin is a STOP, a reader spy without one a note; `behaviour_kit job` renders the pins from the spy files and the head commit into `cells.pins`, `params.json` and the params sha), a `hash_every` longer than the run or a twin that compared no hash is a STOP, and one `state_hash`-only twin per world on head must match the spied run tick by tick. `behaviour_kit job` takes optional `--worlds --seeds --ticks --spies` (validated through the config layer) to render a smaller job; the job prints and records them. TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN added: summary findings and stops (complete base and head matrix only); pins over summary and data files; a STOP for a module-level patch target that another `src` module imported by name; the first differing hashed tick per base and head pair; and optional `--hash-every`, `--twin-all`, `--recording off` and `--cause-record on` (settings in the README of the kit). The report also lists deaths by cause, victim and killer per world and seed, base beside head, from each cell's own cause record (on by default; twins run without it); a side with no usable record reads "not measured".
4. **SimQ k0.** `simq_audit_rows --key` over the anchor sample on head, then `simq_pillar_compare`, giving a per-pillar in-band, out-of-band or at_the_line table. The anchors are the reference, so no base run is needed.
5. **Tests.** Changed paths are mapped to test dirs by a selector that uses `-m "not slow and not extra_slow"` (#1093 8024911069; a job may set `not extra_slow` to run @slow), always adds tests/mechanic_scenarios and tests/architecture, and adds every test file that names a changed module. The step checks that the tests collected match the tests that ran, and greps for INTERNALERROR. Reds are rerun on base and compared by test id; a red also red on base is "pre-existing".
6. **Report.** One header (shas, config, versions, host-slot id), one section per stage, a FINDINGS list and a STOP list, and the list of @slow tests (collected vs ran, read from the run output), ready to paste into a PR body. Exit code: 0 clean, 1 FINDINGS, 2 STOP, 9 host busy.

The kit reports; it never decides. A FINDING goes to the PR's planner, and a STOP goes to rpg-planner and the lead.

## Where the code lives

- `tools/test_architecture/behaviour_kit/` (testing-planner's lane): the runner, config loader, test selector, report schema and table logic. These parts do not import `src`, so their unit tests run on GitHub CI (owner ruling of 2026-12-14 on CI instead of the host).
- `tools/rpg_measure/behaviour_probes/`: the probes that import `src` and run the Kernel (hash recorder, hunger spy, predation counter), ported from lane B. They are RPG observability, so rpg-planner reviews what they measure. Their tests need a host slot.
- The default config `tools/test_architecture/behaviour_kit/default.yaml` holds worlds, seeds, ticks and the anchor-key sample (sim settings belong in data files).

## Tickets (proposed, in order)

1. Runner, config, report schema, static stage, and the preflight and tree checks. Unit tests run on fixtures built from a real q94 output (mutants use the real data shape).
2. Cell probes: the per-tick hash plus first-diff, the hunger rows and the predation pairs, ported from q92/q94 with their taboo-only parts dropped; the spy-neutrality control. rpg-planner reviews them. Host-slot runs.
3. Test selector with @slow: an `--include-slow` mode in `route_scope` or a kit-local selector, plus collected-vs-ran and reds-by-id against base.
4. SimQ k0 stage. It depends on rpg-planner defining the anchor sample (the open ticket above).

Ticket 1 goes first. Tickets 2 and 3 can run in parallel. Ticket 4 waits for the sample. Acceptance for the whole set: one kit run on a real past PR (#1158 base/head) reproduces q92's hunger table bit for bit.

## Open questions

- (Q1, rpg-planner) World matrix: the lane B kits use 3 worlds x seeds 42/123/456 x 7200 ticks, while the CI gate uses `rpg_gate/config.yaml` (seeds 42-46, 5000 ticks). Which one is the kit default? Proposal: lane B's, because the hunger rows need multi-day runs; the CI gate keeps its own.
- (Q2, rpg-planner) Probe ownership: is `tools/rpg_measure/behaviour_probes/` acceptable, with rpg-planner reviewing the probes and testing-planner the runner?
- (Q3, lead) Runtime budget: q94 took hours. Is one kit run per PR (not per push) the rule, with a rerun only when the head changes behaviour code?
- (Q4, lead) Does the standing hand-written kit rule (q-numbers per PR) end when ticket 1 and ticket 2 land, or only after all four?

## Lead rulings (lead-planner-u24, 2026-12-18)

- Q3: the kit runs once per PR, on the head that goes to readiness. It reruns only when that head changes `src/` or `data/` against the last kitted head, or when a merge of main brings in `src/` or `data/` commits (the base moved). Docs, tests, tools or frontend changes alone need no rerun. The report header records the kitted head, and the lead compares it with the PR head at the merge check.
- Q4: the hand-written per-PR kit rule ends when tickets 1, 2 and 3 have landed; ticket 3 is needed for the @slow owner rule 7709730784. Until ticket 4 lands, SimQ k0 is a hand step (`simq_audit_rows` over the anchor sample), listed as such in the PR body. (7709730784 is replaced by 8024911069: the default run has no @slow sweep.)
- Preflight asserts the mypy and pytest versions against `uv.lock` (#1045 7555724547); recording them is not enough.
- Stages run strictly in series. The tests stage never overlaps the cells stage, because busy_gate counts the kit's own pytest as heavy (rc 9 is a stop).
- Cleanup: the kit deletes its own `data/runs` by run id (`done_checker_static.py --clean-data-runs`, S12 7412804725) and its pytest basetemps after the `.out` is written (S11 7189519258). It lists the deleted ids in the report.
- A stage passes only on a non-empty output that ends in its summary line. rc 0 alone is not a pass.
- Ticket 2 names the exact q92 hunger-table file and its sha256 as the acceptance reference.
