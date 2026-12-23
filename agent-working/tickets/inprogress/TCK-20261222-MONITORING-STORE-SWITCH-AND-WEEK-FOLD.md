---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD
phase: inprogress
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD

## Title
R7 step 2: hook-written monitoring rows go only to the host store, and the week close folds them into git

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 8; src 0; layers 0

## Request Summary
Second half of R7 (owner #1093 7884291197, retirement contract). TCK-20261220-MONITORING-ROWS-OUT-OF-GIT lands the store and writes both sides; this ticket retires the per-branch git rows once the one-week parallel run agrees. Split 2026-12-22 by agent-working-planner-u24 so each PR closes a ticket.

## Scope
Set the flag to `store` for the moved kinds. The week close copies this host's finished week from the store into `<week>/<host>-store.<kind>.jsonl`, then folds as today; each host folds its own rows. Readers take a finished, folded week from git and any other week from the store, by a recorded per-host fold marker, so no row counts twice and equal rows are never dropped as duplicates. The SessionStart stranded-rows warning and the pre-push dirty-shard warning cover only the kinds left in git.

## Out of Scope
Pruning the store (data deletion, needs its own owner-approved retention). `src/` readers. CLAUDE.md wording (TCK-20261220-CLAUDE-MD-RETIRE-WORDING).

## Acceptance Criteria
1. Seven days of parallel run on u24 and on Ubuntu, compare output recorded, no unexplained difference.
2. The owner has decided the delete protection for the store path (see Assumptions); not switched before that.
3. Folding a week twice adds no row; folding on the second host adds only that host's rows.
4. Retro and token_report over a folded week and over an unfolded week match the parallel-run output.
5. Rollback tested: flag back to `shards`, and rows written only to the store meanwhile still reach git through the fold.
6. The readers that see moved kinds only after the fold (git-ref readers, the ops dashboard, the other host's rows) are named in docs/agent-monitoring/README.md.

## Related Tickets
TCK-20261220-MONITORING-ROWS-OUT-OF-GIT (step 1, first), TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/, tools/sessions/session_start_hook.py, tests/tools/

## Assumptions / Open Questions
Owner item, open: `.claude/settings.json` asks before `rm *agent-working/agent-monitoring/*`, and `Bash(rm *)` is on the allow list, so a delete in the store path would run without a question. The move would remove a protection the rows have today.
Not known: whether Ubuntu runs the week close today.

## Durable state, lifecycle and clocks
Rows live in the host state root (lifecycle: per week, folded weekly, retained N weeks); inspected via the retro tool.

## Problem
225 shard files in W51; 26 shard/stranded/close-week tickets; #1173 25.6k stranded rows; a staging rule in every commit.

## Approach
Parallel run first (step 1), then flip the flag and fold weekly.

## Revert Path
Flip the flag back to `shards`, then run the fold once to bring store-only rows into git.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
