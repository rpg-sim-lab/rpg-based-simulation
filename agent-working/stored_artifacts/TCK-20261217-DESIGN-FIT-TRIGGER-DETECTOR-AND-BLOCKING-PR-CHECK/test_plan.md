---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
tags: [process-improvement]
---

# Test plan

All under `tests/tools/`, on temporary git repositories and hand-built transcripts. No network, no model; `gh` is stubbed. Local runs go through the host queue.

**Detector**
- One fixture each: new `FIELD_RULES` row and new mechanisms id give triggered; a new module alone gives possible trigger.
- A fixture shaped like #1154 S3 (field row and new module) fires.
- `no_signal`, printed as "no signal found; seams between domains are not checked": edit inside a module; tuning value in data; edited (not new) field row or mechanisms entry; new `__init__.py`; docs, tests, tools only; `src/` edit plus a new test file.
- A branch that merged main in: main's new modules are not counted.
- `--replay` prints the record state per PR; an unreadable body is "not checked".

**Recorder**
- Writes the reply byte for byte, model, ids, plan sha256, and one row.
- Prints the parsed state; exits non-zero on `no_valid_verdict` and `not_reviewable` with the record still written.
- Refuses: other agent type; unfinished run; prompt without design-fit; empty reply.
- A reply delivered by hand-back and one delivered as final text are both read.

**Check**
- One test per state in the plan's table; module-only with a record takes the record's state.
- Two rows for a ticket (`COUPLED`, then `FIT`): the earlier verdicts are printed.
- A comment of another issue does not resolve.
- `CHANGES`, `FIT_WITH_CHANGES`, `FIT with notes` give `no_valid_verdict`; `NOT REVIEWABLE: no seam list` gives `not_reviewable`.
- A hand-written file with no row, and an edited reply, give `record_mismatch`.
- `gh` failing gives "not checked".
- Two `Closes:` tickets with one record: found. No `Closes:` line: `missing` with "no ticket named in the PR body", exit 0.
- A `Closes:` line holding `../` or a path: ignored, no file outside the artifact folders is read. A non-digit comment id is refused.
- `pass_owner` and an accepted coupling print "comment exists, content not checked".
- The detector raising: "check did not run", exit 0, and no `no_signal`.
- Exit code is 0 in every state.

**Not tested:** that a transcript was real; that the reviewer read the recorded plan. Both are named gaps.

The eight-case replay is recorded evidence in investigation.md, not a CI test (it needs repository history).
