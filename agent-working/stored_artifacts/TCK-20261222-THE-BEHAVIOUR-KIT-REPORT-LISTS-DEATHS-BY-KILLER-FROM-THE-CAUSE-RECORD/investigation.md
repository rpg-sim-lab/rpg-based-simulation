---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD
artifact_type: investigation
tags: [observability]
---

# Investigation: what Kit #2 already has, and what the death table needs

2026-12-22. Read with `git show` at `e97087c20` (branch rpg-behaviour-probes, not merged); nothing was run. `BP` = `tools/rpg_measure/behaviour_probes`, `BK` = `tools/test_architecture/behaviour_kit`, `RD` = `tools/rpg_measure/cause_record_reader.py`. Re-read these before coding: the branch can still move.

## The switch today
- `cells.cause_record` is a plain boolean, default off (`BK/config.py`, `_switch(cells.get("cause_record", False))`). `default.yaml` does not set it. `job --cause-record on|off` overrides it.
- When on, each cell and twin gets a fresh directory under `<out>/cause_record/` (`BK/cells_stage.py`, `_cell`, `_fresh_dir`).
- When on, any record error is a STOP in `_cell`, whether or not a spy needs the record.
- A spy declares `NEEDS_CAUSE_RECORD`; with the switch off that is a STOP before the first cell, and with a bad record the probe marks the spy blind (`BP/cell_probe.py`, `run_cell`).
- No spy in the tree at `e97087c20` declares it (only test fixtures).

## What the probe keeps
- `read_cause_record` puts `file`, `bytes` or `error` in the cell json. It keeps no rows and no tallies. A missing file reads "a tree older than the cause record writes none".

## Resume (#1223)
- `cells/<label>.json` with a matching `.passed` marker stays; `resume._move_aside` moves everything else, **including `cause_record/`**, into `attempt_<N>/`. So a report cannot read a resumed cell's record file at its old path.
- `_cell` refuses to reuse a json that carries a record error. With the record on by default, every base cell of a pre-#1192 base would run again on each restart.

## The reader
- `RD.deaths(record)` returns `total`, `by_cause`, `by_victim`, `by_killer` (killers that are not none) and the death rows. It has no joint cause x victim x killer tally. A "kind" is `species/culture` (`RD._who`, private).
- `total` includes `REMOVED` rows, which are bodies that left the state alive and are not deaths (`docs/observability/cause_record.md`).
- `load` refuses a file with no footer, lost rows or another schema version. No reader change is needed.

## Report
- `BK/report.py` `render_md` prints a stage's commands, notes (one bullet each), selection and @slow lists. There is no place for a table.

## Cost, from earlier runs (not this kit)
- Cause record H3, q188: one 7200-tick cell (crowded_frontier 42, record on) took 4:54 wall, max RSS 161 MB, record 204 KB, 980 rows. No record-off arm at 7200 ticks was measured there.
