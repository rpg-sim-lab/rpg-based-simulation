---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-EVERY-BUILDING-DOMAIN-HAS-ITS-WORKER-SETUP
phase: done
date: 2027-01-02
tags: [ai, governance]
---

# TCK-20270102-EVERY-BUILDING-DOMAIN-HAS-ITS-WORKER-SETUP

## Title
A new building domain can't be added without its background worker setup

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 3; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8304998840, both hosts; brief by agent-working-designer-u24.

## Scope
1. A test on the real registries: each staffed planner outside the lead domain has the grant, an implementer role that accepts its dispatch and that role's settings file; a lead has no grant.
2. One clause in the rule row and one sentence in the guide.
3. The row on deliveries names the two new planners (rpg-private#2 8304511998).

## Out of Scope
Any change to a grant, a limit or a merge check.

## Acceptance Criteria
1. The test passes for all 15 planners of today.
2. It names the planner and the missing part when the grant, the role or the settings file is missing, and when a lead has the grant.

## Related Tickets
TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS

## Related Docs
docs/guides/delivery_process.md, docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_session_roster.py, docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The viewer domain got its planner first and its worker setup in a later change; nothing stopped that.

## Approach
A test beside the other roster tests, so CI shows the gap in the change that adds the domain.

## Revert Path
Revert the commit.

## Implementation Notes
Stricter than the brief in one point: the implementer role must accept dispatch from that planner, so a domain on two hosts needs the setup on both.

## Test Summary
On u24: the files in tests/tools that name a changed page pass without the slow tests, test_session_roster.py included. Not run here: test_record_hand_orchestrated_closure.py (stopped at the 1 GB limit of the light test lane) and test_retrieval_baseline_metrics.py (needs more memory); CI covers both. Role validator: 0 findings. Role cards: 0 drift. Code health ratchet: OK.

## Files Changed
tests/tools/test_session_roster.py, docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Completion Summary
All present domains have the setup, and CI fails for a new one that lacks it.
