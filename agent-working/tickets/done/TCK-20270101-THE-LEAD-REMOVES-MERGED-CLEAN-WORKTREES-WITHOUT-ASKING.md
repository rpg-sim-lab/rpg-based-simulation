---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-LEAD-REMOVES-MERGED-CLEAN-WORKTREES-WITHOUT-ASKING
phase: done
date: 2027-01-01
tags: [ai, governance]
---

# TCK-20270101-THE-LEAD-REMOVES-MERGED-CLEAN-WORKTREES-WITHOUT-ASKING

## Title
The lead removes merged clean worktrees without asking

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 10; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8260486555, relayed by lead-planner-u24: on u24 that seat may remove a worktree that is merged at its head and holds nothing unsaved, never forced, the branch stays. Every other deletion still asks.

## Scope
The existing tool `prune_branches --worktrees --execute`: a permission check for Claude sessions, a check for unsaved ignored files, and `--only <path>`. The grant for the one seat.

## Out of Scope
A plain `git worktree remove` keeps asking. What the tool does for the owner in his own shell is unchanged.

## Acceptance Criteria
1. In a Claude session `--execute` refuses unless the seat's grant, with an owner comment id, is on `origin/main`; a worker is always refused.
2. A worktree with ignored files that are no cache or test output, run data included, is kept and the files are named.
3. `--only` removes the named worktree and no other; an unknown path removes nothing.
4. In a Claude session the tool deletes no branch, local or remote, and no grant changes that.

## Related Tickets
TCK-20261008-SESSION-MERGED-WORKTREE-PRUNE, TCK-20261231-THE-SAFETY-CHECK-ASKS-LESS-ABOUT-HARMLESS-PUSHES

## Related Docs
docs/guides/delivery_process.md, docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/prune_branches.py, tools/sessions/headless_end.py, tools/sessions/headless_end_output.py, registries/session_authority.yaml

## Assumptions / Open Questions
"Only on u24" holds because the seat exists only on that host; the tool does not check the host name.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: no defect. Each removal by the lead asked the owner, although he had allowed them (#1093 7879876328): 13 of the 44 questions of 2026-12-27 to 12-31.

## Approach
The tool already proved merged, clean, no seat and no process. It now also keeps a worktree with unsaved ignored files, which git deletes without a word, and reads the grant from `origin/main` like the command for a worker's worktree does. It writes a list of path, branch and commit first, as before.

## Revert Path
Revert the commit; the grant goes with it and the seat is refused again.

## Implementation Notes
Before this change any seat could run `--execute` and nothing asked; now all seats but one are refused. The owner's own shell, without a Claude session, may run it as before. The lead's read of the PR found that the same tool deleted merged branches, also on GitHub, without asking; that is refused now too (point 4). In the first dry run on u24, one worktree that counted as removable held run data; the new check keeps such a tree.

## Test Summary
The files in tests/tools and tests/static that name the changed modules: 1644 passed, 2 skipped. Dry run on u24: 4 worktrees removable, nothing was removed; `--execute` as the lead seat is refused until the grant is on main.

## Files Changed
tools/sessions/prune_branches.py, headless_end.py, headless_end_output.py and the card of lead-planner-u24; registries/session_authority.yaml; docs/guides/delivery_process.md, agent_session_reset_boundaries.md; tests/tools/test_prune_merged_worktrees.py, test_session_prune_branches.py

## Completion Summary
On u24 the lead can remove merged worktrees that hold nothing unsaved, through one checked command; every other seat is refused.
