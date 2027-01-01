---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-EVERY-DOMAIN-USES-BACKGROUND-WORKERS
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-EVERY-DOMAIN-USES-BACKGROUND-WORKERS

## Title
Every domain uses background workers

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 35; src 0; layers 1

## Request Summary
Owner decisions rpg-private#2 8282540644 and 8282545724, sent by lead-planner-u24 with the settings they need.

## Scope
Start and end grants, each on the terms of rpg-planner-ubuntu, for these planners and their own implementer role:
- ubuntu: codebase-planner, asset-planner, perf-planner, architecture-planner, platform-planner, agent-working-planner
- u24: architecture-planner-u24, platform-planner-u24
A permission file and a worker slot per role, the ubuntu limit of two open runs, the rule row and the worker guide.

## Out of Scope
Wider rights for a worker. What does not fit yet is listed in the guide ("What a worker cannot do yet"); each is an owner question of its own.

## Acceptance Criteria
1. Each of the eight planners has the grant, its worker role takes work from it, has a slot besides the regular seat, and has a permission file equal to its host's existing one.
2. ubuntu takes at most two open runs, each planner one; u24 stays at three.
3. On ubuntu a busy check script is retried and not taken as a refused command.
4. The rules page has the decision, and the row it replaces is listed as replaced.

## Related Tickets
TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Related Docs
docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
registries/session_authority.yaml, registries/session_roles.yaml, registries/headless/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`registries/headless/limits.yaml:52` let one worker run on ubuntu for all planners together, and eight planners had no grant. Their worker
roles had one slot, which is never given to a worker, so a grant alone would not have let one start.

## Approach
Same terms, same command lists, one more slot. Nothing a worker may do gets wider.

## Revert Path
Revert the commit; the planners then have no grant on main and `start` refuses them.

## Implementation Notes
Two workers on ubuntu share one lock for tests and type checks, in a shared folder; each test run has its own subfolder, and the type
check cache is used only under the lock. So they wait for each other and do not mix. A worker now retries for up to 15 minutes.

## Test Summary
Every tools test file that reads these settings: 1750 passed and 4 failed. Two took a role with one slot as their example and pass after the
correction. Two in test_session_record_seat.py fail only on this computer, because of a dangling link in an old run folder. No worker was
started with a new grant: it counts only once it is on main.

## Files Changed
agent-working/lead/rules_in_force.md, docs/guides/cross_session_messages.md, registries/headless/agent-working-implementer.json, registries/headless/architecture-implementer-u24.json, registries/headless/architecture-implementer.json, registries/headless/asset-implementer.json, registries/headless/codebase-implementer.json, registries/headless/limits.yaml, registries/headless/perf-implementer.json, registries/headless/platform-implementer-u24.json, registries/headless/platform-implementer.json, registries/session_authority.yaml, registries/session_roles.yaml, tests/tools/test_session_headless_runs.py, tests/tools/test_session_launch.py, tests/tools/test_session_resolve_and_hook.py, tools/sessions/cards/session-agent-working-implementer.md, tools/sessions/cards/session-agent-working-planner.md, tools/sessions/cards/session-architecture-implementer-u24.md, tools/sessions/cards/session-architecture-implementer.md, tools/sessions/cards/session-architecture-planner-u24.md, tools/sessions/cards/session-architecture-planner.md, tools/sessions/cards/session-asset-implementer.md, tools/sessions/cards/session-asset-planner.md, tools/sessions/cards/session-codebase-implementer.md, tools/sessions/cards/session-codebase-planner.md, tools/sessions/cards/session-perf-implementer.md, tools/sessions/cards/session-perf-planner.md, tools/sessions/cards/session-platform-implementer-u24.md, tools/sessions/cards/session-platform-implementer.md, tools/sessions/cards/session-platform-planner-u24.md, tools/sessions/cards/session-platform-planner.md

## Completion Summary
Every planner of a domain that builds can start one worker at a time on its own computer, on the terms that already hold.
