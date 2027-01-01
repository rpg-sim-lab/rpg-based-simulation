---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-TWO-SESSION-TOOLS-PASS-THE-TYPE-CHECK-AND-A-CHECK-KNOWS-THE-CREATURE-CARDS
phase: done
date: 2027-01-01
tags: [ai, governance]
---

# TCK-20270101-TWO-SESSION-TOOLS-PASS-THE-TYPE-CHECK-AND-A-CHECK-KNOWS-THE-CREATURE-CARDS

## Title
Two session tools pass the type check and a check knows the creature cards

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Leftovers of the last checks: 20 type findings in two session tools, and a static check that still named a field the game no longer has.

## Scope
Types in `seat_notes.py` and `session_start_hook.py`; one name in the list of fields the architecture check watches; the row on Bond Synergy in the combat guide for agents.

## Out of Scope
Type findings in other tools.

## Acceptance Criteria
1. The type check reports nothing for the two session tools.
2. A direct change of a creature's `cards` store is reported by the architecture check.
3. The combat guide says who counts as an ally for Bond Synergy.

## Related Tickets
TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS, TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/seat_notes.py, tools/sessions/session_start_hook.py, tools/gate_checks/architecture_reviewer_static.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/gate_checks/architecture_reviewer_static.py:91` listed `trust_history`, which the creature cards replaced, so a direct change of the new store was not reported. The type findings were missing annotations; none was a wrong result.

## Approach
A role that cannot be found now ends both tools early, which is what their callers already expect; before, it ended in an exception. The check lists `cards` instead of the removed name.

## Revert Path
Revert the commits.

## Implementation Notes
A start with no named source is recorded exactly as before.

## Test Summary
The files in tests/tools that name the changed modules: 846 passed. Type check of both tools: no finding.

## Files Changed
tools/sessions/seat_notes.py, session_start_hook.py; tools/gate_checks/architecture_reviewer_static.py; .claude/skills/combat-mechanics/SKILL.md and its copy under .agents; tests/tools/test_architecture_reviewer_static.py

## Completion Summary
Two session tools are clean under the type check, and the architecture check watches the creature cards.
