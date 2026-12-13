---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT
phase: done
date: 2026-12-13
tags: [agent-monitoring, process-improvement]
---

# TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT

## Title
The token report shows per seat: turns woken by peer messages, cost per turn and context size, and compares two windows

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 4; src 0; layers 0

## Request Summary
Item 4 of the direction: measure first, so that the reset rule, subagents and scripts can be judged before and after. Order (agent-working-planner-u24): 1 SEAT-COST measurement, 2 CONTEXT-SIZE check, 3 CARDS, 4 MERGE-READINESS, 5 REGISTRY-RESYNC, then router part B.
Owner direction #1093 7665933516 (2026-12-13; threshold 250k per #1093 7665975124), relayed by lead-planner-u24. Survey by an Explore subagent on origin/main dc6ff05c2. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
1. `tools/agent-monitoring/token_report.py` gets a per-seat table. For each seat it shows:
   - turns, and turns woken by a peer message (trigger `peer_message`), with their share;
   - tokens per turn (median and mean);
   - context size at the end of each turn: median, p90 and max. Context size is the last assistant message's `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`. Output tokens are not counted.
   - turns ending at or above 250k.
2. `--compare-until <iso>` (or an equivalent) prints the per-seat table for the window before and after a cut point, side by side.
3. `--json` writes the same numbers to a file, so a later run can be compared with this baseline.
4. A baseline run over the 7 days to the PR's merge, saved with the ticket as evidence.

## Out of Scope
- Any hook or warning (TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING).
- Changing how tokens are attributed to tickets or stages.

## Acceptance Criteria
1. On a fixture transcript set, each Scope 1 column is tested. Context size uses the last message of the turn and excludes output tokens.
2. The compare mode is tested on a fixture whose cut point splits it.
3. `--json` round-trips: the file holds the same numbers as the table.
4. The baseline output is committed or cited by sha in the ticket, with its window.
5. Run tests/tools/test_token_report.py, every `git grep -l` hit for the module, ruff and mypy.

## Related Tickets
- TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE (the report this extends)
- TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS (partial overlap: messages per close; cite it, do not duplicate)
- TCK-20261213-RULE-LINES-SAY-THE-BOOKKEEPING-CHECKS-WARN (rides this PR)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/ (README, schema.md)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT/

## Related Code Areas
- tools/agent-monitoring/token_report.py
- tools/agent-monitoring/real_token_usage.py (`context_tokens` already uses the owner formula, L80-81)

## Assumptions / Open Questions
- Reading seat transcripts is read-only and needs no host slot unless it imports src (it does not).

## Durable state, lifecycle and clocks
N/A: agent tooling only; no simulation state.

## Problem
The 12-13 token report found 71% of tokens in turns woken by peer messages. Nothing reports per-seat cost per turn or context size, so the effect of the new rules cannot be seen.

## Approach
Extend token_report with a per-seat table, a two-window compare mode and JSON output; record a baseline.

## Revert Path
Revert the PR.

## Implementation Notes
- The compare flag is `--compare-at`; a turn whose last message is at the cut belongs to "after". Both approved with the plan (74a4c4c3f).
- The baseline window is the 7 days ending at the run (2026-12-13T04:41:56Z), not at the merge (Scope 4), because the run has to be in the PR. This host only.
- Messages with zero usage (failed calls) are ignored. Not in the plan.
- The first test run failed one test: a `--json` file read back listed "after" before "before", so the table cells swapped. The order now comes from the cut (0d570fba8).

## Test Summary
Result: pass. Final run on fbf475781: every file naming the module plus the registry tests pass (30, 196, 71), ruff clean, mypy_gate 0 new (baseline 1332). The 63-file run before it (92d836438) had one failure, fixed in code.
Run 1, 92d836438: 1628 passed, 1 failed (`test_json_file_holds_the_table_numbers`), 1 skipped, 1 xfailed; registry in sync.
Run 2, fbf475781 (the fix plus a merge of origin/main): test_token_report 30 passed, test_generate_retro 196 passed, test_generate_registry 71 passed; registry in sync.

## Files Changed
- tools/agent-monitoring/token_report.py
- tests/tools/test_token_report.py
- docs/agent-monitoring/README.md

## Completion Summary
The token report now prints a per-seat table (turns, peer-woken turns, tokens per turn, turn-end context, turns at or above 250k, subagent tokens), compares two windows with `--compare-at` and writes the same numbers with `--json`.
Baseline: `seat_cost_baseline.jsonl` (sha256 6df09f0e170226d7cd41c186f0719f4bc505722c41b03b49a87fb7768b7cf90c) and `seat_cost_baseline.md` in stored artifacts. All seats: 4,161 turns, 88% woken by a peer message, median 753,593 tokens per turn, context median 231,355, 45% of turns ending at or above 250k.
