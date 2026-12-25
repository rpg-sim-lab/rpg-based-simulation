---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261126-A-MATERIALIZED-NEED-INTENTION-TAKES-THE-SWITCH-LIKE-A-LIVE-NEED-TEST-AND-LEDGER-LINE
phase: done
date: 2026-11-26
tags: [cognition, testing]
---

# TCK-20261126-A-MATERIALIZED-NEED-INTENTION-TAKES-THE-SWITCH-LIKE-A-LIVE-NEED-TEST-AND-LEDGER-LINE

## Title
A materialized hunger/fatigue intention at onset takes the project switch like a live need candidate: pin it with a unit row, and cite STRAT-359 in STRAT-186/187.

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-26 from rpg-designer's K3 ruling (drafts/rpg-designer-k3-strat185-187-ruling.md sha256 ff02a9df). The ruling's required parts landed with K3 in #1016: the ch04 Materialization line and the guard comment. These are its two optional, non-blocking parts. No behaviour change.

## Scope
- Add a unit row: a materialized HUNGER committed intention at escalation onset, with no present threat, takes the switch from a locked town_return, exactly as a live HUNGER candidate does.
- Append to the evidence of STRAT-186 and STRAT-187 in docs/parity_ledger/strategic_cognition.yaml: "Exception for an escalated hunger/fatigue winner with no present threat: STRAT-359 / 2.228."

## Out of Scope
- Any change to project_switch_rules.py.

## Acceptance Criteria
- The new unit row passes on main.
- The ledger lines are added; the parity tests stay green.

## Related Tickets
- TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH (K3, #1016)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (Materialization paragraph), divergence 2.228

## Related Stored Artifacts
- None.

## Related Code Areas
- src/systems/strategic_systems/project_switch_rules.py, intelligence.py:113 (_COMMITTED_INTENTION_ELIGIBLE_KINDS)

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- None.

## Implementation Notes
- Not started.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
PR #1016 added the unit test (`tests/unit/strategic/test_escalated_need_takes_the_project_switch.py:143`) and the exception line on STRAT-186 and STRAT-187 (`docs/parity_ledger/strategic_cognition.yaml:2097`).

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261126-A-MATERIALIZED-NEED-INTENTION-TAKES-THE-SWITCH-LIKE-A-LIVE-NEED-TEST-AND-LEDGER-LINE: close, done
```
