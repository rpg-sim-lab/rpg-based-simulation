---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-SLOW-DEATH-BY-A-BLOW-TEST-ASKS-FOR-ANY-DEATH-BY-A-BLOW
phase: done
date: 2027-01-01
tags: [testing]
---

# TCK-20270101-THE-SLOW-DEATH-BY-A-BLOW-TEST-ASKS-FOR-ANY-DEATH-BY-A-BLOW

## Title
The slow test of deaths by a blow asks for any such death, not for a "defeat"

## Status
DONE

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
- [x] The test passes within the normal time limit on main.
- [x] It fails when the reason of one death is taken away.
- [x] Its limit leaves room for a blow that lands some ticks after it starts (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING).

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
- A death by a blow is found from health and the last hit alone: the body lived before the tick, has no health after it, and the hit of that tick took at least what it had. So a death without a record is found too.
- The record is then checked: reason, typed cause, tick, killer among the attackers, neither alive nor active.
- A quick test spoils the record of the staged kill in five ways, one of them the missing reason; each is found.
- The long history of window sizes above the seeds is gone; the comment says how the seeds are used and when the first death came.
- With it, the docstring of `tests/api/test_all_routes_require_auth.py` no longer describes the route walk that #1530 replaced.

## Test Summary
- Trial run q1453 on f54a83e6e1 (with a probe line, since removed): the first death by a blow is in seed 44 at tick 97, its record without a fault.
- Final check q1457 on a44dd356cc, both tickets together: 342 passed, mypy clean on the two test files.

## Files Changed
- `tests/mechanic_scenarios/test_entity_death_authority_boundary.py`
- `tools/test_architecture/slow_known_reds.yaml`
- `tests/api/test_all_routes_require_auth.py` (docstring)

## Completion Summary
Every death by a blow in the played world must carry its reason, typed cause, tick and killer, and the body is neither alive nor active. The death is found from health and hits, not from the record, so a missing record is caught. The first one comes at tick 97 of 400, which leaves room for a blow that lands later.

Known limit: a seed's run stops at its first tick with such a death, so a passing run checks few deaths (one today).
