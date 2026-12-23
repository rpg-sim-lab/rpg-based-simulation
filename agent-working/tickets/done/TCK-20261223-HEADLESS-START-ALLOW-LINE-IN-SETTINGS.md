---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HEADLESS-START-ALLOW-LINE-IN-SETTINGS
phase: done
date: 2026-12-23
tags: [process-improvement, ai]
---

# TCK-20261223-HEADLESS-START-ALLOW-LINE-IN-SETTINGS

## Title
A planner can start a background worker without the owner's yes each time

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R2

## Estimate
files 2; src 0; layers 0

## Request Summary
The owner approved one settings line on 2026-12-23 (#1093 7984123846). Auto mode refused the first worker start; it ran only after the owner typed an approval in the planner's window.

## Scope
1. Add exactly this entry to `permissions.allow` in `.claude/settings.json`, directly after `"Bash(gh pr create *)"`, and change nothing else in the file:
   `"Bash(python3 -m tools.sessions.headless_cli start *)"`
2. In `tests/tools/test_settings_permission_rules.py`, one test: the exact line is in `allow`; it is the only allow entry that names `headless_cli`; and, with that file's own wildcard matcher applied to this one rule, it matches a `start` command and does not match `stop`, `end`, `wait` or `runs`.
3. In `docs/guides/cross_session_messages.md`, "Headless workers": one line that the project settings allow `start` (#1093 7984123846), that the grant check inside `start` is what refuses other seats, and that whether auto mode honours the line is not yet tested.

## Out of Scope
Any other permission, hook or grant. `stop`, `end`, push, merge and delete keep their prompts. The worker's own permission file (`registries/headless/`).

## Acceptance Criteria
1. `git diff origin/main -- .claude/settings.json` shows one added line and no removed line.
2. The new test fails without the line and passes with it.
3. Every file under `tests/` that names `settings.json` (`git grep -l settings.json -- tests`), plus `tests/tools/test_agent_working_paths_guard.py`, passes.
4. The PR body carries the four limits told to the owner in #1093 7984123846 and says that the owner merges it.

## Related Tickets
TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None.

## Related Code Areas
.claude/settings.json, tests/tools/test_settings_permission_rules.py

## Assumptions / Open Questions
That auto mode honours the line is a reading of the docs, not a result. After the merge the planner's first start with no approval in its window tests it, and the planner reports the result either way. If it is still refused, the planner proposes removing the line.

## Durable state, lifecycle and clocks
N/A: one configuration line.

## Problem
Auto mode refuses `headless_cli start`, so each worker start needs the owner at the keyboard, although the owner has granted these starts (#1093 7978657505).

## Approach
One narrow allow entry for `start` only. The checks inside `start` (grant, caller, limits, open runs, read from `origin/main`) stay the control on who may use it.

## Revert Path
Remove the line, its test and the doc sentence. Each start then asks again.

## Implementation Notes
The line is added after `"Bash(gh pr create *)"`. The owner confirmed it again in the implementer's window on 2026-12-23 before the edit; the edit was not refused and did not prompt.

## Test Summary
The new test failed without the line (1 failed, 10 passed). With it: every `tests/tools` file naming `settings.json` plus the paths guard, 672 passed, 1 skipped. Not run locally: `tests/docs/test_subsystem_ownership_lifecycle_doc.py`, which names `settings.json` only in a docstring and needs a host-queue slot; CI runs it.

## Files Changed
.claude/settings.json, tests/tools/test_settings_permission_rules.py, docs/guides/cross_session_messages.md, this ticket.

## Completion Summary
The project settings allow `headless_cli start`. Whether auto mode honours the line is untested until the first start after the merge. The PR body still has to carry the four limits of #1093 7984123846 and say the owner merges it.
