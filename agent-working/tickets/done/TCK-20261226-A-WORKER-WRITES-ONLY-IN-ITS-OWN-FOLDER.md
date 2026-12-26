---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER

## Title
A background worker can write only in its own folder, and each planner runs one worker of its own domain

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
files 6; src 0; layers 1

## Request Summary
Owner #1093 8084093300: three worker fixes, then a trial (one day, 8084210641) with one worker per domain on both hosts. This ticket is fix (b) and the start checks for more than one domain.

## Scope
1. The supervisor starts the worker inside bubblewrap: everything read-only except the paths in plan.md.
2. No bubblewrap, or it cannot start: the start is refused before the run is claimed. There is no switch to go without it.
3. Settings per host in `limits.yaml` (worker environment, writable paths, open runs).
4. `start` refuses a role that does not accept dispatch from the planner, and a second open run of the same planner.
5. The host lead of a refusal comes from the host, not from the role name.

## Out of Scope
Protection against a hostile program (the user's service manager stays reachable); permission files; the ubuntu test script (the other ticket).

## Acceptance Criteria
1. In a confined process, writes to the worktree, a git commit there, the run folder and /tmp work; writes to another worktree, the home folder, the shared git config and git hooks fail. One test each, real bubblewrap.
2. `stop` and the deadline still end every process of a confined worker.
3. With bubblewrap missing, `start` is refused, no run is claimed and no worker starts.
4. A foreign role and a second open run of one planner are refused; one test each.
5. One real worker run through this code ends `ok` (the planner does it).

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET; TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Related Docs
docs/guides/cross_session_messages.md (Headless workers)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER/

## Related Code Areas
tools/sessions/headless_*.py, registries/headless/limits.yaml, tests/tools/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Only instructions and refused commands keep a worker in its folder; it can write wherever the user can.

## Approach
Wrap the existing command in bubblewrap in one new module; keep limits in the existing file.

## Revert Path
Revert the commit.

## Implementation Notes
- New `tools/sessions/headless_sandbox.py` (mount list and start probe); the supervisor prefixes it to the worker command.
- `sandbox_argv` changes nothing but is not strictly pure: it asks git for the worktree's git folder, as plan.md says.
- The planner check maps a numbered seat to its base role for `accepts_dispatch_from`; the one-open-run limit counts the
  planner's seat id.
- The monitoring store folder is named through `AGENT_MONITORING.name`, as `monitoring_store` does.
- Tests patch the host tag and drop the host's real writable paths, in the detached supervisor through a shim script, so
  no test mounts a real path writable. Where bubblewrap cannot run they also drop the confinement.

## Test Summary
207 passed with the light script on u24desktop: the five headless test files, `test_session_roster.py` and
`test_agent_working_paths_guard.py`; the real-bubblewrap tests ran. After the merge of both tickets the 30 related test files gave
1,191 passed, 1 skipped (three light-script runs); ruff has no new finding in the tools files.
AC5: worker run r20261226112110-6dd2fd on u24desktop, 24 s, 0.12 USD, `ok`, no refused command. It ran at 7130335e2 in a
throwaway copy of the repository with its own local `origin/main`, because limits are read from main. It committed, ran
ruff and 22 tests, and its writes to the main checkout, the git hooks, the real repository, another worktree, the
measurement folder and the home folder all failed as read-only; the planner looked in those folders afterwards and found
nothing. A first run (r20261226043230-a68c2c) ended after 5 s: the copy was not yet trusted by Claude Code.

## Files Changed
`tools/sessions/headless_{sandbox (new),supervisor,worker,runs}.py`, `tests/tools/test_session_headless_{sandbox (new),
worker,runs,end,prune}.py`, `docs/guides/cross_session_messages.md`, this ticket. `limits.yaml` came with the plan commit.

## Completion Summary
A worker runs inside bubblewrap and can write only in its worktree, its run folder and the listed shared paths; each planner
has one open run at a time and only for roles that accept its dispatch. Not shown yet: a confined run on ubuntu (after the merge).
