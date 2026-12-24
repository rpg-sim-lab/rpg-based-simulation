---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HOST-QUEUE-ASKS-NO-RUNNER-READS-AND-TWO-REFUSED-SHELL-FORMS
phase: open
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-HOST-QUEUE-ASKS-NO-RUNNER-READS-AND-TWO-REFUSED-SHELL-FORMS

## Title
A host ask made with the repository's copy of host_ask.sh waits in a queue no runner reads, and the job check refuses two ordinary shell forms

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Both were met in daily use by agent-working-planner-u24, December 2026.
1. `host_ask.sh` keeps its queue beside itself. The repository's own copies (`tools/sessions/host_queue/v5/`, `v6/`) therefore write a `host_queue.tsv` in the worktree, print an id and exit 0, while the live runner reads only the installed folder.
2. The static check of a planner-approved job (`classify.py`) refuses a kit with `2>&1 <` or with `git -C $W`, so plain test kits go to rpg-planner for approval.

## Scope
1. A client script run from a folder that is not an installed queue stops with a message naming the installed one, and writes nothing.
2. `classify.py` reads a redirection that follows `2>&1`, and applies the git allow list to the subcommand after `-C <dir>`, a variable included.

## Out of Scope
Installing the new version on the live queue (a planner step under the host rules); any wider approval: memory, time and rpg-only rules stay as they are.

## Acceptance Criteria
1. Running the repository's copy of `host_ask.sh` exits non-zero, names the installed queue and creates no file.
2. The dry-run queues used by the tests still work.
3. A kit with `2>&1 < /dev/null` and one with `git -C "$W" rev-parse HEAD` pass the check.
4. `git -C "$W" push` and `git -C "$W" checkout` are still refused.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT, TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD.

## Related Docs
docs/guides/delivery_process.md (Short path)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/host_queue/v6/, tools/sessions/host_queue/classify.py, tests/tools/

## Assumptions / Open Questions
- Refusals reproduced 2026-12-23 with `classify.analyze` at cf011922a. `2>&1 < /dev/null` is split at the `&`, giving a false step: "MemoryMax: step `1 < /dev/null` is not in a systemd --scope with MemoryMax". `git -C "$W" rev-parse HEAD` counts as heavy because the word after `git` is `-C`: "gate: step `git -C $W` has no rpg_host_gate before it". Item 1 was read in the code, not run.
- How a folder is known to be installed is the implementer's choice, for example a marker written by `install.py`.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
An ask can look accepted and never run. Separately, harmless kits need a second planner's approval because of how a line is written.

## Approach
Refuse at the client, before an id is printed; widen the parser, not the rules.

## Revert Path
Revert the commit.

## Implementation Notes
- Item 1: `install` (v6) writes `host_queue_installed` into the queue root; `host_ask.sh` and `host_wait.sh` stop (rc 2) without it, before creating a file. The message names the folder of the running `host_runner.sh`, else `HOST_QUEUE_LIVE_LIB`. `cli verify` reports a live root without the marker.
- Limit: `v5/` is the byte-identical rollback copy and is not edited, so its `host_ask.sh` still writes beside itself; docs/guides/host_queue.md says not to run it from the repo.
- The live queue has no marker until the planner reinstalls; the installed (old) scripts do not look for one.
- Item 2 held 2026-12-24: agent-working-planner-u24 is extending the ticket text.

## Test Summary

## Files Changed

## Completion Summary
