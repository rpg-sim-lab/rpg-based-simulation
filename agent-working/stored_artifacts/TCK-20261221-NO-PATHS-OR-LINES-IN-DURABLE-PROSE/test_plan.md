---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE
artifact_type: test_plan
date: 2026-12-25
tags: [process-improvement]
---

# Test plan

New `tests/tools/test_doc_line_references.py`, on a small fixture repository like the one in `test_historical_doc_edits.py`:
- each form in the plan is found once, as a parametrised positive control;
- negative controls: a symbol name alone, a path without a number, `L4`, "100 lines", a time `12:30`, a port `localhost:8000`, and a reference inside a fenced block;
- a doc of each group lands in its group: living, RPG, dated file name, historical status, named record;
- `--base`: a reference added to `docs/mechanics/x.md` is listed; an untouched one, a moved one and one added to a record are silent; a new doc's reference is listed;
- a bad ref prints the `MARKER` line and exits 0; a run with findings exits 0.

Then run: the new file, `tests/tools/test_historical_doc_edits.py`, `tests/tools/test_agent_working_paths_guard.py`, and each test file under `tests/tools` or `tests/docs` that names one of the edited docs (`git grep -l`). List the files in the ticket.
Record the scan's living-group count before the edits and 0 after.
