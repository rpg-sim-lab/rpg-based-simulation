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
Owner decisions, 2026-12-25, both hosts: harmless commands stop asking the owner (#1093 8059222653), and the older gaps of the guard are closed in the same PR (#1093 8059785611). Passed on by lead-planner; the gaps are listed in the review of PR 1368 (comments 8059733662 and 8060096635).

## Scope
1. In a command the guard cannot fully read, the known harmless forms of `merge` (`git merge`, `merge-base`, `merge-tree`, `merge-file`, `grep merge`) do not count as a PR merge. Any other spelling beside `gh` still asks.
2. A push whose destinations are all literal feature branches does not ask because the rest of the command is hard to read.
3. Critical commands that did not ask now ask: in loops, conditions, `case` branches and functions, after a single `&`, in `bash` with options before `-c`, between comments with apostrophes, in other spellings of `gh pr merge` and of a remote delete, `{a,main}`, `git send-pack`, `git worktree remove`, and a GraphQL merge inside `eval`, `bash -c`, backticks or a query file.
4. A test for each critical form.

## Out of Scope
The deny and ask lines in settings, the writer lease, who may merge, and the known gaps listed below.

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
Known gaps, left on purpose because they are disguises or because closing them would bring harmless prompts back. On their own these do not ask:
- a command held in a variable (`C='git push origin main'; $C`), `git $P origin main`, and a command sent over `ssh` or held in a script file;
- `git push $A my-feature`, where `$A` is read as the remote;
- `git push origin x >| log main` and `gh pr -R a\;b merge 5`; both ask beside a `$(...)`;
- a command run from a python heredoc, or a heredoc piped into a shell;
- wrappers the guard does not know: `flock`, `ionice`, `strace`, `parallel`, `systemd-run`, `find -exec ... +`, `time ( ... )`;
- `case $x in (a) ...`, and process substitution such as `cat <(gh pr merge 5)`;
- `git push --branches`, `git push origin :`, `git push --repo origin main`, `git push -o x main`;
- `gh pr close 5 -dc x`, and a direct `curl -X PUT` to the merge address;
- GraphQL `mergeBranch` and `enqueuePullRequest`;
- `gh repo delete` and `gh release delete`, which no rule covers.

The guard reduces mistakes and is no sandbox.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/guard.py:85` (0fc9a4713): a command the guard cannot fully read (it holds `$(...)` with `git` or `gh`) asked when its text had the words `merge` and `gh` anywhere, and for any push. Over 10,657 ubuntu commands since 12-18, 185 asked; 122 of them only for the two words.

## Approach
`critical_text` keeps the wide rule (`merge` and `gh` in one text) and takes out only the known harmless forms, so an unknown spelling asks. The classifier marks a push as readable only when it parsed every push in the command, each destination is a literal, non-default branch and each option is known. For the gaps it skips comments and shell keywords, collapses substitutions so that the words around one stay a single command, and also reads code inside strings.

## Revert Path
Revert the commit.

## Implementation Notes
A redirection such as `2>&1` was read as a branch name, so `git push origin 2>&1` on main did not ask. Plain output redirections are dropped now, and that push asks. Any other redirection keeps the push unreadable.

## Test Summary
New file `tests/tools/test_session_guard_harmless_commands.py`: harmless commands, the owner's example among them, and each critical operation alone and beside four harmless ones, for a seat and for a plain session. With the other test files that name the guard or the classifier, and `tests/docs`: 1602 passed, 4 skipped, 1 expected failure. Two of the skips are the known gap `git push $A my-feature`.

Known gap: a command held in a variable or a script file, or sent over `ssh`, is not read; the ticket lists the rest.

## Files Changed
- tools/sessions/guard.py
- tools/sessions/classify.py
- tests/tools/test_session_guard_harmless_commands.py
- docs/plans/agent_infrastructure/session_layer_working_process.md

## Completion Summary
Replay of 10,657 ubuntu commands since 12-18, with each seat's own role: 185 asks before, 36 after. 153 went away. 4 are new, caused by the closed gaps: 3 are `git worktree remove`, which is the owner's, and 1 is a loop that pushes `"refs/heads/$b:refs/heads/$b"`, where the branch cannot be read. In 570 combinations of critical operations and shell shapes none lost its ask: 499 asked before, 556 ask now.
