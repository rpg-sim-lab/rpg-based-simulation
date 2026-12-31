---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-NEITHER-ID-NOR-PLACE-DECIDES-A-CLOSE-FIGHT
phase: open
date: 2026-12-31
tags: []
---

# TCK-20261231-NEITHER-ID-NOR-PLACE-DECIDES-A-CLOSE-FIGHT

## Title
Neither a body's id nor its place decides a close fight

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
Trace: small. Rule: one pull request of its own, after the trace.

## Request Summary
In the first power score test (jobs q1337 and q1338), 1,233 seeds were fought from both places. The same body won 1,169 times. In the other 64 the winner changed with the place, and 60 of those wins went to the body on the right, which also had the higher id. The cause is not traced. If it is the id, bodies made later have a small edge in every nearly equal fight.

## Scope
1. Trace it: part place and id in the arena (`tools/rpg_measure/power_score`), then find what gives the edge.
2. The rule (rpg-designer, 2026-12-31): at an equal start neither id nor place gives a body its first blow sooner.

## Out of Scope
The weights of the power score: every pair was fought from both places. Any change of who wins between unequal bodies. The order of blows inside one tick: a kill stays final within the tick and more left over goes first; that an exactly equal leftover is parted by a seeded draw instead of the lower id belongs to the swing ticket.

## Acceptance Criteria
- Two equal bodies fought from both places and with both id orders over many seeds: neither place nor id wins clearly more than half.
- The same seed gives the same fight.

## Related Tickets
- TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS (found it)
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (orders the landings of one tick, with the seeded draw between equals)

## Related Docs
- `docs/mechanics/02_combat_laws.md`: "A Kill Is Final Within The Tick" (a body killed earlier in the pass takes no action in that tick) and "Order of blows in one tick" (more left over first, then the lower id). Neither is changed here.
- `docs/guidelines/intentional_divergences.md` 2.230, 2.231, 2.255

## Related Stored Artifacts
None yet.

## Related Code Areas
`blows_by_readiness`, the actions pass, the brain's turns by tick and id

## Assumptions / Open Questions
- Likely, not traced: the body with id 2 takes its first decision one tick before the body with id 1, strikes first and, with equal quickness, stays a blow ahead. Today's tie rule favours the lower id, so it does not explain the finding.

## Problem
See the summary.

## Approach
Filed only; no work before the changes of the plan.

## Revert Path
Not started.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None.

## Completion Summary
Not started.
