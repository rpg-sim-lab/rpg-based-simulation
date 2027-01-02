---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-A-GUARD-STANDS-WATCH-AND-THE-TOWN-PAYS
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-GUARD-STANDS-WATCH-AND-THE-TOWN-PAYS

## Title
Guarding is a job: a guard stands watch and the town council pays

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
A guard starts with exactly the coins it keeps back for a meal and a bed and has no income from guarding, so it can hardly buy or mend anything (read from code, nothing was run). Owner decision rpg-private#2 8298362702: guarding is a guard's job, and the town council pays for it from its treasury.

## Scope
The designer's page, points 1 to 5 (stored beside this ticket): a role's job may name its work as data; having the job is the reason to go; the watch is an ordinary shift; the treasury pays by one typed transfer; only bodies with the coin trait whose side holds the town.

## Out of Scope
Rounds on foot, night and day shifts, ranks, dismissal, choosing a workplace, other jobs.

## Acceptance Criteria
- Real kernel, default flags: a fed guard with 20 coins stands a watch and has more after it, the treasury less by the same amount; then with a worn sword and a smith in reach it mends.
- Controls: an empty treasury, no watch; a worker beside the tower, no watch; an attack during the watch, it answers and is paid for the part done.
- No code names the guard: another role with a `work` in its row does the same (test).
- Watch: coin of guards at the end of day 3, share of guards without the price of a bed, treasury left. Wrong if: a town's treasury is empty by day 3 where it was not before, or guards collapse more.

## Related Tickets
- TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR
- TCK-20270102-THE-HARVEST-AND-CRAFT-EVENTS-SAY-WHAT-AND-HOW-MANY (same delivery)

## Related Docs
- docs/mechanics/03_economic_laws.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-A-GUARD-STANDS-WATCH-AND-THE-TOWN-PAYS/plan.md (the designer's page; the building plan comes with the delivery)

## Related Code Areas
role rows, the work shift, the town treasury, the goals

## Assumptions / Open Questions
- Goes with the delivery "trade, quest and hall".
- The plan asks the design review: a new field in a shared row and one more payer of wages.
