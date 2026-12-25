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

All under `tests/tools/`, on temporary git repositories and hand-built transcripts. No network, no model. Local runs go through the host queue.

**The line**
- Both canonical forms; rpg-planner's two hand-written forms; a link prints "link, not checked".
- Missing line; empty reason; unfilled `<reason>`; path that does not exist; path with `../` or outside the artifact folders is not opened.
- A PR with no `src/` change needs no line.
- A `design_fit.md` path: verdict, model and earlier verdicts (`COUPLED`, then `FIT`) are printed.

**Renderer**
- The section appears only when `src/` changed; it renders the path when `design_fit.md` exists, else the placeholder. The existing pr_render and pr_body_lint tests still pass.

**The hint**
- One fixture each for field row, mechanism id and new module; quiet on an edit inside a module, a data value, an edited (not new) row, `__init__.py`, docs, tests and tools.
- "no signal found; seams between domains are not checked" when none fires.
- A branch that merged main in: main's new modules are not counted.
- A "not triggered" line with a new field row prints the contradiction; the result is otherwise the same.

**Recorder**
- Writes the reply byte for byte, model, ids, plan sha256, and one row.
- Exits non-zero on `no_valid_verdict` and `not_reviewable` with the record still written. `CHANGES`, `FIT_WITH_CHANGES` and `FIT with notes` are not FIT.
- Refuses: other agent type; unfinished run; prompt without design-fit; empty reply. Hand-back and final-text replies are both read.

**The job**
- Exit code 0 in every case; a raising script prints "check did not run" and never "no signal found".

**Not tested:** that a written reason is true; that a transcript was real.
