---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
artifact_type: plan
tags: []
---

# Plan, Step A (reading only; nothing run, no src or test change yet)

Status per invariant and the evidence are in `investigation.md`; cases are in `test_plan.md`.

## What is left of the ticket
- The 11-22 symptom (REGROUP/RETREAT flip) is very likely fixed by #1151 (`holds_move` stops the town REGROUP overwriting a held flight). By reading only.
- Still not done: a RESOLVED objective still steers (`tactical_objective.py::pursue_objective` never reads `obj.status`; checked), and A7 (a need walk reads no threat; both strict xfails).
- Cannot tell without running: A2, A3 and A6 within one decision, A5 on a predation pair.

## Order
0. **Measure first, no src change.** Write the A1-A6 mechanic scenarios from `test_plan.md` and run them, with the two strict xfails, on current main. Needs one small slot. Only what fails gets a fix.
1. **RESOLVED gives no direction.** `pursue_objective` gives no step for a RESOLVED objective, and the two "objective owns the direction" branches in `intelligence.py` read the status too. No completion change, so the pinned lodging behaviour (#823, divergence 2.155) stands.
   Condition: show who re-activates the fatigue objective when a lodger leaves unrested. If nothing does, a status check alone freezes that body, and the fix must add the re-activation in the same change. One case tests exactly this.
2. **Flight gap at leg end.** Only if step 0 shows it: the leg ends on arrival and the town walk can write REGROUP before the next decision.
3. **A7: split into its own ticket.** It needs threat to enter destination or route weighing: a shared mechanism, so a design-fit review and its own measurement. No per-case condition (#1093 7651336050). The two xfails move to that ticket.

## Scope guard
Step A does not edit `tactical_flight_guard.py`, so it does not collide with the fight-back weighing. No kind-specific logic. Any constant goes in data.
If a flight-hold record turns out to be needed, it is typed and doubles as the fight-back ticket's meaning of "fleeing"; that goes to architecture-reviewer before code.

## Docs, parity, hashes
Behaviour change: hash change disclosed; ch04 and AGENCY-07 evidence lines, a Bug Fix divergence, parity (also the two broken `test_path` entries, STRAT-280 and COMB-351).
Acceptance criterion 2 (re-trace R6/R7) keeps its own slot. Changed existing test expectations are an owner ask.

## Questions for rpg-planner / rpg-designer
1. Lodging: RESOLVED only loses its direction (proposed), or the fatigue project completes (changes pinned expectations)?
2. A7 "present threat" against LAW P (a need yields only to an acting hostile): which holds for a still, adjacent predator?
3. A3: does KEEP_DISTANCE continue a flight? A still pursuer stops being THREATENING after more than 10 ticks.
4. A1: is "no RETREAT" judged by movement mode or by flight reason? KEEP_DISTANCE uses RETREAT mode.
5. Split A7 into its own ticket (proposed)?

## Acceptance criteria map
AC1 steps 0-2 (A1-A6) and the split ticket (A7). AC2 re-trace, own slot. AC3 docs section above. AC4 owner ask if any expectation changes.
