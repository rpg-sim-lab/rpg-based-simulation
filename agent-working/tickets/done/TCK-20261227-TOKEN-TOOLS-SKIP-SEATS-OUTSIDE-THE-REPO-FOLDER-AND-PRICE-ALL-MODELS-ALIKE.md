---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE
phase: done
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE

## Title
The token tools miss seats whose worktree lies outside the repository folder, and price every model alike

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 7; src 0; layers 1

## Request Summary
Finding of lead-planner-u24, 2026-12-27, from a recount of seat tickets against worker tickets. Checked by agent-working-planner-u24 the same day.

## Scope
1. **Which sessions count.** `PROJECT_GLOB_HINT = "*rpg-based-simulation*"` (`real_token_usage.py`) picks sessions by the name of their start folder. Seats started from `/mnt/data2/rpg-wt/*` never match: rpg-implementer and rpg-implementer-2 are missing. The same constant feeds the seat overview of `context_size.py`, so these seats are missing there too. Decide by what the session belongs to: its folder is a worktree of this repository, or the transcript names a roster seat. A longer list of name patterns only moves the gap. Probe and scratch folders stay out.
2. **What a token costs.** `token_cost_weights.json` has one weight set for all models with cache read at 0.1 of input. Make it one row per model: price per class, with a source link and the date it was read. A model without a row is named in the report and gets no silent default.
3. Each report says which start folders it read and which it left out, with the number of transcripts, so a gap like this one shows.
4. Mark the earlier baselines that used the old count (`docs/agent-monitoring/README.md`): too low for builders, too high for long sessions. Do not recompute them.

## Out of Scope
- The in-session context warning: it reads its own session's transcript and is not affected.
- Which PRs a turn counts for: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE. Build the two together: same files.

## Acceptance Criteria
1. A session in a worktree outside the repository folder is counted by the token report and shown by `context_size.py` (test); one of an unrelated project is not (test).
2. Two models with equal tokens get costs in the ratio of their prices (test); an unknown model is named (test).
3. For at least two finished worker runs the modelled cost equals the cost in their run records within 5%; the figures stay out of the repository.

## Related Tickets
TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE, TCK-20260921-REAL-TOKEN-TELEMETRY

## Related Docs
docs/agent-monitoring/README.md ("Token Report per Ticket, Seat and Stage")

## Related Stored Artifacts
None yet.

## Related Code Areas
tools/agent-monitoring/, tools/sessions/context_size.py

## Assumptions / Open Questions
- Published prices per million tokens, read 2026-12-27 on the model pages of platform.claude.com: Opus 5.6 input 4, output 20, cache write 5 (5 min) and 8 (1 h), cache read 0.20; Sonnet 5.6 input 2, output 10, cache write 2.50 and 4, cache read 0.10. Cache read is 5% of input for both, and for Opus 5.5 and Sonnet 5.5; it is 10% for Haiku 5.5 and 2.5% for Fable 5.2.
- The figure stays modelled: there is no billing source.
- Other readers of `iter_transcript_files` change with it: context_pilot_report, skill_list_report, startup_inventory. Say in the PR which of their figures move.
- The planner checks criterion 3 on the host, not the worker.
- Token saving ended (#1093 8158236943). The after-report of the epic waits for this: without it both game implementer seats are missing from its numbers.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
On u24, 70 and 134 transcript files of two `rpg-wt` worktrees are never read. Long sessions, which mostly read cache, look dearer than they are, and an Opus seat looks as cheap per token as a Sonnet worker.

## Approach
See plan.md: one function decides which sessions count, for every tool; prices become one row per model.

## Revert Path
Revert the commit; the reports return to the old count.

## Implementation Notes

- One rule, `RepoSessions` in `real_token_usage.py`, used by `select_transcripts` / `iter_transcript_files` and by `seat_rows`. Worktree list, roster and run records are read only when a start folder's name does not decide; the in-session context warning does not use the rule.
- `roster_seat_names` moved from `token_report.py` to `real_token_usage.py` (imported back), so both share it.
- One price table (plan step 4): `prices_usd_per_mtok` in `daily_report_rules.json`, unchanged. Both reports find a model's row with `price_of` in `model_prices.py`. `token_cost_weights.json` keeps the label, the note and the noise band.
- A model without a row adds 0 to every cost figure and ratio; the cost line names it with its token count.
- The source link is the site and "model pages": the ticket gives no page address.

## Test Summary

Light run of the token report, cut metrics, repo sessions, real token usage, context size, daily report and tools orphan tests: 194 passed; ruff clean.

## Files Changed

- `tools/agent-monitoring/`: `real_token_usage.py`, `token_report.py`, `token_report_metrics.py`, `token_cost_weights.json`, `model_prices.py` (new), `daily_report_numbers.py`
- `tools/sessions/context_size.py`
- `tests/tools/`: `test_repo_sessions.py` (new), `test_token_report.py`, `test_token_report_cut_metrics.py`, `test_daily_report_numbers.py`
- `docs/agent-monitoring/README.md`

## Completion Summary

The token report and the context reader now count seats whose worktree lies outside the repository folder, and leave out sessions of unrelated projects. Each model is priced by its own row of the one price table; a model without a row is named. AC3: for all 23 recent finished worker runs that were compared, the calculated cost is within 5% of the cost in the run record. Figures of context_pilot_report, skill_list_report and startup_inventory move too, because they use the same session rule.
