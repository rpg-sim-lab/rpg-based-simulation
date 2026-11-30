---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-PR-BODY-SHOWS-ONE-TEST-SUMMARY-LINE-WITH-NO-SIGN-OF-MORE
phase: done
date: 2026-11-30
tags: [delivery, ai]
---

# TCK-20261130-PR-BODY-SHOWS-ONE-TEST-SUMMARY-LINE-WITH-NO-SIGN-OF-MORE

## Title
The rendered PR body shows one Test Summary line with no sign that more exists, plus the low findings of the #1028 read

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Request Summary
Owner, #715 7273247698: "Follow-up hotfix (Recommended)", after TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP lands. Findings F1 and F3-F8 of agent-working-designer-u24's post-merge read of #1028 (`.claude/handover/drafts/pr-body-template-post-merge-read-2026-11-30.md`, main checkout). F5 is built first. What counts as a known gap does not change.

## Scope
Built on main after the gaps hotfix merges. Items in build order.

1. F5, HTML comments (`tools/delivery/pr_render.py`, `tools/ticket_field_values.py`):
   - One helper, `strip_block_comments(text)` in `ticket_field_values.py`: removes each `<!--` that begins a line (after whitespace) through its `-->`. When it is unterminated, only the `<!--` marker itself is removed and the text stays (designer D1), so no ticket text is lost. A mid-line `<!--` is left alone: GitHub reads it as inline text, so it cannot hide the rest of a body.
   - `_normalise_lines` calls it after `_strip_fences`, so a capped section can never cut a comment open. A `<!--` inside a fence is already gone by then.
   - A field that holds only comments counts as missing: the Problem, Approach, Revert Path and Summary fillers fall back as for an empty field, and `check_pr_fields` reports the three PR fields as empty. Result selection and the lifecycle text skip block comments too, so neither can render as an invisible placeholder (D5). `extract_known_gaps` still reads the raw text.
   - The helper is imported in both of `pr_render.py`'s import branches (package and direct script).
2. F1, the pointer: when a Test Summary has more than one nonblank line and the `Result:` line shown (the first one) is missing or empty (planner, after the code read: not "any" line), that is, it is not a nonempty `Result:` line (same test as the selection, `lstrip("-* ")`; a bare `Result:` counts as none, D2), Verification shows `… (full text: <ticket path> ## Test Summary)` after the Record line and before the gap lines. It shows once: not when `cap_lines` already added it. Built in Verification's `uncapped` function from the gaps hotfix. With a nonempty `Result:` line the pointer also shows when any other Test Summary line has a nonzero count (`_FAILED_COUNT_RE`, `\b[1-9]\d* failed`) and is neither a known gap (it already has its own line) nor a `Revert evidence` line (D3; lead ruling, inside 7273247698: no hidden failures). Otherwise no pointer, and none for a one-line summary.
   Empty-line edge (lead, #715 7274189444 limit 4): `_verification_gaps` skips a gap only when its key is not empty, so an empty `Known gap:` line next to an empty `Result:` line renders as `- Known gap:` instead of vanishing.
3. F1, the card: one line in `.claude/agents/implementer.md`, after "Before Verify, fill ...": start `## Test Summary` with one line `Result: <counts, including every failure>`.
4. F6: `Filler.keep_tail` becomes the prefix of the line to keep (`Leaves out:` for approach, `- Record:` for verification, none by default). `_ticket_block` passes `cap_lines` its bool only when the last normalised line (the one `cap_lines` would keep, D6) starts with that prefix. `cap_lines`'s signature does not change.
5. F4: `_ROOT_CAUSE_HEADING_RE` needs level 2 or deeper, so a "root cause" H1 title no longer pulls in the whole investigation.
6. F7: remove `render_lifecycle_lines` (no caller in tools, tests or docs). `discover_changed_files` and `render_ticketless_body`'s `files` parameter stay: the ticketless branch of `render()` is reachable (`--theme --scope --why`), so the lead's ruling leaves that half out.
7. F3, docs (`docs/guides/delivery_process.md`): the caps paragraph states the two lines shortened to 160 characters with no pointer (lifecycle line, Leaves out line), and the Result selection rule with its pointer (item 2). At most three sentences.
8. F8, tests:
   - T14 (`test_delivery_pr_render.py`) and its counterpart `test_ticketless_body_carries_the_line_and_passes_the_lint` (`test_lifecycle_section.py`): put a dated ticket row INSIDE the body's own `## Tickets`, assert the lint passes, and assert it fails when the lifecycle line is removed.
   - T13 compares the SUM of `pr_render._line_cost` over a section's lines with its cap, not the number of physical lines (D4) (gap and pointer lines stay excluded as they are after the gaps hotfix).
   - `test_known_gap_from_test_summary_renders_into_verification` puts the FAIL line after a `Result:` line and asserts the gap line.
   - `test_check_ac3_result_shape_distinguishes_pass_from_real_drift` asserts on two real `check_against_live` results instead of literals.

## Out of Scope
- `discover_changed_files` and the ticketless `files` parameter (lead ruling on F7).
- What counts as a known gap, the gap-line window, and any cap value.
- A `Result:` line that itself wraps onto a second source line (the card line asks for one line).
- Re-rendering open or merged PR bodies; editing closed tickets' Test Summaries.
- `check_pr_fields` beyond the comment-only case; the lint's code.
- Stated limits: `_fit` cuts by characters, so a cut line can wrap to one more counted line than its budget (D4; cosmetic, hides no text; noted for later by the lead); if the stricter T13 fails for that reason, stop and report, never loosen it. An unclosed fence inside a comment is handled by `_strip_fences` first. Other line-start HTML (`<details>`, `<pre>`) can still swallow what follows a cut (D7; 1 of 217 tickets).

## Acceptance Criteria
- AC1: a section whose field holds a multi-line line-start comment longer than its cap renders with no `<!--`, and the following sections are intact. A mid-line `<!--` in prose is unchanged. An unterminated line-start `<!--` loses only the marker, and the Leaves out line still renders. A fenced `<!--` still gives only the code placeholder.
- AC2: comment-only Problem falls back to the investigation root cause, or `(none recorded)`; comment-only Approach and Revert Path render `(none recorded)`; a comment-only Summary paragraph falls back to the title; a comment line is never the Result; a comment-only lifecycle section renders as not recorded; `check_pr_fields` fails each for a ticket dated on or after `PR_FIELDS_REQUIRED_FROM`.
- AC3: a Test Summary with 3 lines and no `Result:` line shows the first line as Result, the Record line and exactly one pointer, then any gap lines. The same when the first line is over the cap (one pointer, not two). A summary with a `Result:` line that fits and no later failure count (AC3c), and a one-line summary, show no pointer.
- AC3a: a bare `Result:` line with counts on the lines below shows the pointer.
- AC3c: with a `Result:` line, a later "2 failed" line shows exactly one pointer; a later "0 failed" line, a later `Known gap:` or FAIL line with a count, and a later `Revert evidence` line with a count show none.
- AC3b: an empty `Result:` line plus an empty `Known gap:` line renders a `- Known gap:` line.
- AC4: a long Approach with no Out of Scope bullets is cut with the pointer last and does not join its last source line; with bullets, the Leaves out line is kept as today. The Record line is still kept (gaps hotfix AC5).
- AC5: an investigation whose only "root cause" heading is the H1 gives `(none recorded)`; an H2 and an H3 still work.
- AC6: `render_lifecycle_lines` is gone, with a grep of tools, tests, docs and .claude showing no reference; `discover_changed_files` and the `files` parameter are unchanged.
- AC7: each F8 test fails against a mutant made for it: T14 and its counterpart with the lifecycle line dropped from the ticketless body; T13 with a cap not applied; the known-gap test with gap lines not rendered; the result-shape test with `matches` always true.
- AC8: the card line is one line; the docs and card checks in the scoped tests pass.
- AC9: the 6 scoped tests/tools files from TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE pass, in a slot from rpg-planner, each run's output teed to a `.out` file cited in the Record line. Revert evidence: the new AC1-AC5 tests (AC3a, AC3b and AC3c included) run against origin/main's `pr_render.py` and `ticket_field_values.py` in a scratch copy outside the repo and off the root disk (no `git stash`, no committed loader); the line says which fail.

## Related Tickets
- TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP (merged as #1033 = db86097db; same functions).
- TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE (#1028, introduced these).

## Related Docs
- `docs/guides/delivery_process.md` ("PR Body Template").

## Related Stored Artifacts
- None (hotfix).

## Related Code Areas
- `tools/delivery/pr_render.py`, `tools/ticket_field_values.py`, `.claude/agents/implementer.md`, `tests/tools/test_delivery_pr_render.py`, `tests/tools/test_lifecycle_section.py`, and the test file that holds `check_pr_fields`' tests.

## Assumptions / Open Questions
- Counts behind F1 (executed by the planner, regex parse of done TCK-202611* tickets): 216 tickets, 1 with a `Result:` line in Test Summary, 114 multi-line without one, 17 with a later "N failed" line not marked FAIL, Known gap or Revert evidence. The 17 were not classified; some are red-without-the-fix evidence.
- Until this lands, every planner checks the Test Summary by hand for later failure lines (lead, 7273247698).
- No test runs on u24 without rpg-planner's slot.

## Durable state, lifecycle and clocks
N/A: no src change. Tooling, docs and one agent card.

## Problem
`_verification_filler` (tools/delivery/pr_render.py:687) shows one Test Summary line, a `Result:` line or else the first nonblank one, and the pointer appears only when that line itself is over the cap. The body before #1028 printed the whole summary, so a later failure line now leaves no trace.

## Approach
A pointer to the Test Summary now follows the Record line when the shown Result does not cover the summary: no valued first `Result:` line, or a later "N failed" count that no gap line carries.
Line-start HTML comments are stripped before any cut, and a comment-only field counts as missing. The other low findings are small fixes and stronger tests.

## Revert Path
Revert the PR's merge commit. It changes only how a PR body is rendered and how one advisory check reads a field; no data or state is written.

## Implementation Notes
- `strip_block_comments` lives in `ticket_field_values.py` and is imported in both of `pr_render.py`'s import branches. An unterminated line-start `<!--` loses only its marker. `extract_known_gaps` still reads the raw text.
- Summary: block comments are stripped from the whole Completion Summary before its first paragraph is taken (confirmed by the planner).
- The pointer is judged on the first `Result:` line, the one shown (planner, after the code read); a later "N failed" means any line other than the one shown.
- F7 is narrowed by the lead's ruling: only `render_lifecycle_lines` is removed. A grep of tools, tests, docs and .claude shows one reference before (its definition) and none after. `discover_changed_files` and the ticketless `files` parameter are unchanged.
- T13 (AC7): the original fixture could not exceed any cap (uncut counted lines per section: 2/2, 1/4, 2/4, 3/3, 2/3, 1/2), so a "cap not applied" mutant survived it. By the planner's ruling its appended `## Problem` is now four lines that count as five. Its assertions are unchanged apart from D4's sum.
- CI on 831f70152 failed `test_agent_working_paths_guard::test_no_live_code_names_a_moved_root`: two new test lines built tmp paths from the literal `stored_artifacts`. The 6 scoped files do not include that guard, and the pre-push hook's suggestion to run the touched CI lane was not followed. d22b0bfbc builds both paths from `STORED_ARTIFACTS`; paths and assertions are the same.
- With `-k test_more_`, the revert run also selects 4 older tests whose names start `test_more_than_the_threshold`; they are not part of the evidence.

## Test Summary
Result: 431 passed, 0 failed, on d22b0bfbc: the 6 scoped tests/tools files and the path guard file (CI's first run on 831f70152 was red on that guard); nothing else was run here.
Record: this ticket; outputs under /mnt/data2/tmp-u24/result_pointer/: ci_fix_seven_files.out, six_files_close.out (420 passed on f6fa06fb6, before the guard fix), revert_named.out, m1_no_lifecycle_in_ticketless.out, m2_sum.out, m2_old_count_note.out, m3_no_gap_lines.out, m4_matches_always_true.out.
Revert evidence: db86097db's pr_render.py, template and ticket_field_values.py in a scratch copy off the root disk, loaded by a plugin kept outside the repo: 12 of the 16 selected new test cases FAIL there (AC1 three, AC2 two, AC3, AC3a, AC3b, AC3c, AC4, the H1 case of AC5, the comment-only check_pr_fields test); the other 4 keep behaviour and pass (mid-line and fenced comment, no pointer for a covered summary, the H2 and H3 root-cause cases).
Revert evidence, mutants (AC7): no lifecycle line in the ticketless body, 2 tests FAIL (T14 and its counterpart); no gap lines, 1 FAIL; matches always true, 1 FAIL; cap not applied, T13 FAILs with the counted-line sum (5 over 4) and passes with the old physical-line count (scratch copy, note only).

## Files Changed
- tools/delivery/pr_render.py, tools/ticket_field_values.py
- .claude/agents/implementer.md (one line)
- docs/guides/delivery_process.md (caps paragraph)
- tests/tools/test_delivery_pr_render.py, tests/tools/test_lifecycle_section.py, tests/tools/test_ticket_field_values.py

## Completion Summary
A PR body now says when the one Test Summary line it shows is not the whole story, with a pointer to the full text.

A hidden HTML comment can no longer cut away the rest of a body, and a field holding only comments counts as empty. Known limit: a `Result:` line that wraps onto a second source line shows its first line only.
