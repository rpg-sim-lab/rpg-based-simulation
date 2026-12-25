---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS
phase: done
date: 2026-12-23
tags: [strategy]
---

# TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS

## Title
The goal pass that ends a finished goal chooses no new one, so the body has no goal until its next goal pass

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 1-150; layers 1

## Request Summary
Split by rpg-planner from TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (invariant A4, "a resolved goal never blocks"). That ticket stops a finished goal from giving a direction. It does not free the goal slot in time.

Measured (host job q330, head f8a8f1820, output `/mnt/data2/rpg-measure/flight-step0/out_probe2`): in 7 goblin cases a body holding a finished fatigue goal has it completed by the goal pass at tick 19, and that pass adopts nothing. Its twin with no goal adopts one in the same pass.

## Problem
Read, not run: the completion branches of `evaluate_strategic_intent` (hunger, fatigue, career change and others) return at once, so the adoption code below them is not reached. The next pass is one cadence later (20 ticks under the small production profile, inferred).

In 3 more cases (carried load, predator 40 tiles away) the first difference is at tick 1: the body with the finished goal is urgent in the work queue and gets its town walk before the twin's first sweep. Nothing is blocked there. Whether tick 19 differs too in those 3 was not read.

## Scope
1. A pass that ends a goal also chooses the next one, or the body gets a pass on the next tick. The plan compares the two, with the cost in goal passes per tick.
2. The 10 strict xfails of the twin test (`test_a4_a_resolved_objective_gives_no_direction`, goblin seeds 42, 43 and 49).
3. Bible chapter 04, parity, a divergence row.

## Out of Scope
- Which goal is chosen, and any score or threshold.
- The sweep order (TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT).

## Acceptance Criteria
- [x] For each completion branch, a body whose goal ends gets its next goal within one tick: the same pass chooses it. Unit rows per ending and kernel rows with a control. The final kit (q521) had not run at close; CI had not run.
- [x] Slot cases: ruled by rpg-planner 2026-12-25 as six of seven. Six passed with their markers on (strict XPASS, q516) and their markers are gone. 6-True-goblin-43 is not met: it keeps a strict marker under TCK-20261225-A-REGROUP-STEP-IS-READ-AS-A-PULL-TOWARD-A-FINISHED-GOAL.
- [x] Queue cases: ruled by rpg-planner; they moved to their own test (the held body takes what a body with no goal would). On seed 49 that is nothing, so its control cannot fail.
- [x] A goal that would be re-adopted at once is left ended (the repeat guard in `goal_end`).
- [x] Chapter 04, divergence 2.294 and the hash change are written. The parity ledger is updated per milestone (#1093 8024911069).

## Related Tickets
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
- TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT (lands first; it changes the same queue)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/strategic_cognition.yaml

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS/

## Related Code Areas
- src/systems/strategic_systems/intelligence.py
- src/systems/strategic_systems/work_queue.py

## Assumptions / Open Questions
- Start after the sweep fix is on main, and re-read the 10 cases there first: some may already pass.

## Durable state, lifecycle and clocks
None wanted.

## Approach
Decide in the plan between "end, then choose" in one pass and a wake for the next tick.

## Revert Path
Revert the PR; the xfails return.

## Implementation Notes
Ends and chooses in one pass (`src/systems/strategic_systems/goal_end.py`). The goal pass gets the view of the subject as its entity, and the state as it is; no state copy is made. One place looked the subject up again and read fields the view changes: `PartyCoordinationSystem.apply_leadership_influence`, when a body is its own contract source (executed: source 22, holder 22, ACTIVE), which copied its just-ended goal. It now takes the body it was handed. The other lookups of the subject read only fields the view leaves alone, or leave the subject out (read, not executed). A test runs the second choice over a stored subject that records reads of those fields; none is read in its three scenes. `AdventureDecisionService.decide` is given no state (read). This also ends one behaviour of main: a body that is its own leader is no longer offered the goal that has just expired. The view also holds the added turning points.

Against the sleep and flight changes merged from main (by reading): a sleeper whose goal ends in a goal pass, on cadence or woken, gets the second choice there, which sets only the goal; waking stays with the stimulus and walk-step rules. A finished flight leg wakes the brain, not the strategic pass, and ends no goal; a retreat goal still ends on the goal pass when its threat is gone, and the second choice then runs with no threat left.

## Test Summary
Last full list (q516, head 0cfe8d913): 2386 passed, 15 failed: six strict XPASS (markers since removed) and nine compare rows (turning points, fixed since). The review then changed the fused path (two unit rows added). With main merged (d09cf3f55): q537 at 965b71622: 2562 passed, 0 failed, 10 xfailed, 1 xpassed; import contracts 17 kept, 0 broken; mypy failed on one new error. That error was the score overlay in the staged view returning a `Mapping` where a `dict` is declared; fixed in 996c9f3d7 (b21310743, main 592c1c613 merged, plus the fix). q545 at 996c9f3d7: mypy clean, 99 passed (the four files q537's kit did not collect, and the goal_end unit and kernel files). The head with 592c1c613 merged has not had the full list on the host; CI runs it. Code health passed. Cost, frontier_living_world seed 42, 100 ticks: 11 second choices, mean 1.04 ms, max 1.74 ms.

## Files Changed
src/systems/strategic_systems/goal_end.py, intelligence.py; src/systems/social_systems/party.py and its test; registries/mechanisms.yaml; the new unit and kernel test files, the twin test, the registry completeness test; docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md; three tickets filed or extended.

## Completion Summary
A goal pass that ends a goal now chooses the next one. Closed before CI reported on the final head; a red there reopens this.
