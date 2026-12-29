---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP

## Title
There is no free blow: leaving a fight is an ordinary step

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 30; src 250-500; layers 4

## Request Summary
Owner decision #1093 8178325408: the free blow (an extra blow at an enemy that walks away, which needs no readiness and costs none) is removed for every creature. "if we remove the free blow, keep everything as normal combat, treat opponent run away as it moving to any tile (like kiting)". Only normal blows by the readiness bar remain.

## Scope
1. A step away from an adjacent enemy draws no blow, for every kind, mode and action style. The strike path, its flag on updates and its entry points are removed.
2. The two rules built on it go: the hold of a step into a felt killing swing (2.204), and "no chance to get away" because of such a swing (2.202).
3. "I got away from X" is remembered and recorded for any body whose flight ended well (alive, and X no longer on it or coming for it), once per flight; today only an evasive body's dodged free blow writes it.
4. Bible chapters 2 and 4, the combat and tactical contracts, world rules, glossary, mechanism registry, one divergence.

## Out of Scope
- The chance to get away reading paces: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN, right after the walking clock.
- A pause of the striker's own next step after a blow (not decided by the owner).
- The rule that a body beside its enemy leaves only by a decision (2.202's hold of the tile): it stays.

## Acceptance Criteria
- [ ] In the real kernel, a wolf and a second kind that leave an adjacent enemy lose no health by the step itself; on the old code the same scene shows the blow.
- [ ] A body that stays or is caught is still struck by normal blows at full readiness, and no faster than one blow per filled bar over a chase.
- [ ] Readiness never goes below zero and a blow with less than a full bar stays illegal for everybody.
- [ ] No code, flag or reason code of the free blow is left; the readiness bypass that the target choice needs keeps a name of its own.
- [ ] A flight that ended well writes one memory and one event about each body it fled; a body that was caught writes none.

## Related Tickets
- TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS (its defect disappears with the free blow; closes with this one)
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (lands after this)
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN

## Related Docs
- docs/mechanics/02_combat_laws.md, docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (2.202, 2.204; new 2.343)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP/

## Related Code Areas
src/engine/movement.py, src/engine/combat.py, src/engine/legality.py, src/engine/decision/decide.py, src/engine/tactical_hold.py, src/observability/

## Assumptions / Open Questions
None open. Until the paces ticket lands, a body one blow from death counts flight at its ordinary chance, less what each hit taken since it fled takes off.

## Durable state, lifecycle and clocks
None added. The flag on the combat update and the reason code are removed; neither is in the saved form.

## Problem
A step beside an enemy cost a blow that needed no readiness, so a pursuer struck far more often than in a fight, and several rules existed only to avoid it.

## Approach
Remove the strike and what was built on it; keep the memory and the event of a flight, tied to the flight itself.

## Revert Path
Revert the commit; no saved form changes.

## Implementation Notes

- The free blow, its update flag, its entry points and the felt-lethal hold are removed. `resolve_multi_attack` had no production caller left and is removed with them. The `felt_swing` module is gone.
- The readiness bypass of the legality check keeps one name of its own, `ignore_readiness`, for the two readers that need it.
- A flight that ended well is written by the brain (`decision/flight_end.py`, attached by a decorator so the brain method does not grow). Only a held FLEE counts as a flight. A new KEEP_AWAY counts as not naming, and the danger reading decides per body. A STRIKE naming the body means fighting again. The escape value is renamed `GOT_AWAY`.
- The movement phase writes neither the learning nor the escape record.
- The parity ledger is not edited (milestone rule). Four of its entries name deleted test files.

## Test Summary

Queued check q1144 on 488f8352eb (source and tests); see the run record. Registry and document checks on the last commit: 198 passed.

Tests dropped or retargeted because they state the free blow itself:

- felt-lethal step unit file: its subject, the held step, is gone; that the step is taken is covered by the movement tests.
- opportunity-hit sliding hp unit file: replaced by the mid-tick hits file, which keeps the helpers and the rules that stay.
- group-hit record unit file: there is no group blow (its felt-swing tests went with it).
- flight-weighs-free-swing unit file and kernel scene, and the engaged-subject stored-target scene: they state the withheld flight and held step.
- no-strike-on-sight file, "no chance to get away" row: states the free blow.
- combat matrix multi-kill, kill XP multi-attack and last-hit predicate tests: their entry points are gone.
- movement, spatial regression, combat-target-legality, direct-outcome, legality matrix, bracketing and death-cause tests: retargeted to "no blow by the step" or to the plain attack.
- event shaper tests: the opportunity trigger and caught-fleeing outcome are gone.

## Files Changed

Source: movement and its pipeline phase, combat, legality, the combat update model, decide and decision bids, enums, the new flight-end module, tactical, hit events and the combat shaper; comment edits elsewhere. Removed: felt swing. Tests and documents as in the branch diff.

## Completion Summary

Stepping away from an adjacent enemy is an ordinary step for every body; a flight that ends well is remembered once. Ledger and close are the planner's.
