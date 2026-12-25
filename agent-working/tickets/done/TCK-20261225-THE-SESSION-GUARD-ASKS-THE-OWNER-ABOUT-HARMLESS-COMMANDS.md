---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SESSION-GUARD-ASKS-THE-OWNER-ABOUT-HARMLESS-COMMANDS
phase: done
date: 2026-12-25
tags: [process-improvement]
---

# TCK-20261225-THE-SESSION-GUARD-ASKS-THE-OWNER-ABOUT-HARMLESS-COMMANDS

## Title
The session guard asks the owner about harmless commands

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
files 5; src 0; layers 1

## Request Summary
Owner decision, 2026-12-25 (#1093 8059222653), both hosts: harmless commands stop asking the owner. Passed on by lead-planner with the cause.

## Scope
1. `merge` counts only as part of a `gh` command, not as a word anywhere beside one.
2. A push whose destinations are all literal feature branches does not ask because the rest of the command is hard to read.
3. A test for each critical form that must keep asking.

## Out of Scope
The deny and ask lines in settings, the writer lease, who may merge, and critical forms that did not ask before this change (listed below).

## Acceptance Criteria
1. `git merge --ff-only` and `git merge-tree` beside a `gh` call do not ask.
2. A push with a readable feature-branch destination does not ask, `-u origin name` included.
3. PR merges (command, API, GraphQL), pushes to the default branch and remote deletes ask in every shape in which they asked before.
4. Push destinations that cannot be read still ask.

## Related Tickets
TCK-20261007-SESSION-GUARD-CRITICAL-ONLY-ASKS, TCK-20261006-GUARD-OWN-BRANCH-GIT-ALLOWED, TCK-20261031-SDLC-GUARD-PAYLOADS-AND-SECRET-REDACTION

## Related Docs
docs/plans/agent_infrastructure/session_layer_working_process.md (section 10)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/guard.py, tools/sessions/classify.py, tests/tools/test_session_guard_harmless_commands.py

## Assumptions / Open Questions
Found, not changed: a few critical shapes do not ask, before or after this change. Examples: a GraphQL merge inside `eval`, `bash -c` or backticks; a merge API call inside a double-quoted substitution; a plain `git push origin {a,main}`; a push or merge right after `do` or `then` in a command that is otherwise readable. The guard reduces mistakes and is no sandbox. Whether to close them is for the lead and the owner.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/guard.py:85` (0fc9a4713): a command the guard cannot fully read (it holds `$(...)` with `git` or `gh`) asked when its text had the words `merge` and `gh` anywhere, and for any push. Over 10,657 ubuntu commands since 12-18, 185 asked; 122 of them only for the two words.

## Approach
`critical_text` looks for `merge` inside one `gh` command, also with substitutions collapsed. The classifier marks a push as readable only when it parsed every push in the command and each destination is a literal, non-default branch.

## Revert Path
Revert the commit.

## Implementation Notes
Redirections (`2>&1`, `> log`) were read as branch names, so `git push origin 2>&1` on main did not ask. They are dropped now, and that push asks.

## Test Summary
New file `tests/tools/test_session_guard_harmless_commands.py`: harmless commands, and 24 critical operations each beside four harmless ones, for a seat and for a plain session. With the other test files that name the guard or the classifier, and `tests/docs`: 1151 passed, 2 skipped, 1 expected failure.

## Files Changed
- tools/sessions/guard.py
- tools/sessions/classify.py
- tests/tools/test_session_guard_harmless_commands.py
- docs/plans/agent_infrastructure/session_layer_working_process.md

## Completion Summary
Replay of the same commands with each seat's own role: 185 asks before, 32 after. In 570 combinations of critical operations and shell shapes none lost its ask; 16 more ask.
