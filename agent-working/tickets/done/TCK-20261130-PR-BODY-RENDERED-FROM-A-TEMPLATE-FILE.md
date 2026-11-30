---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE
phase: done
date: 2026-11-30
tags: [delivery, ai]
---

# TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE

## Title
The PR body is rendered from a checked-in template file, with short capped Summary, Problem, Change, Behaviour change, Verification and Revert path sections

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Today `pr_render.py` builds the PR body from hard-coded logic. It never says what was broken or how the change fixes it. `## What landed` and `## Why` repeat the same first paragraph of the Request Summary, which is often filing metadata (#1027). Verification makes up most of the body.

The owner's direction (finding #715 7267059135) is that the body comes from a real template file that the renderer fills. The template has Summary, Problem, Change, Behaviour change, Verification and Revert path sections. The owner approved it (#715 7267236556) on one condition, quoted exactly: "approved, but keep it summary and don't extend each section for too long that we can read via the PR changes". So every section is capped in the template, and nothing a reader can see in the diff is restated.

Route (a), approved by the owner: agent-working-planner-u24 files and plans, agent-working-implementer-u24 builds, and agent-working-designer-u24 reviews the plan and the PR. Design: main-checkout `.claude/handover/drafts/pr-body-template-file-2026-11-30.md`. Its addendum overrides §2-§5.

## Scope
The full step list is in `agent-working/stored_artifacts/TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE/plan.md`.
1. Add `tools/delivery/templates/pr_body.md`, which replaces `tools/delivery/pr_template_spec.json`, and delete the spec. The template sets the section order, the headings, the filler names and the per-ticket line caps (`{{filler|lines=N}}`). A `?` suffix marks a filler as optional.
2. Change `tools/delivery/pr_render.py`:
   - add a template loader and a `FILLERS` table;
   - add new fillers: summary, problem, approach, behaviour change, a capped verification, revert path;
   - cap and cut each section, ending a cut section with a visible full-text pointer;
   - strip fenced code;
   - make `--check` and `parse_generated_sections` read the template;
   - drop What landed and Why.
3. Change `tools/delivery/pr_body_lint.py`:
   - the lifecycle line is looked for in the section whose filler is `behaviour_change`, read from the template;
   - during the cut-over, the line is also accepted in `## Verification`;
   - if the template file is missing, the lint falls back to `## Behaviour change`;
   - it stays stdlib-only.
   Add the template to the sparse checkout in `.github/workflows/pr-body-lint.yml`.
4. Change `tools/ticket_field_values.py`:
   - add `PR_FIELDS_REQUIRED_FROM` and `check_pr_fields()` for the new ticket fields `## Problem`, `## Approach` and `## Revert Path`;
   - a bug or repair ticket's Problem must give a `path:line` or `N/A: <reason>`;
   - tickets dated before `PR_FIELDS_REQUIRED_FROM` and epic tickets are NA.
   Add an advisory adapter in `tools/gate_checks/done_checker_static.py` next to `check_ticket_lifecycle_section` (OK/WARN/NA). It never fails.
5. Change `.github/pull_request_template.md` to mirror the template's headings. Re-point `tests/tools/test_delivery_templates.py` and `tests/tools/test_lifecycle_section.py` from the spec to the template file.
6. Docs and cards:
   - `docs/guides/delivery_process.md`, "PR Body Template — rendered, not written": point it at the template file, give the new order, and add one line that reordering or renaming a section is a template edit;
   - `CLAUDE.md`'s Ticket Format block: only the exact lines in plan.md §6;
   - `.claude/agents/ticket-scoper.md` (writes Problem) and `.claude/agents/implementer.md` (writes Approach and Revert Path): one short line each.
7. Tests, listed in test_plan.md.

## Out of Scope
- Generating Review notes. They stay hand-written.
- Rewriting closed tickets to add the new fields. The fallbacks cover them.
- An LLM-written summary. A thin ticket gives a thin body, and that is the honest signal.
- Making the lifecycle lint fail instead of advise (the owner's call).
- A failing done_checker gate for the new fields. The check is advisory only, like the lifecycle section.
- A checklist section.
- Re-rendering bodies of PRs that are already open or merged.
- `.claude/agents/{investigator,doc-updater}.md`, which are ubuntu's (#715 6720445592).

## Acceptance Criteria
- AC1: `tools/delivery/templates/pr_body.md` is the only source of section order, headings, fillers and caps, and `pr_template_spec.json` is gone. Reordering two sections, or changing a cap, in a temporary template changes the rendered body with no code change.
- AC2: an unknown filler is a hard error. So is a template that lacks `## Review notes` or `Closes:`.
- AC3: the body has no `## What landed` or `## Why`. Summary, Problem, Change, Behaviour change, Verification and Revert path render per ticket, as `**<TCK id>**: ...` when a PR holds several tickets. A missing field renders `(none recorded)`.
- AC4: caps are enforced per ticket: Summary 2 lines, Problem 4, Change 4, Behaviour change 3, Verification 3, Revert path 2. "Lines" means rendered lines after whitespace collapses, with each line wrapped at 160 characters. A section over its cap keeps its first N lines and ends with `… (full text: <ticket path> ## <section>)`.
- AC5: no filler emits a fenced code block; each one is replaced by `(code: see the diff)`. Change has no file list.
- AC6: Problem falls back to the first stored or staging investigation section whose heading matches `root cause`, case-insensitive, then to `(none recorded)`. Change gives Approach plus one `Leaves out:` line built from Out of Scope.
- AC7: Verification shows one `Result:` line and one `Record:` line per ticket, plus Known gaps only when there are any, each one line. The revert-evidence skip from TCK-20261116 still applies.
- AC8: `--check` compares section by section against the template. A body in the old layout reports differences and still exits 0, as today.
- AC9: pr_body_lint:
  - the lifecycle line passes in Behaviour change, and also in Verification during the cut-over;
  - a missing line stays advisory;
  - with the template file absent, the fallback heading is used;
  - the workflow's sparse checkout lists the template.
- AC10: `check_pr_fields` gives:
  - NA for a ticket dated before the cut-over, and for an epic;
  - FAIL for a bug whose Problem has no `path:line` or `N/A:`;
  - PASS for a bug with `N/A: reason`, and for a feature with any text.
  done_checker reports it as advisory (OK/WARN/NA) and never fails on it.
- AC11: `.github/pull_request_template.md`'s H2 list equals the template's non-optional H2 list, in the same order. The test pins this.
- AC12: on a fixture copied from the #1027 ticket, with Problem, Approach and Revert Path added, every ticket-sourced section is at or under its cap, and Problem names `movement.py`.
- AC13: the CLAUDE.md diff is exactly the lines in plan.md §6. The delivery_process.md change stays inside the "PR Body Template" section.
- AC14: the scoped tests pass: `tests/tools/test_delivery_pr_render.py`, `test_delivery_templates.py`, `test_pr_body_lint.py`, `test_lifecycle_section.py`, the ticket_field_values tests and the done_checker_static tests. The full suite is not run.

## Related Tickets
- TCK-20260924-DELIVERY-PR-RENDERER and TCK-20260924-DELIVERY-CONTRACT-AND-TEMPLATES, which built the renderer and the spec.
- TCK-20261118-REQUIRED-DURABLE-STATE-LIFECYCLE-CLOCKS-SECTION-IN-TICKETS-AND-PR-BODIES, whose cut-over pattern and advisory lint this reuses.
- TCK-20261116-PR-RENDER-REVERT-EVIDENCE-READ-AS-KNOWN-GAP, whose skip must keep working.
- TCK-20261006-PR-BODY-ATTRIBUTION-TRAILER-NOT-CHECKED, which owns the lint's trailer check. That check is unchanged.

## Related Docs
- `docs/guides/delivery_process.md`: "PR Body Template — rendered, not written" and "Known gaps".
- `CLAUDE.md`: Ticket Format.

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE/` (plan.md, investigation.md, test_plan.md).

## Related Code Areas
- `tools/delivery/pr_render.py`, `tools/delivery/pr_body_lint.py`, `tools/delivery/templates/` (new), `tools/delivery/pr_template_spec.json` (removed).
- `tools/ticket_field_values.py`, `tools/gate_checks/done_checker_static.py`.
- `.github/workflows/pr-body-lint.yml`, `.github/pull_request_template.md`.
- `.claude/agents/ticket-scoper.md`, `.claude/agents/implementer.md`.
- `tests/tools/`.

## Assumptions / Open Questions
- `PR_FIELDS_REQUIRED_FROM = "2026-12-07"`, the same date as in the CLAUDE.md sentence. It must fall after this PR's merge, so open tickets aren't flagged in the meantime (lead, 2026-11-30). If the merge slips that late, the date moves later before the S10. Tickets dated before it, this one included, are grandfathered. This ticket still carries the three fields, to dogfood them.
- The filing rides in the implementation PR, so there is no separate push for it.
- `tools/ticket_field_values.py`, `.github/pull_request_template.md`, `docs/guides/delivery_process.md` and `CLAUDE.md` are unowned. The owner approved these edits under route (a) (#715 7267236556). The CLAUDE.md lines are exactly the ones in plan.md §6.
- The draft said CLAUDE.md lacks `## Durable state, lifecycle and clocks`. That is no longer true: main at 163cc20eb already lists it, so §6 adds only the three new fields and one sentence.

## Durable state, lifecycle and clocks
N/A: no src change. The change is tooling and docs only, and nothing survives a tick.

## Problem
`pr_render.py` hard-codes the body. `_render_section` (tools/delivery/pr_render.py:483-521) fills `## What landed` and `## Why` from the same first paragraph of the Request Summary. No section reads a root cause, the approach or a revert path. On #1027, a reader learns the defect and the fix only from the hand-written Review notes.

## Approach
`tools/delivery/templates/pr_body.md` lists the sections, their fillers and per-ticket line caps; `pr_render.py` reads it (`parse_template`) and fills each section from `FILLERS`, cutting any section over its cap with a full-text pointer. The lint, `--check`, the skeleton and the cut-over date read the template or pin it with a test.

## Revert Path
Revert the PR's merge commit: it restores `pr_template_spec.json`, the old renderer and lint, and the old docs in one step. No data or state is written, so there is nothing to clean up.

## Implementation Notes
- Fillers take `(ticket, ctx)` and are capped per ticket; `keep_tail` keeps the `Leaves out:` line when Change is cut. Sections with their own heading (`governing_paths`) are optional and generated, so `--check` compares them.
- The lifecycle line keeps `<ticket id>:` in it (the old tests and `pr_body_lint` read it that way), now under `## Behaviour change`, first, so a cut can never drop it.
- A gap line that the Result line already shows is not repeated. Verification's cap of 3 allows one gap line per ticket; more are cut with the pointer (a limit, not a hidden gap: the pointer names `## Test Summary`).
- Also changed, outside plan §6's "that section only": the `Governing paths touched` paragraph in delivery_process.md "PR Lifecycle" and three sentences of the Known gaps / lifecycle paragraphs, because each named `pr_template_spec.json` or a heading that is gone. The `docs/` knowledge index was not rebuilt: worktree sessions read the main checkout's index.
- Wrapping (designer C1): the 160-character wrap is only counted (`_line_cost`), never written; the body keeps each logical line whole, so no continuation line can start with `- `, `1. `, `| ` or `> `. A cap that falls inside a line shortens that line with `textwrap.shorten` and adds the pointer.
- Behaviour change (designer C2): the lifecycle line is shortened to one line (160 characters, `…`), and the parity ids and divergence note share one `- Ledger:` line, so lifecycle, src and ledger always fit the cap of 3.
- Revert evidence method: `git show origin/main:tools/delivery/pr_render.py` into a scratch dir, loaded by a pytest plugin kept outside the repo (nothing committed, no switch in `pr_render.py`).

## Test Summary
Result: 396 passed in the 6 scoped tests/tools files (test_delivery_pr_render, test_delivery_templates, test_pr_body_lint, test_lifecycle_section, test_ticket_field_values, test_done_checker_static); no other tests were run.
Record: the run is this PR's CI log; no `.out` file was kept.
Updated to the new layout (they asserted What landed, Why or the spec): test_body_contains_all_spec_sections_in_order_and_closes (renamed layout), test_known_gap_marker_surfaces_without_fail, test_star_list_marker_is_stripped_in_the_rendered_gap, test_line_with_fail_and_known_gap_appears_once, test_a_revert_evidence_line_with_fail_is_not_a_gap and its three siblings, test_no_ticket_path_uses_the_same_empty_wording, test_rendered_output_follows_altered_spec_fixture (now a template fixture), test_why_section_uses_first_paragraph_only, test_multiline_title_with_pipe_collapses_to_one_row, test_check_missing_live_section_reported_not_crashed, test_known_gap_two_tickets_render_as_separate_tagged_entries_not_run_on, test_ac1_isolated_diff_shape_matches_the_bug_that_found_this, test_a_docs_only_branch_citing_a_closed_ticket_renders_a_ticketless_body, the three spec_path tests, the governing-section order test, and the four spec tests in test_delivery_templates. Removed with the function: the 4 `summarize_changed_files` tests (nothing else called it).
Revert evidence: main's pr_render.py loaded from a scratch copy, 20 of 20 new tests (T1-T8, T13, T14, C1, C2) fail; with the new code all 20 pass.

## Files Changed
- tools/delivery/templates/pr_body.md (new), tools/delivery/pr_template_spec.json (deleted)
- tools/delivery/pr_render.py, tools/delivery/pr_body_lint.py, .github/workflows/pr-body-lint.yml, .github/pull_request_template.md
- tools/ticket_field_values.py, tools/gate_checks/done_checker_static.py
- CLAUDE.md (Ticket Format: 3 headings + 1 sentence), docs/guides/delivery_process.md, .claude/agents/ticket-scoper.md, .claude/agents/implementer.md
- tests/tools/test_delivery_pr_render.py, test_delivery_templates.py, test_pr_body_lint.py, test_lifecycle_section.py, test_ticket_field_values.py
- agent-working/stored_artifacts/TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE/ (plan, investigation, test_plan: moved from staging, planner-written)

## Completion Summary
The PR body is now rendered from a checked-in template file with six short, capped sections (Summary, Problem, Change, Behaviour change, Verification, Revert path), replacing the hard-coded layout and the spec JSON.

The lint reads the lifecycle heading from the template, tickets get advisory Problem, Approach and Revert Path fields (required from 2026-12-07), and the docs, skeleton and agent cards follow. Known limit: Verification's cap of 3 shows one gap line per ticket.
