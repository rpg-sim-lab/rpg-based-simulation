---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE
artifact_type: plan
tags: [delivery, ai]
---

# Plan

By agent-working-planner-u24, from the designer's draft (main-checkout `.claude/handover/drafts/pr-body-template-file-2026-11-30.md`). Where the draft's §2-§5 and its addendum differ, the addendum wins. The base is origin/main 163cc20eb. The implementer is agent-working-implementer-u24 and the reviewer is agent-working-designer-u24.

## 1. The template file, `tools/delivery/templates/pr_body.md` (new; it replaces `pr_template_spec.json`)
```markdown
<!-- pr_body template. One H2 per section; the {{filler}} under each heading names what fills it (FILLERS in
     tools/delivery/pr_render.py). |lines=N caps each ticket's part of the section; ? drops a section that renders empty.
     Everything above Review notes comes from ticket content; a missing field renders "(none recorded)". -->
## Summary
{{summary|lines=2}}

## Problem
{{problem|lines=4}}

## Change
{{approach|lines=4}}

## Behaviour change
{{behaviour_change|lines=3}}

## Verification
{{verification|lines=3}}

## Revert path
{{revert_path|lines=2}}

{{governing_paths?}}

## Tickets
{{tickets_table}}

## Review notes
{{hand_filled}}

Closes: {{closes}}
```
- `{{governing_paths?}}` emits its own `## Governing paths touched` heading only when a governing path is touched. That is today's conditional behaviour, kept as it is.
- `pr_template_spec.json` is deleted, and every reader is re-pointed (§5).

## 2. Renderer, `tools/delivery/pr_render.py`
1. `load_template(path) -> list[Section]`, where each `Section` is `(heading, filler, cap, optional)`. A stdlib regex reads each `{{name|lines=N}}` and `{{name?}}`. It raises `TemplateError` for:
   - an unknown filler name;
   - a missing `## Review notes`;
   - a missing `Closes:`;
   - a cap that is not a positive integer.
2. `FILLERS: dict[str, Callable]`. Existing logic moves into fillers: `tickets_table`, `governing_paths`, `closes`, `hand_filled` (the UNFILLED placeholder), and the gap and lifecycle helpers. New fillers:
   - `summary`: the first paragraph of the Completion Summary, else the Title.
   - `problem`: the ticket's `## Problem`. Else the body of the first section in `stored_artifacts/<id>/investigation.md` (or `staging_artifacts/<id>/`) whose heading matches `(?i)^#+ .*root cause`. Else `(none recorded)`.
   - `approach`: the ticket's `## Approach`, then one `Leaves out: ` line made from Out of Scope's first 3 bullets joined with `; `. No file list.
   - `behaviour_change`: one line per item, no explanation:
     - `src: yes|no` (the existing src_changed flag);
     - the divergence and parity-ledger references found in Files Changed, as ids only;
     - the lifecycle line `- Durable state, lifecycle and clocks: ...`, which moves here from Verification.
   - `verification`:
     - one `Result: ` line: the first Test Summary line that starts with `Result:`, else the first non-empty line;
     - one `Record: <ticket path>` line, plus any `*.out` or `*.log` paths the Test Summary names;
     - then Known gaps, only when there are any, one line each. The existing `extract_known_gaps` is kept, including the TCK-20261116 revert-evidence skip, and a gap line already shown above is not repeated.
     - The PR-level `- Known gaps: none stated (...)` line and the discovery warnings stay as they are today, outside the per-ticket cap.
   - `revert_path`: the ticket's `## Revert Path`, else `(none recorded)`.
3. **Caps and cutting.** Applied per ticket, after the text is normalised:
   - strip fenced blocks (```...```), each replaced by `(code: see the diff)`;
   - collapse runs of whitespace inside a line;
   - wrap at 160 characters;
   - count the rendered lines.
   Over the cap, keep the first N lines and append `… (full text: <ticket path> ## <section heading>)`. Never cut silently.
4. **Several tickets:** each ticket-sourced section renders one `**<TCK id>**: <text>` block per ticket, with the cap applied to each block.
5. Remove the What landed and Why rendering (the `_render_section` branches), and remove `_DEFAULT_SPEC_PATH`. `--spec` is renamed `--template`, keeping `--spec` as a deprecated alias that errors with a pointer.
6. `--check` and `parse_generated_sections(body, template)` take headings and the rendered/hand-filled split from the template. A live body in the old layout reports per-section differences and the command exits 0, as today.
7. Update the module docstring's layout paragraph to name the template file. Keep it short.
8. **The ticketless body** (designer amendment B). `render_ticketless_body` (pr_render.py:667) renders through the same template. Each section gets:

   | Section | Content |
   |---|---|
   | Summary | `--theme` |
   | Problem | `--why` |
   | Change, Verification, Revert path | `N/A: no ticket on this branch` |
   | Behaviour change | `{LIFECYCLE_LINE} {NO_TICKET_NA}`, so the lint still finds a non-empty lifecycle answer |
   | Tickets, Closes | today's no-ticket text |
   | Recorded exclusions | written as today |

   The Discovery warnings line stays in Verification. Drop the "Changed files (N)" list. If nothing else calls `summarize_changed_files`, remove it too; check with grep first.
9. **Optional sections declare their own heading** (designer amendment C). A FILLERS entry can carry a heading: `governing_paths: (fn, heading="## Governing paths touched")`. `load_template` puts that heading on the Section. `parse_generated_sections` and `--check` treat it as a generated section when it is present, as today. The `.github` pin excludes optional sections.
10. **The root-cause fallback stops at the section's end** (designer amendment D). The `problem` fallback takes the matched heading's body up to the next heading of the same or a higher level, for example a `### Root cause` up to the next `###` or `##`. The Problem cap is then applied.

## 3. Lint, `tools/delivery/pr_body_lint.py` and `.github/workflows/pr-body-lint.yml`
- `lifecycle_heading()`:
  - reads `tools/delivery/templates/pr_body.md` (stdlib only) and returns the H2 heading whose filler is `behaviour_change`;
  - if the file is missing or unreadable, returns `## Behaviour change`.
- `find_missing_lifecycle` accepts the line in that section or in `## Verification`. That is the cut-over rule: PRs rendered before the switch keep passing. It stays ADVISORY, and the trailer checks are unchanged.
- In the workflow, `sparse-checkout` becomes a 2-line block with `tools/delivery/pr_body_lint.py` and `tools/delivery/templates/pr_body.md`. Nothing else in the workflow changes.

## 4. Ticket fields, `tools/ticket_field_values.py` and `tools/gate_checks/done_checker_static.py`
- `PR_FIELDS_REQUIRED_FROM = "2026-12-07"`. This date must fall after the PR's merge, so tickets open in the meantime are not flagged (lead, 2026-11-30). If the merge looks like landing on or after that date, move it later in the last commit before the S10, and state the new value in the S10 ask.
- `check_pr_fields(ticket_path) -> (PASS|FAIL|NA, evidence)`:
  - NA when the ticket's date is before the cut-over or unparseable, or the tier is epic;
  - FAIL when `## Problem`, `## Approach` or `## Revert Path` is missing or empty;
  - FAIL when the type is bug or repair and Problem has neither `[\w./-]+\.\w+:\d+` nor `N/A: <non-empty reason>`;
  - PASS otherwise.
  - A long field never fails, because the renderer cuts it.
- done_checker_static gets `check_ticket_pr_fields(ticket_id)`, an advisory adapter shaped exactly like `check_ticket_lifecycle_section` (OK/WARN/NA, never failing). It is listed next to it (done_checker_static.py:1504).

## 5. Files that read the spec today
- `tests/tools/test_delivery_templates.py`: assert that `.github/pull_request_template.md`'s H2 list equals the template's non-optional H2 list, in the same order.
- `tests/tools/test_lifecycle_section.py:165`: read the template, not the spec, and assert that the lifecycle line belongs to the `behaviour_change` section.
- `.github/pull_request_template.md`: its headings mirror the template. Its comment block says it mirrors `tools/delivery/templates/pr_body.md` for hand-written PRs.
- `docs/guides/delivery_process.md`: see §6.

## 6. Docs and agent cards: the exact edits
- **CLAUDE.md, Ticket Format block.** After the line `## Durable state, lifecycle and clocks`, insert 3 lines:
  ```
  ## Problem
  ## Approach
  ## Revert Path
  ```
  After the closing fence of that block, add one sentence:
  "`## Problem`, `## Approach` and `## Revert Path` feed the PR body (`tools/delivery/templates/pr_body.md`): a few lines each, the diff shows the rest; required from 2026-12-07, epic exempt." (This is the same date as `PR_FIELDS_REQUIRED_FROM`, and it changes along with that constant.)
  Nothing else in CLAUDE.md changes (owner #715 7267236556).
- **delivery_process.md, "PR Body Template — rendered, not written"** (line 325, that section only):
  - replace the `pr_template_spec.json` references with the template path;
  - replace the section list with the new order;
  - add: "Reorder or rename sections, or change a cap, in the template file; code changes only to add a filler."
  - In the "Known gaps" paragraph, change any remaining heading name only if it now refers to a heading that is gone.
- **`.claude/agents/ticket-scoper.md`:** add the 3 headings to its section list (line 62), and one line: "Problem: what was broken and why, a few lines; for a bug or repair include a `path:line` or `N/A: <reason>`."
- **`.claude/agents/implementer.md`:** one line: "Before Verify, fill `## Approach` (how it works, and what it leaves out) and `## Revert Path` (how to undo it), a few lines each."

## 7. Order of work
1. Template, loader, FILLERS and caps, with the tests in test_plan.md T1-T8.
2. Lint and workflow (T9).
3. ticket_field_values and done_checker (T10).
4. Re-point the spec readers and `.github/pull_request_template.md` (T11, T12).
5. Docs and cards (§6).
6. Re-render this ticket's own PR body with the new renderer and check every section is within its cap. This ticket dogfoods Problem, Approach and Revert Path.
7. Close as a standard hand closure, the usual way:
   - move the staging artifacts to stored_artifacts;
   - regenerate REGISTRY;
   - run `make knowledge-index-update`, because docs changed;
   - run done_checker_static and the mechanism advisory;
   - send me the head and the render files for review.
   record_review comes after my review comment.

## 8. Guards
- Only agent-working paths plus the approved unowned files. No src/ changes.
- Run only the scoped test files named in test_plan.md, never the full suite. Under RPG-first, ask rpg-planner for a host slot before any test run.
- No network in tests.
- Pushes: an S10 record from the lead before each push. The owner merges.
