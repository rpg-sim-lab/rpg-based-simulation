---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP
phase: done
date: 2026-11-30
tags: [delivery, ai]
---

# TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP

## Title
The rendered PR body drops known gaps, including a FAIL, past Verification's 3-line cap

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Request Summary
Since #1028, `pr_render.py` counts each `Known gap:` line inside Verification's cap of 3, after Result and Record, so gaps drop out of PR bodies. Found and executed by agent-working-planner-u24 (1028#7268714000). The owner chose the fix (#715 7268730576): "Hotfix: gaps outside cap (Recommended)". Every known gap renders as its own shortened line outside the cap, and a gap is suppressed only if it is visible in the Result as rendered.

## Scope
1. `tools/delivery/pr_render.py`:
   - `_verification_filler` returns only the Result and Record lines.
   - `Filler` gets `uncapped: Optional[Callable] = None`. `_ticket_block` calls it as `fn(ticket, ctx, rendered_lines)` after `cap_lines` and appends what it returns, in both the single and the multi-ticket layout.
   - Verification's `uncapped` returns one `- Known gap: ...` line per gap from `extract_known_gaps`, in order. An identical gap in both summaries shows once. A gap is skipped only when it equals the Result line as rendered (after any cut), with the `- `, `Result:` and `Known gap:` prefixes dropped from both sides: equality, not substring.
   - A gap line over `WRAP_WIDTH` is cut to at most 160 characters with `…`. If the line contains `FAIL` and the cut would lose the anchor, the kept window is centred on it. The anchor is the first `FAIL` not inside an id, `(?<![A-Z0-9-])FAIL`, else the first `FAIL`; if a nonzero count `\b[1-9]\d* failed` starts before that window and a window starting there still includes the anchor, the window starts at the first such match. `…` marks only an end that is really cut. A single unbroken word is cut by characters, never reduced to `…` alone (`textwrap.shorten` would do that).
   - The verification filler sets `keep_tail=True`, so a long Result cannot drop the Record line.
   - `_verification_extra` is unchanged: `none stated` only when no ticket has a gap.
2. `tools/delivery/templates/pr_body.md`: one comment sentence, "Known gap lines render outside Verification's cap." No heading, filler or cap changes.
3. `docs/guides/delivery_process.md`, two sentences only: the caps sentence and the "A match is one `Known gap:` line" sentence state the exception and the suppression rule.
   Added (lead, #715 7273247698, finding F2): the two "PR Lifecycle" references to `## What landed` name the template's real sections and the real position of `## Governing paths touched`.
4. Tests in `tests/tools/test_delivery_pr_render.py` (see Acceptance Criteria).

## Out of Scope
- Changing any cap, or which lines count as a gap (`extract_known_gaps`, including the revert-evidence skip).
- `_fit` for other sections, and fenced text in a Test Summary.
- Re-rendering open or merged PR bodies.
- The lint, `check_pr_fields` and the agent cards.

## Acceptance Criteria
- AC1: with a short Result and 3 gaps, all 3 render. With a Result over 160 characters and 1 gap, the gap renders.
- AC2: a Result line whose `FAIL` is in its cut tail also gives a gap line of at most 160 characters that shows `FAIL`. A Result that shows the gap in full (equality after the prefixes) gives no second line; a `2 FAIL` gap next to a `12 FAIL` Result still shows.
- AC3: a gap in `## Completion Summary` renders. A gap repeated in both summaries renders once.
- AC4: a gap of 300 unbroken characters renders at most 160 of them and ends in `…`.
- AC5: a Result that takes 3 counted lines still shows the Record line and the full-text pointer.
- AC6: with two tickets, each ticket's gaps render in its own block, and `none stated` is absent when either has a gap.
- AC7: on the #1027 fixture (T13), the ticket's FAIL line renders as a gap line that contains `1 failed`. Result and Record stay within the cap; T13 excludes gap lines from its count, and no other assertion is loosened.
- AC8: `--check` on a freshly rendered body with gaps reports no difference.
- AC9: the 6 scoped tests/tools files from TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE pass, in a slot from rpg-planner. Revert evidence: the new AC1-AC7 tests run against origin/main's `pr_render.py` in a scratch copy outside the repo (no `git stash`, no committed loader), and the line says which of them fail.

## Related Tickets
- TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE (#1028, introduced this).
- TCK-20261116-PR-RENDER-REVERT-EVIDENCE-READ-AS-KNOWN-GAP, TCK-20261029-PR-RENDER-KNOWN-GAPS-MISSES-GAPS-STATED-WITHOUT-FAIL (the gap rules this keeps).

## Related Docs
- `docs/guides/delivery_process.md` ("PR Body Template", and the Known gaps paragraph).

## Related Stored Artifacts
- None (hotfix).

## Related Code Areas
- `tools/delivery/pr_render.py`, `tools/delivery/templates/pr_body.md`, `tests/tools/test_delivery_pr_render.py`.

## Assumptions / Open Questions
- Keeping `FAIL` in the kept window, and `keep_tail` for Record, are the planner's reading of the owner's decision: without them a shortened gap could still hide its FAIL, and Record could still drop. The lead confirms both with the S4.
- No test runs on u24 until rpg-planner says the host is free (lead, 2026-11-30).

## Durable state, lifecycle and clocks
N/A: no src change. Tooling and docs only.

## Problem
`_verification_filler` (tools/delivery/pr_render.py:687) appends the gap lines after Result and Record, and `cap_lines` then cuts the whole block to 3 counted lines. A Result over 160 characters counts as 2, so every gap is cut. A gap inside a long Result is also suppressed against the uncut Result text, so a FAIL in the cut tail shows nowhere. The plan for #1028 put gaps inside the cap; the implementation followed it.

## Approach
Verification's capped block is now only Result and Record (`keep_tail`, so Record stays). Gap lines come from a new `Filler.uncapped` hook that runs after the cap; a gap is hidden only when it equals the Result as rendered.
A long gap line is cut to 160 characters, keeping a `FAIL` outside an id, and an earlier "N failed" when the window can hold both.

## Revert Path
Revert the PR's merge commit. It only changes how a PR body is rendered; no data or state is written.

## Implementation Notes
- `_gap_line` and `_verification_gaps` in `pr_render.py`; the gap-line design includes the amendments H1 and H2 (designer; lead #715 7273247698) and the planner's anchor addition (first `FAIL` matching `(?<![A-Z0-9-])FAIL`, else the first).
- `extract_known_gaps`, every cap and `_verification_extra` are unchanged. F1 and F3-F8 of the designer's read are not in this ticket.
- On #1027 the only `FAIL` is inside a ticket id, so the anchor is the fallback; the window starts at "1 failed".

## Test Summary
Result: 404 passed in the 6 scoped tests/tools files, 0 failed (slot from rpg-planner); no other tests were run.
Record: this ticket; the PR's CI log has the full run.
Revert evidence: origin/main c6a437959's pr_render.py and template in a scratch tree on /mnt/data2, loaded by a pytest plugin kept outside the repo; all 9 of 9 selected tests FAIL there (the 8 new test_gaps_ tests for AC1-AC6 and AC8, and the extended T13 for AC7), and all 9 pass on the new code.

## Files Changed
- tools/delivery/pr_render.py, tools/delivery/templates/pr_body.md (one comment sentence)
- docs/guides/delivery_process.md (caps sentence, Known gap sentence, and the two "PR Lifecycle" heading references, F2)
- tests/tools/test_delivery_pr_render.py

## Completion Summary
Every known gap now renders as its own line outside Verification's 3-line cap, so a gap, including a failure line, can no longer drop out of a PR body.

A gap is hidden only when it equals the Result line as rendered, and a long gap line is cut to 160 characters without losing its failure marker. A long Result can no longer drop the Record line. Uncapped gap lines have no upper bound, as the owner chose.
