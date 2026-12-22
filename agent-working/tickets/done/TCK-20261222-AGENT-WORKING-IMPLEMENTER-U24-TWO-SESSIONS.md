---
status: historical
layer: guidelines
authority: P1
audience: agent
ticket_id: TCK-20261222-AGENT-WORKING-IMPLEMENTER-U24-TWO-SESSIONS
phase: done
date: 2026-12-22
tags: []
---

# TCK-20261222-AGENT-WORKING-IMPLEMENTER-U24-TWO-SESSIONS

## Title
agent-working-implementer-u24 may run two sessions, so a second instance can take seat-comms C2

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Source: lead-planner-u24's request of 2026-12-22 to agent-working-planner-u24; status: done by agent-working-planner-u24. The seat-comms epic (TCK-20261219-SEAT-COMMUNICATION-EPIC) has C3b closing on the one implementer while C2 (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS) has a reviewed plan and waits. A second instance `agent-working-implementer-u24-2` takes C2; the owner launches it after this merges.

## Scope
1. `registries/session_roles.yaml`: `agent-working-implementer-u24` placement `max_sessions` 1 -> 2.
2. Regenerated card `tools/sessions/cards/session-agent-working-implementer-u24.md` (`python3 -m tools.sessions.generate_agents`): the handover line gains "(instance N: same path, `-N` before `.md`)".

## Out of Scope
Launching the second instance (owner). Any change to the implementer's authority or dispatch list. Instance 2 keeps the role's rule "sole writer to your worktree": it works only in its own ticket worktree, never in `agent-working-u24`, which instance 1 holds.

## Acceptance Criteria
- AC1: `launch.py --dry-run agent-working-implementer-u24-2` resolves the instance.
- AC2: `generate_agents --check` reports no drift.
- AC3: the card stays within the 456-token budget, including after C3b's Rule A card text lands (estimate 454 composed on the C3b head d4282631e with max_sessions 2; 453 on this branch).
- AC4: tests/tools/test_session_u24_twins.py, test_session_host_lead.py, test_session_platform_domain.py pass.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC; TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS (C2, the work for instance 2); TCK-20261222-SEAT-COMMS-HOST-RUN-RULE-PER-HOST (C3b, also edits this card).

## Related Docs
docs/guidelines/session_roles/ (generated cards).

## Related Stored Artifacts
None.

## Related Code Areas
registries/session_roles.yaml; tools/sessions/cards/.

## Assumptions / Open Questions
Whichever of this and C3b merges second regenerates the card on the merged tree (`generate_agents --check` in CI catches drift); the composed card then measures 454 of 456.

## Durable state, lifecycle and clocks
None: a registry value, no runtime state.

## Problem
The roster lets one agent-working implementer run on u24, so C2 waits behind C3b and the refusal measure.

## Approach
Raise `max_sessions` to 2 and regenerate the cards; the launcher already resolves `<role>-N` instances.

## Revert Path
Set `max_sessions` back to 1 and regenerate the cards.

## Implementation Notes
Branch agent-working-roster-impl-u24-two-sessions off 588b845a1. Hotfix: no record_review.

## Test Summary
AC1: `launch.py agent-working-implementer-u24-2 --dry-run --allow-stale` resolves (cwd agent-working-u24; -3 is refused, max 2). AC2: `generate_agents --check` 0 drift. AC3: composed card 453 here, 454 on the C3b head with max_sessions 2 (budget 456). AC4: 45 passed (the three session test files, run locally 2026-12-22; they import no src).

## Files Changed
- registries/session_roles.yaml
- tools/sessions/cards/session-agent-working-implementer-u24.md
- agent-working/tickets/done/TCK-20261222-AGENT-WORKING-IMPLEMENTER-U24-TWO-SESSIONS.md

## Completion Summary
max_sessions 1 -> 2 for agent-working-implementer-u24; card regenerated (453 tokens here, 454 once C3b lands).
