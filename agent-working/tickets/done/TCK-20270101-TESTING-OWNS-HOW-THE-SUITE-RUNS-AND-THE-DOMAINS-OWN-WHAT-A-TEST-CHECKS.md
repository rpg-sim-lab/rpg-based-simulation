---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-TESTING-OWNS-HOW-THE-SUITE-RUNS-AND-THE-DOMAINS-OWN-WHAT-A-TEST-CHECKS
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-TESTING-OWNS-HOW-THE-SUITE-RUNS-AND-THE-DOMAINS-OWN-WHAT-A-TEST-CHECKS

## Title
Testing owns how the suite runs, and the domains own what a test checks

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
files 5; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8280745333, sent by lead-planner-u24 as a row for the rules page, with the routes to follow it.

## Scope
One row on the rules page that the rpg, testing and lead seats read, and the testing domain's paths in the role registry.

## Out of Scope
`simq-nightly.yml`, `rpg-stage.yml` and `tools/rpg_measure/` stay with rpg (assigned by earlier rulings); `paired-arms.yml` stays without an owner.

## Acceptance Criteria
1. The rule is in force on `rules_in_force_game.md` with its comment id.
2. Behaviour tests route to rpg-planner, as before.
3. `tests/conftest.py`, `docs/testing/**` and the nightly batch workflow route to testing-planner (`tests/conftest.py` together with rpg-planner).

## Related Tickets
None.

## Related Docs
agent-working/lead/rules_in_force_game.md

## Related Stored Artifacts
None.

## Related Code Areas
registries/session_roles.yaml, tools/sessions/cards/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`registries/session_roles.yaml:217` gave testing only the architecture and mutation suites: the shared test setup routed to rpg alone,
and the nightly batch workflow and the testing docs had no owner.

## Approach
`tests/**` already belongs to rpg, which fits the decision, so only the shared parts are added to testing.

## Revert Path
Revert the commit.

## Implementation Notes
The row is on the second rules page, which the rpg, testing and lead seats read, and not on the page of every seat.
Added the same evening: one sentence on gathering related tickets (rpg-private#2 8283263482), in the row of 8274372529 on `rules_in_force.md`.

## Test Summary
Every tools test file that names the roles, the cards or the rules page: 1026 passed. The registry validator: 0 findings. The rules page check: OK.

## Files Changed
agent-working/lead/rules_in_force_game.md, registries/session_roles.yaml, tools/sessions/cards/session-testing-designer.md,
tools/sessions/cards/session-testing-implementer.md, tools/sessions/cards/session-testing-planner.md

## Completion Summary
The decision is on the rules page, and the routes follow it.
