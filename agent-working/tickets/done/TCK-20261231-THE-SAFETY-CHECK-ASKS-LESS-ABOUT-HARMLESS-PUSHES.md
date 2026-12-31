---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-SAFETY-CHECK-ASKS-LESS-ABOUT-HARMLESS-PUSHES
phase: done
date: 2026-12-31
tags: [ai, governance]
---

# TCK-20261231-THE-SAFETY-CHECK-ASKS-LESS-ABOUT-HARMLESS-PUSHES

## Title
The safety check asks less about harmless pushes

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8260018904: fix the most frequent false questions of the safety check now, with little effort.

## Scope
Two causes: the word "push" inside the name of a folder, file or branch, and a push of the current commit, held in a variable, to a branch named in the command.

## Out of Scope
Questions about removing worktrees: they are correct, the asking seat has no grant for it. A plain `git push` beside a `$(...)` or into another folder: its branch is not in the command.

## Acceptance Criteria
1. A command that has "push" only as part of a name does not ask.
2. A push of `$H` to a named branch other than main does not ask, when `H` was surely set to one commit in the same command and folder.
3. Merges, pushes to main or to a branch that is not readable, and deletions ask as before.

## Related Tickets
TCK-20261225-THE-SESSION-GUARD-ASKS-THE-OWNER-ABOUT-HARMLESS-COMMANDS

## Related Docs
None: no page describes this detail.

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/classify.py, tools/sessions/guard.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Of the 44 questions the check asked from 2026-12-27 to 12-31, 24 were about commands that could not merge, push to main or delete anything (tools/sessions/guard.py:83, tools/sessions/classify.py:295 before this change).

## Approach
"push" counts only as a word of its own or as the option `--push`. `$H:refs/heads/x` is read as `HEAD:refs/heads/x` when `H` is set exactly once, to `$(git rev-parse HEAD)` or a written-out sha, by a plain statement before the push, with no change of folder between. An empty variable would delete the branch, so every other form still asks.

## Revert Path
Revert the commit; nothing is stored.

## Implementation Notes
The word pattern now has one home, in the classifier; the guard uses the same one. Known limit: a script whose name holds "push" is no longer asked about because of its name. The lead's read of the PR found that the first version also let `--push` pass; fixed, with tests.

## Test Summary
The 15 test files in tests/tools that name the check: 1734 passed, 2 skipped. The 44 recorded questions replayed: 20 remain, of which 13 are worktree removals.

## Files Changed
tools/sessions/classify.py, tools/sessions/guard.py, tests/tools/test_session_guard_harmless_commands.py

## Completion Summary
The check asks 20 instead of 44 of the recorded questions; merges, pushes to main and deletions still ask.
