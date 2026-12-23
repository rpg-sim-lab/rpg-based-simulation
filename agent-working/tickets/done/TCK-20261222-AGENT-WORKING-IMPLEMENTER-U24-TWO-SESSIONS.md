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
agent-working-implementer-u24 and testing-implementer may run two sessions each (seat-comms C2; testing P7)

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
files 4; src 0; layers 1

## Request Summary
Source: lead-planner-u24's request of 2026-12-22 to agent-working-planner-u24; status: done by agent-working-planner-u24. The seat-comms epic (TCK-20261219-SEAT-COMMUNICATION-EPIC) has C3b closing on the one implementer while C2 (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS) has a reviewed plan and waits. A second instance `agent-working-implementer-u24-2` takes C2; the owner launches it after this merges. Folded in 2026-12-22 at lead-planner-u24's request: testing-implementer 1 -> 2, for owner decision #1093 7935280116 item 2 (P7 TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST needs a second testing seat; new seats list there).

## Scope
1. `registries/session_roles.yaml`: `agent-working-implementer-u24` placement `max_sessions` 1 -> 2.
2. `registries/session_roles.yaml`: `testing-implementer` placement `max_sessions` 1 -> 2.
3. Regenerated cards `tools/sessions/cards/session-agent-working-implementer-u24.md` and `session-testing-implementer.md` (`python3 -m tools.sessions.generate_agents`): each handover line gains "(instance N: same path, `-N` before `.md`)".

## Out of Scope
Launching the second instance (owner). Any change to the implementer's authority or dispatch list. Each instance 2 keeps the role's rule "sole writer to your worktree": it works only in its own ticket worktree, never in its role's shared worktree (`agent-working-u24`, `testing`), which instance 1 holds.

## Acceptance Criteria
- AC1: `launch.py --dry-run` resolves `agent-working-implementer-u24-2` and `testing-implementer-2`.
- AC2: `generate_agents --check` reports no drift.
- AC3: both cards stay within the 456-token budget, including after C3b's Rule A card text lands (estimate 454 composed on the C3b head d4282631e with max_sessions 2; 453 on this branch; testing-implementer 399 here, 400 with C3b).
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
The roster lets one agent-working implementer run on u24, so C2 waits behind C3b and the refusal measure; and one testing implementer, so the unheld P7 has no seat.

## Approach
Raise `max_sessions` to 2 and regenerate the cards; the launcher already resolves `<role>-N` instances.

## Revert Path
Set `max_sessions` back to 1 and regenerate the cards.

## Implementation Notes
Branch agent-working-roster-impl-u24-two-sessions off 588b845a1. Hotfix: no record_review.

## Test Summary
AC1: `launch.py <instance> --dry-run --allow-stale` resolves agent-working-implementer-u24-2 (cwd agent-working-u24; -3 refused) and testing-implementer-2. AC2: `generate_agents --check` 0 drift. AC3: composed cards 453/399 here, 454/400 on the C3b head with both bumps (budget 456). AC4: 45 passed (the three session test files), then after the testing fold 285 + 146 passed (those three plus every tests/tools file naming testing-implementer or max_sessions: test_session_guard, resolve_and_hook, record_seat, launch, roster, rpg_ubuntu_twins, test_prune_merged_worktrees); run locally 2026-12-22, they import no src.

## Files Changed
- registries/session_roles.yaml
- tools/sessions/cards/session-agent-working-implementer-u24.md
- tools/sessions/cards/session-testing-implementer.md
- agent-working/tickets/done/TCK-20261222-AGENT-WORKING-IMPLEMENTER-U24-TWO-SESSIONS.md

## Completion Summary
max_sessions 1 -> 2 for agent-working-implementer-u24 and testing-implementer; cards regenerated (453 and 399 tokens here, 454 and 400 once C3b lands; budget 456).
