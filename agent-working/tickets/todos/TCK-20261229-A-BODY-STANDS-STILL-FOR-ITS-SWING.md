---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING

## Title
A body that strikes, shoots or casts stands still for its swing

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 50-100; layers 3

## Request Summary
Owner decision #1093 8178674240: after a blow the attacker stands still for its swing, first value 4 ticks at agility 5, inside the about 11 ticks between two blows; in data. The hit lands at once, the standing follows, so a fight on the spot does not change. A runner gains a little ground with every blow it takes.

## Scope
1. A blow, a shot or a direct spell keeps the striker's next step waiting until the swing is over, counted from the tick of the blow. The bar fills meanwhile as today.
2. The common swing time is one number in data; a skill's row may name its own.
3. A striker standing in its swing is not taken for a body that walks.
4. Bible chapter 2, divergence, a scene with two kinds and a control.

## Out of Scope
- The swing shortened by agility: comes with the bar's quickness in TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE.
- Other actions waiting for the swing: the common action record starts an action only when the walking clock is free (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).
- Area spells: the first one lands on its chosen place at the END of its cast time, on the action record.
- Placing points at a level-up stays instant.

## Acceptance Criteria
- [ ] Real kernel, two kinds: after a blow the striker takes no step for its swing and then goes on; with the swing at 0 in data it steps on the next tick.
- [ ] Two bodies that stand and fight strike on the same ticks as before.
- [ ] A blow in the middle of a longer step does not shorten that step.
- [ ] A striker can be hit, thinks, and may choose to flee during its swing; the flight starts when the swing is over.
- [ ] A skill with its own swing uses it.

## Related Tickets
- TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP and TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (both first)
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (its guess of blows on the way uses the longer gap)

## Related Docs
docs/mechanics/02_combat_laws.md; divergence number at build time

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING/

## Related Code Areas
src/engine/walking_clock.py, src/engine/combat.py, src/core/updates.py, src/core/navigation_component.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
No new field. The walking clock's next-step tick now means "the body's feet are free from this tick on", set by a step or by a blow; the later one counts.

## Problem
A pursuer strikes and steps in the same breath, so a body that walks away is hit as often as one that stands.

## Approach
The blow moves the walking clock's next step to the end of the swing.

## Revert Path
Swing 0 in data, or revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
