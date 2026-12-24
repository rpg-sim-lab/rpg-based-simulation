---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD
artifact_type: test_plan
tags: [observability]
---

# Test plan

Nothing run yet.

## Proof Plan
**Level:** tool unit tests (fake probe, hand-written records) and one real kit run.
**Proof kind:** unit tests with a negative control; a host measurement.
**Oracle source:** `tools/rpg_measure/cause_record_reader.py` read on the same record files, and the twin cells' state hashes.
**Expected effect:** a kit run prints a death table with no option given; its sums equal the reader's; a bad or absent record reads "not measured" and does not stop a job that has no needing spy; state hashes are equal with the record on and off. No simulation behaviour changes.

**Selected commands:** CI on the feature branch for the `tests/tools/test_behaviour_kit_*.py` files, the static checks and `tests/architecture`; the host job in plan D5 with its run C.

## Tests (fake probe and hand-written records, no simulation)
- AC2, each of: no footer, lost rows (`dropped` > 0), no file, a pre-#1192 base (no file on the base side only). Without a needing spy: not STOP, "not measured" with the reason, never 0; the header reads "measured: n of m cells". "Tree too old" and "record missing or refused" read differently. With a needing spy: STOP naming side and cell (control).
- Table: joint rows from a record with a killer, no killer, an unknown killer and a `REMOVED` row; zero deaths prints 0; a cell that did not run; sums equal `cause_record_reader.deaths` on the same file.
- Negative control: a cell json whose `rows` do not add to the reader numbers is a STOP.
- AC5: record off gives the one line and no table.
- A cell json with no tally and no record error (written before the death table) is rerun on resume.
- The twin STOP text names the spies, the record and the simulation not repeating.
- Default: `default.yaml` parses with the record on; `--cause-record off` still turns it off; twins get no `--cause-record`.
- Resume: after moving `cause_record/` aside, reused cells still fill the table; a "not measured" cell is reused without a needing spy and rerun with one.
- Kit #2 tests that change on purpose: the explicit-on STOP test (it gets a needing spy), and the one that counts a record directory for every cell and twin (D3).
