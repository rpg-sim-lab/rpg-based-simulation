---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-SLOW-DEATH-BY-A-BLOW-TEST-ASKS-FOR-ANY-DEATH-BY-A-BLOW
phase: open
date: 2027-01-01
tags: [testing]
---

# TCK-20270101-THE-SLOW-DEATH-BY-A-BLOW-TEST-ASKS-FOR-ANY-DEATH-BY-A-BLOW

## Title
The slow test of deaths by a blow asks for any such death, not for a "defeat"

## Status
INPROGRESS

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Source: rpg-planner, 2027-01-01, split from TCK-20261229-NO-BLOW-ENDS-IN-A-DEFEAT-ANY-MORE. Status: open.

`test_defeat_deaths_are_recorded_in_unscripted_corpus_play` plays a world until the first blow that ends in DEFEAT. Since #1494 no blow does, so it plays all five seeds and fails. The law it holds is still wanted.

## Scope
1. In a played world every death by a blow is a recorded death: reason, killer and tick are set, and the body is neither alive nor active. The test meets at least one within its limit. The name and text of the test do not say DEFEAT.
2. As today no body is left at no health, active and without a record.
3. Take the test's row out of `tools/test_architecture/slow_known_reds.yaml`.

## Out of Scope
Any change in `src/`: the unused choice of a blow that does not kill stays with TCK-20261229-NO-BLOW-ENDS-IN-A-DEFEAT-ANY-MORE (rpg-planner).

## Acceptance Criteria
- [ ] The test passes within the normal time limit on main.
- [ ] It fails when the reason of one death is taken away.
- [ ] Its limit leaves room for a blow that lands some ticks after it starts (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING).

## Related Tickets
- TCK-20261229-NO-BLOW-ENDS-IN-A-DEFEAT-ANY-MORE
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20270101-THE-SLOW-DEATH-BY-A-BLOW-TEST-ASKS-FOR-ANY-DEATH-BY-A-BLOW/plan.md

## Related Code Areas
`tests/mechanic_scenarios/test_entity_death_authority_boundary.py`

## Assumptions / Open Questions
None.

## Problem
A slow test waits for an outcome that the game no longer has.

## Approach
Ask the same of every death by a blow, in the same pinned world.

## Durable state, lifecycle and clocks
N/A: a test.

## Revert Path
Revert the commit.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None.

## Completion Summary
Not started.
