---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
phase: open
date: 2026-12-14
tags: [strategy, cognition]
---

# TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH

## Title
A hungry hunter searches for prey beyond its 10-tile hunt reach instead of giving up the hunt when no prey is within HUNT_RADIUS

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 60-200; layers 2

## Request Summary
Owner #1093 7692078798 (2026-12-14, with the #1127 merge yes): file a ticket so that hungry hunters search for prey beyond the 10-tile reach. The owner wants strategy over a fixed reach, because hunting is core combat and levelling. Work it after M1, together with the cognition work.

#1127 (TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE) found why combat vanishes. A hunt starts only when prey is perceived within HUNT_RADIUS = 10.0 (src/ai/goals/opening_steps.py:108, read in _hunt_step at :137-140). When nothing is in that reach, the hungry meat-eater does not hunt at all. The Mechanics Bible ch02 now carries a limits line on this reach.

## Scope
1. Investigation: for a hungry hunter with no prey within 10 tiles, what the brain does today (which goal wins, and how long until prey comes within reach or the subject starves). Use the counts from the #1127 captures if they answer this; any new run is a queue ask.
2. Design (through rpg-designer): a search behaviour chosen by the brain, not a reflex. For example, move toward remembered or likely prey ground (knowledge and leads, vague until evidence narrows them, per the Uncertainty Rule), or widen the search over time as hunger rises (SURV-07). The search must be a goal or strategy the brain picks and can drop, per owner #1045 7548260204 (every action comes from the brain).
3. Implement the ruled design in the strategy/goal layer. Durable search state (for example, an area already searched) needs a typed model.
4. Bible ch02/ch04 and parity updates, a divergence entry, and a paired run plus a SimQ anchor re-measure, since a behaviour change moves the pillars.

## Out of Scope
- Changing HUNT_RADIUS itself as a quick fix. The owner asked for strategy, not a larger fixed reach (owner #1045 7505730069: never case-specific quick fixes).
- The REJECTED-engage pairs (TCK-20261214-TOWN-AND-BEAST-PACK-...-REJECTED) and the bound on town-service reach (TCK-20261029-HUNGER-SIDE-WAYS-HAVE-NO-DISTANCE-BOUND).
- Balance tuning (balance never blocks).

## Acceptance Criteria
- A hungry meat-eater with prey only beyond 10 tiles chooses a search and either finds prey or drops the search for a better option. A deterministic test covers both outcomes.
- The search is chosen by the brain, not a fixed rule (the test covers a case where a stronger need wins over it).
- Kinds are treated equally: no split into person and non-person (owner #715 7074277591).
- The paired run and SimQ anchor sample are reported. A works/doesn't-work signal and a revert path are named.

## Related Tickets
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE (#1127, the source finding)
- TCK-20261029-HUNGER-SIDE-WAYS-HAVE-NO-DISTANCE-BOUND (the reach rules for other ways of eating)
- TCK-20261020-PARKED-HUNGER-SAFE-ROUTE-STEP-AFTER-V1
- overlap scan: 1 hit, none duplicate (TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT covers what happens after a kill; this ticket covers finding prey before one)

## Related Docs
- docs/mechanics/02_combat_laws.md (the limits line from #1127)
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/life-body/survival-needs.md (SURV-06, SURV-07)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE/

## Related Code Areas
- src/ai/goals/opening_steps.py (HUNT_RADIUS, _hunt_step)
- src/ai/goals/scorers.py
- src/strategy/, src/cognition/

## Assumptions / Open Questions
- Sequenced after M1, with the cognition milestone. The design is the owner's and rpg-designer's call.
- Whether the search reads the subject's knowledge (where prey was seen) or explores outward is a design question.

## Durable state, lifecycle and clocks
To be decided by the design. Any search memory needs a typed model, a lifecycle (when it ends) and inspection visibility.

## Problem
A hungry hunter hunts only prey that is already within 10 tiles, so in sparse worlds it never hunts and combat vanishes.

## Approach
A brain-chosen search goal that takes the hunter toward prey beyond the fixed reach. It is designed with the cognition work.

## Revert Path
One feature commit (or a flag), reverted on its own.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
