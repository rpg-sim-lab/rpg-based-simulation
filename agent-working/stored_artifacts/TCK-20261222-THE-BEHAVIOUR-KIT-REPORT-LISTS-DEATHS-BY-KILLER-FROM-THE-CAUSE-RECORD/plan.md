---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD
artifact_type: plan
tags: [observability]
---

# Plan

Approved by testing-planner 2026-12-22 with five changes, folded in below; run C (change 4) approved the same day. No code until Kit #2 is merged. Branch from the merged main; re-check the investigation's facts first. No `src/` change, no reader change.

## D1. Default on, and what still stops
Strictness comes from the spies, not from the switch. The switch only says whether a record is written.

- `default.yaml` sets `cells.cause_record: on`. The parser fallback for a config without the key stays off.
- A cell **requires** the record when one of the spies it runs has `NEEDS_CAUSE_RECORD`. Then a missing or refused record is a STOP, as in Kit #2, and such a json is not reused on restart.
- Otherwise a missing or refused record is kept in the cell json with its reason, shows "not measured", and the run continues. The json is reused on restart.
- `--cause-record on` therefore behaves like the default. **This changes one Kit #2 behaviour:** an explicit `on` with no needing spy no longer stops on a bad record.
- Not chosen: a third value (`auto`) so that explicit `on` stays strict. It adds a config spelling for a case no job uses today.
- A cell command that fails (for example the kernel refusing the record directory) is a STOP as before.

## D2. Where the table is built and printed
- `BP/cell_probe.py`: `read_cause_record` also stores in the cell json `cause_record.deaths`: the reader's `total`, `by_cause`, `by_victim`, `by_killer`, and `rows` = `[cause, victim, killer, count]` tallied from `deaths(record)["deaths"]`. Victim and killer are `species/culture`, `none` for no killer, `unknown` for a killer with no identity. A row the tally cannot read is a record error.
- New `BK/death_table.py` (stdlib, pure): cell jsons plus the matrix give markdown lines. Before printing a cell it re-adds `rows` and compares with the four reader numbers; a difference is a **STOP** (a kit defect, never "not measured").
- One table, columns `world | seed | cause | victim | killer | base | head`, sorted, with a total line per world and seed and every expected cell present. `REMOVED` rows are labelled "left alive, not a death" and counted in the reader's total.
- The section starts with "measured: n of m cells" (base and head cells counted).
- A measured side shows numbers, 0 included. A side with no usable record shows `not measured`, with its reason listed under the table, and the two cases read differently:
  - `not measured (tree too old)`: the cell's tree has no `src/observability/cause_record.py`.
  - `NOT MEASURED: record missing or refused` plus the reader's reason: the tree has the record and something went wrong. These are listed first.
  The probe stores `cause_record.tree_has_record` in the cell json, so a reused cell keeps the distinction. A cell that did not run shows "not measured: cell did not run".
- `StageResult` gets `tables: List[str]`; `report.render_md` prints them under the cells stage, not truncated. `report.json` carries them through `asdict`.
- With the record off, the section is one line: "Deaths by killer: not printed, the cause record was off." No table.
- No verdict, limit or finding on the numbers.

## D3. Twin cells run with the record off
Today a twin also writes a record. With the record off on twins, the existing twin check (hash every 100 ticks and the final hash) compares record on against record off on every default run. It also saves the twin record. A twin mismatch stays a STOP, and its text names all three possible causes: the spies, the record, or the simulation itself not repeating (the SimQ nightly saw 2 of 81 runs differ on a repeat on 2026-12-22, both urban_political; rpg-planner is tracing it).

## D4. A restarted job (#1223)
The table is built only from `cell json -> cause_record.deaths`, never from the record files. A reused cell brings its tally with it, although its record file has moved to `attempt_<N>/`. Resume changes: a record error forces a rerun only for a cell that requires the record (D1); and, with the record on, a json that has neither a tally nor a record error (written before the death table) is **rerun**, not shown as not measured. The kit-head identity check already refuses such a directory in normal use; the rule covers a hand-carried json. So a "not measured" cell without a needing spy stays "not measured" in the restarted run; a new job directory measures it again.

## D5. The measuring run
One queue job for rpg-planner's slot (a measure job), after the code is pushed and CI is green. The host gate before every run.

- **A, the kit (AC1):** cells stage only, base `0c9347c21`, head `a166462ad` (#1203 and its parent; both have #1192), kit from our branch, seed 42, 3 worlds, 7200 ticks: 6 cells + 3 twins = 9 runs. Then `cause_record_reader.py deaths` on each of the 6 record files, compared with the table's totals.
- **B, cost (AC3, AC4):** head only, crowded_frontier, seed 42, 7200 ticks, record on and off, 2 repeats in the order off, on, on, off = 4 runs under `/usr/bin/time -v`: final hash and hashed ticks, wall time, max RSS, record bytes. The twins in A already compare record on against off in all three worlds. The ticket says that wall time was measured in one world only.
- **With C, 14 runs, a bit over 1 hour** at about 5 min each (q188: 4:54). Memory under 1 GB, one process at a time.
- A pre-#1192 base is covered by unit tests only.

### Outside check against q238
The check asked for: frontier_living_world, seed 42, human deaths by killer kind, against q238's table (`power-bands/out_killers_v1/hk_table.out`: base 12 = human 11, goblin 1; head 23 = human 19, spider 2, wolf 2).

Read 2026-12-22, nothing run:
- The pair in A passes the preflight by reading it: both full shas, `uv.lock` unchanged between them, and it pins mypy 2.4.1 and pytest 9.2.0, the versions installed in `/mnt/data/venv-sync2`.
- **q238 did not run that pair.** It ran base `c04e5e299` and head `02764455` (`out_killers_v1/kit.log`), with observability OFF and `no_replay`.
- `c04e5e299` has no cause record, so the base number 12 cannot be reproduced from a record.
- `02764455` has the record. `02764455..a166462ad` also differs in `src/engine`, `src/worldassembly` and `src/worldbuilding` (#1206), so A's head column need not equal 23.

Run **C** (approved by testing-planner 2026-12-22): one direct cell at `02764455`, frontier_living_world, seed 42, 7200 ticks, recording off, record on, about 5 more minutes.
- **Pass:** its final hash equals q238's in full (`c5b1c24c8fda013b26650591b8a37ad1ecb6463434de3ec7e7bf75d0be29c701`, from `out_killers_v1/hk/cells_head/head_frontier_living_world_s42_twin.json`) and human deaths read 23: human 19, spider 2, wolf 2.
- **A different hash:** the death counts prove nothing either way. Stop and report it; do not explain it.
- The base number (12) stays unchecked, and A's table is not compared with q238.

## Steps
1. `cell_probe.py`: store the tally.
2. `cells_stage.py`: D1 (required per cell, resume rule), D3, call the table builder in `_finish`.
3. `death_table.py`, `model.py`, `report.py`.
4. `default.yaml`, the `--cause-record` help text, the kit README, the spy API note, one sentence in `standard_behaviour_kit.md`.
5. Tests (test_plan.md), then the host job, then the measured numbers in the ticket.

About 9 files against the ticket's estimate of 5: probe, stage, new table module, model, report, default.yaml, job help, two docs, plus tests.

## Scope guards
No second death counter (the probe only groups the reader's rows, and D2 checks the sums). No change to `RD`; a need for one goes to rpg-planner first. Nothing Kit #2 has is rebuilt.

## Acceptance map
AC1: D2 + D5 A. AC2: D1 + tests. AC3: D5 B (and D3 on every run). AC4: D5 B. AC5: D2 record-off line + test.
