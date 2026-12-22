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

No code until Kit #2 is merged and testing-planner approves this plan. Branch from the merged main; re-check the investigation's facts first. No `src/` change, no reader change.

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
- A measured side shows numbers, 0 included. A side with no usable record shows `not measured`, with its reason listed under the table. A cell that did not run shows "not measured: cell did not run".
- `StageResult` gets `tables: List[str]`; `report.render_md` prints them under the cells stage, not truncated. `report.json` carries them through `asdict`.
- With the record off, the section is one line: "Deaths by killer: not printed, the cause record was off." No table.
- No verdict, limit or finding on the numbers.

## D3. Twin cells run with the record off (proposed; say no to drop it)
Today a twin also writes a record. With the record off on twins, the existing twin check (hash every 100 ticks and the final hash) compares record on against record off on every default run. It also saves the twin record. Cost: a mismatch then has two possible causes (spies or record), and the STOP text says so.

## D4. A restarted job (#1223)
The table is built only from `cell json -> cause_record.deaths`, never from the record files. A reused cell brings its tally with it, although its record file has moved to `attempt_<N>/`. The only resume change is D1's: a record error forces a rerun only for a cell that requires the record. So a "not measured" cell without a needing spy stays "not measured" in the restarted run; a new job directory measures it again.

## D5. The measuring run
One queue job for rpg-planner's slot, after the code is pushed and CI is green.

- **A, the kit (AC1):** cells stage only, base = the main the branch starts from (has #1192), head = the branch head, 3 worlds x seed 42 x 7200 ticks. 6 cells + 3 twins. Then `cause_record_reader.py deaths` on each of the 6 record files, compared with the table's totals.
- **B, cost and hashes (AC3, AC4):** head only, `cell_probe.py` directly under `/usr/bin/time -v`, the same 3 worlds, seed 42, 7200 ticks, record on and off, 2 repeats in order off, on, on, off. 12 runs. Reports per cell: final hash and the hashed ticks equal or not, wall time, max RSS, record bytes. The host gate before every run.
- **Expected host time: about 1 h 45 min** (21 runs at about 5 min, from q188's 4:54; the other two worlds were not timed). Memory under 1 GB, one process at a time.
- A old base (pre-#1192) is covered by unit tests only, not on the host.
- Choice for the planner: AC1 on all three seeds (21 cells instead of 9) adds about 1 h.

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
