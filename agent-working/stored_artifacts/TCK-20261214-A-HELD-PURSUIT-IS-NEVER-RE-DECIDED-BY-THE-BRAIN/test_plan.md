---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN
phase: open
date: 2026-12-15
tags: [combat, cognition]
artifact_type: test_plan
---

# Test plan

1. Two bodies at (1,1) offset, held mutual pursuit: a hit within cadence + 2 ticks of the first wake. Lane B's repro patch is the base.
2. Mutant: release removed, the pair does not hit in that bound. Mutant: hold rule removed, same.
3. Four-body cycle built from a real q28 dump: at least one hit within the bound.
4. Non-mutual chase of a fleeing quarry: no hold.
5. Both wake the same tick: exactly one holds (priority, then id).
6. Reach predicate: melee, ranged, weather factor; wake, completion and legality agree.
7. Cadence read from the data file.
8. urban_political s42 200t pair spy on the head: diagonal streak of 14-18, 16-20, 16-18 within cadence + 1; hits per pair.
9. `@slow` tests of every touched domain (at least `tests/mechanic_scenarios`), including the red defeat corpus test; report its result.
10. SimQ sample vs main and vs ec0e9bdd3 with the contract counts in the ticket.
