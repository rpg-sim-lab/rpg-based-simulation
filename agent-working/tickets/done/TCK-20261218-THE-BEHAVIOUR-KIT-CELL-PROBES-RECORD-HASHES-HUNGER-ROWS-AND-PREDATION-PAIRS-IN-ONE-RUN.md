---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN
phase: done
date: 2026-12-18
tags: [testing, architecture]
---

# TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN

## Title
The behaviour kit cell probes record hashes, hunger rows and predation pairs in one run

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
files 8; src 0; layers 1

## Request Summary
Ticket 2 of 4 in `docs/plans/test_architecture/standard_behaviour_kit.md` (owner #1093 7836193209; lead approved with notes on 2026-12-18). Lane B's disk-only measurement code (the q92 leash/hunger kit and the q94 food-taboos kit) moves into tracked, parameterised probes, and the kit gets its cells stage. Ownership was ruled by rpg-planner on 2026-12-18: the probes live in `tools/rpg_measure/behaviour_probes/` (rpg-planner's tree, rpg-planner reviews what they measure), and the cells stage wiring is in testing-planner's `tools/test_architecture/behaviour_kit/`. rpg-planner dispatches this ticket to rpg-implementer-2 after item 6 R2's merge ask.

## Scope
1. Probe `tools/rpg_measure/behaviour_probes/cell_probe.py <world> <seed> <ticks> <out.json>`. It builds the world with `tools/test_architecture/rpg_gate_run.py::build_kernel` and records, in one run:
   - the per-tick `CanonicalStateHasher` hash;
   - the hunger spy's per-day data (ported from lane B `hunger_spy.py`);
   - predation events by (predator kind, prey kind) (ported from the run mode of lane B `food_taboo_pair_probe_v2.py`, with the taboo, faction and static-catalogue parts dropped).

   The file name matches busy_gate's heavy-word rule (`*_probe.py`).
2. Spy-neutrality control: a no-spy twin run of the same cell must end on the same final hash. The kit runs it on one cell per kit run (rpg-planner: the twin check stays in the kit). It runs on the full matrix when the probe version changes.
3. Table logic (no `src` import; it lives in `behaviour_probes/spies/<name>_summary.py`, where the cells stage loads it, per testing-planner 2026-12-22): first-diff tick per cell; the four per-day hunger rows per side (starvation deaths over hunger-bearing living bodies, crossings of line 95, weakened ≥85 body-days, the 10% one-day flag; owner #715 6999193768, 6999218200); unresolved crossings on head that base lacks (only "starved" or "still unresolved, not censored" is a FINDING); predation pair counts base vs head. A kind extinct on head but not on base is a finding, not a STOP (owner #1093 7883066824; testing-planner review 2026-12-22). Generic STOP lines: a new same-kind or person-on-person pair appears on head.
4. The cells stage in `behaviour_kit`. It runs the matrix from `default.yaml` (rpg-planner 2026-12-18: crowded_frontier, frontier_living_world, urban_political x seeds 42/123/456 x 7200 ticks; the timing medians moved to TCK-20261222-THE-BEHAVIOUR-KIT-CELLS-STAGE-REPORTS-NO-TICK-TIME-MEDIANS, rpg-planner 2026-12-22) strictly after the static stage and never alongside tests. Its summary line ends the `.out`.

## Out of Scope
Taboo-specific sections (q94 E/H, faction tables). The tests stage (ticket 3) and SimQ (ticket 4). Any change to `src/`.

## Acceptance Criteria
- AC1 (final, rpg-planner 2026-12-22; replaces its 09:05Z text of the same day): base f5eabfcb, head 20318ae1 (full SHAs: f5eabfcb30547d3de152ecff10f3178b05c5873b and 20318ae1e123be498699f1b56bd7dec721b83db6), 3 worlds x 3 seeds, 7200 ticks, recording off, `hash_every` 1. Reference: q92's `leash-r1/hunger_rows_v2/table.out`, 172 lines, sha256 `4b3e11101e266249103c299e71b3919ee2e9a9c726523248773d656a366a2b93`. No new reference run. Pass = the `day N <kind>` rows, first-diff lines and FINDINGS lines byte-identical after the stated leash filter (the two per-arm lines: EntityGenerator calls, leash and kit flags). A difference is a finding for rpg-planner, never a filter change. First check that the library builds and runs a cell on both old trees (crowded_frontier s42, short); only if it cannot, fall back to 40516c415 -> 027644557 with a fresh reference.
- AC2: the spy-neutrality control passes on all 9 cells once (a new probe version).
- AC3 (rpg-planner 2026-12-23): on one q94 cell at q94's head 794ec4b3, every (attacker kind, victim kind) kill row whose relation is PREDATION has its pair in q94 section D for the same world and arm, or the PR explains it. The cell must have at least one such row; if it has none, take another cell. Counts are not compared: D counts evaluations pooled over seeds, the spy counts kills. Kill rows with another relation are listed in the PR and not compared. `observed` equals `ticks`. Limit to state in the PR: this shows no invented pair; it does not show that no kill was missed.
- AC4: the table logic has unit tests on fixtures cut from the real q92 and q94 outputs (CI, no host slot); the probes' own tests run in a host slot. The predation fixture is q271's saved records (q94 counted evaluations, not kills, so it cannot be one; testing-planner 2026-12-22).
- AC5: mypy and code health are clean; tests/architecture passes.

## Related Tickets
TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT (ticket 1; this ticket starts after it lands or stacks on it).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md.

## Related Stored Artifacts
None tracked. The lane B sources (leash-r1 hunger kit, food-taboos-r2 pair probe and table) are on the measurement disk; rpg-implementer-2 wrote them.

## Related Code Areas
tools/rpg_measure/behaviour_probes/ (new); tools/test_architecture/behaviour_kit/ (cells stage, tables); tools/test_architecture/rpg_gate_run.py (build_kernel, read only).

## Assumptions / Open Questions
- Every probe run needs rpg-planner's HOST GO, and the stages run in series.
- Not on M1's critical path.

## Durable state, lifecycle and clocks
None in the sim. The probes read state and never write it; the twin check guards that.

## Problem
The hunger rows, first-diff tick and predation pairs are only measured by disk-only scripts written for one PR each.

## Approach
Port the lane B probes once, generically. The kit's cells stage runs them over the matrix held in config.

## Revert Path
Revert the PR. The kit's cells stage goes back to "not yet automated: hand step".

## Implementation Notes

Cause record gaps found for the hunger rows (rpg-planner 2026-12-22: listed here, `cause_record.py` unchanged; it decides on a follow-up at close): no row for a revived body; a meal row carries no inventory, gold or corpse delta, and a drop under `meal_min_drop` has no row; hunger-bearing (need rate above 0) is not recorded.

## Test Summary
AC1 and AC2 PASS (q353, kit head 22274e946: 27 cells, findings 0, stops 0; 9 of 9 twins equal). AC3 PASS (q368). AC4 and AC5: q290 (head 31d64ab9, 739 tests passed including tests/architecture, mypy clean on 10 files).
Revert evidence: none needed, no src change.

Head 8cba3e5f9b4948c80681f48a89f609f496a798f0 (not pushed).
- q270 (`lib_kit_v4.sh`, base e9fa821db): tests 811 passed, mypy clean (6 source files), cell_off, cell_cause and check rc 0.
- q271 (`spies_oldtree_kit_v3.sh`, base f5eabfcb, old head 20318ae1): **stopped rc 1, mypy step not valid: `--explicit-package-bases` missing** in the kit's own mypy command (mypy rc 2, "Found 1 error in 1 file (errors prevented further checking)"). Not green. q270's mypy step listed six files and not the four spy files (`hunger.py`, `hunger_summary.py`, `predation.py`, `predation_summary.py`), so those four have no valid mypy result yet (testing-planner review B3). The other steps: 731 passed; four cells (crowded_frontier s42, 3000 ticks) rc 0, final hash 032a5920ef41 on all, spies == plain on both trees; check rc 0. No re-run (rpg-planner 2026-12-22).
- q287 (`review_fix_kit_v1.sh`, head 5eea62085ba61bd4a6c0c9cf48be16c4814a7bd4, main with #1203 merged; old head 20318ae1): **stopped rc 1 on mypy only.** 737 tests passed; head plain == spies (5cb0515cdae0); 16 kills classified on head and 25 on the old tree, no spy error or blind; check rc 0. mypy (`--explicit-package-bases`, ten files) followed imports: 887 errors in 135 files, 5 of them in these files (`hunger_summary.py` 3, `hunger.py` 1, `predation.py` 1), fixed after the run; a re-run is owed.
- q290 (`review_fix_kit_v2.sh`, head 31d64ab9ffb4e1eebb7226a95e0f60cdf49b15af, old head 20318ae1): **rc 0.** 739 tests passed; mypy clean (10 source files); head spies on crowded_frontier s42, 3000 ticks, final hash 5cb0515cdae0, blind none, hunger and predation errors 0 (3000 of 3000 ticks observed), 16 kills classified; check rc 0. One cell, not AC1 or AC2.
- q353 (`ac1_job_v1.sh`, kit head 22274e946, 4 h 57 min): library job exit 0 (27 cells, findings 0, stops 0). **AC1 PASS** (rpg-planner accepted): 123 compared lines and the whole filtered table identical to q92's; no base/head hash difference in 9 cells at `hash_every` 1. **AC2 PASS**: 9 of 9 twins equal. **AC3 first cell: no PREDATION row** (crowded_frontier s42, 794ec4b3, 7200 of 7200 observed), seven rows, all FACTION_HOSTILE: goblin->human 12, human->goblin 9, human->human 5, human->orc 3, human->undead 1, orc->goblin 2, undead->human 1. Next cell by rpg-planner's rule (2026-12-24): frontier_living_world, q94's seeds ascending, first with a PREDATION row, three at most.
- q368 (`ac3_job_v2.sh`, kit head 22274e946, q94 head 794ec4b3): **exit 0, AC3 PASS** on frontier_living_world s42, the next cell by rpg-planner's rule. 7200 of 7200 observed; final hash 71ed9f11b020. PREDATION kill pairs human->small_plant_eater (3 kills) and wolf->small_plant_eater (1) are both in q94 section D for the head arm (human->small_plant_eater, wolf->goblin, wolf->small_plant_eater). Other relations, listed and not compared (all FACTION_HOSTILE): human->goblin 2, human->human 11, human->undead 1. The no-spy twin ended on the same hashes, final included. Limit: this shows no invented pair; it does not show that no kill was missed.

## Files Changed
`tools/rpg_measure/behaviour_probes/` (new `spies/hunger.py`, `hunger_summary.py`, `predation.py`, `predation_summary.py`, `hunger_bars.json`; `cell_probe.py`, `spies/__init__.py`), `tools/test_architecture/behaviour_kit/` (`cells_stage.py`, `config.py`, `job.py`, `spy_pins.py`, `README.md`), `tests/tools/test_behaviour_kit_*.py` with two fixtures under `tests/tools/fixtures/`, and `docs/plans/test_architecture/standard_behaviour_kit.md`. No `src/` change.

## Completion Summary
The hunger rows, the first differing tick and the predation pairs now come from tracked spies in one cells-stage run, over the matrix in config. AC1 and AC2 passed on q353, AC3 on q368, AC4 and AC5 on q290 (739 tests including tests/architecture, mypy clean on the ten files). Commits after q290's head change this ticket's file only, apart from merges of main; no host test run was made after those merges, so CI covers them.

Known gap: AC3 shows no invented predation pair; it does not show that no kill was missed.

Known gap: the cause record has no row for a revived body, no inventory, gold or corpse delta on a meal row, and no record of which bodies are hunger-bearing.

Known gap: the cells stage reports no tick-time medians (TCK-20261222-THE-BEHAVIOUR-KIT-CELLS-STAGE-REPORTS-NO-TICK-TIME-MEDIANS).
