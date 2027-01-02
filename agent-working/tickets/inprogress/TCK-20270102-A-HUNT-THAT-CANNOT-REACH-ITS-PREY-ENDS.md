---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS

## Title
A hunt that cannot reach its prey ends

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
A hunt is held as long as the hunter perceives its quarry. Nothing ends it when the quarry cannot be reached, or when the hunter no longer believes it can take it. Found by the finished-diff review of TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH (its design_fit_reply.md, second reading, S1 and S2, both run):
- Small game closed in by walls at 14 tiles: the wolf stood before it for about 1,490 of 1,500 ticks, to hunger 100. Main before that ticket did the same within ten tiles; the longer reach of a hunt widens it.
- A quarry that gained three companions at 8 tiles: the hunt was held all 200 ticks and the hunter stood.

## Scope
1. A hunt ends with its own reason when the hunter cannot reach its quarry, by the give-up record that already exists for walks (2.220); no second count. (The chase count of 2.361, named here first, never fills before walled-in prey: 3 of 10, run on main 662bb7303.) It also ends when the quarry is no longer prey the hunter would hunt and no other is in sight.
2. The body does not take the same quarry up again at once: it uses the memory of give-ups that TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE builds for places, or the reason why it cannot.
3. The hunger need then takes its next way, a search included.

## Out of Scope
How the walker goes round obstacles. Prey that is easier to catch.

## Acceptance Criteria
- Real kernel: a hungry hunter before walled-in prey leaves it and searches on; the control, the same prey with an opening, is hunted.
- Real kernel: prey that gains strong company is let go and the hunter does not stand.
- A hunter in a running fight does not let go.
- The limit line in ch04 "Hunting" that names this ticket is removed.

## Related Tickets
- TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
- TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE (same batch: what a body does after giving up)
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (same batch)

## Related Docs
- docs/mechanics/04_strategic_cognition.md, "Hunting"; docs/guidelines/intentional_divergences.md 2.361, 2.383

## Related Code Areas
- src/engine/tactical.py (the no-gain limit), src/systems/strategic_systems/entity_target_objective.py, src/ai/goals/opening_steps.py

## Assumptions / Open Questions
How often real worlds have such places is not known.

## Durable state, lifecycle and clocks
None expected beyond the give-up memory of the sister ticket.

## Problem
A hunt was held as long as the hunter perceived its quarry. A walk blocked by the quarry itself counted as waiting (`OCCUPIED`), so walled-in prey never gave a give-up, and prey that gained company kept the hunt.

## Approach
The chased body on its own spot no longer makes its place occupied, so the walk files a real give-up (2.220). The hunt and the fight goal leave a quarry closed by it. A hunt also ends when its quarry is perceived and no longer appraised as prey.

## Revert Path
Revert the two commits of this ticket. No saved field, no state-hash version, no new draw or number.

## Implementation Notes

### Decided
- `_place_occupied` leaves out the body the walk closes on and no other (`movement.py`, ruling point 1). Beside-bodies, inns, beds and doors count as before.
- `ProjectEnd.QUARRY_UNREACHABLE` and `ProjectEnd.QUARRY_NOT_PREY`, both ABANDONED.
- A running fight (a swing, the quarry in reach, or a hit either way within the engagement hold) holds the hunt. Other open prey holds it too; the next decision re-points it.
- Open prey means prey not standing where the body gave up (`closed_to_chase`). Given-up prey is no "other food way" in `hunger_ranked_body`, and the remembered-game step skips a place the chase walks gave up on.
- The fight goal asks the same give-up memory. With the movement change alone, a guard before a walled-in enemy had one stand of 203 ticks (17 before).
- "No longer prey" is judged only for a hungry hunter that perceives the quarry, on the ticks of `engagement_end_is_asked`, so no wide look on every tick (`no_longer_prey` in `huntable_prey.py`).

### Tried and failed
- A new module `src/ai/goals/chase.py` moved the mechanism registry's pinned unbound-file count (300 to 301). Its functions are in `present_threat.py`.
- Passing the chased id into `_oscillation_replan` from its call site raised `_resolve_move_ladder` over its complexity ceiling.
- The guard scene first compared the longest single stand. It now compares ticks in the fight and ticks standing in it. The longest single stand in the fight was 20 against 17 before.

### Left to do
- Docs (planner's): the ch04 "Hunting" limit line that names this ticket, and the mechanics and divergence text.
- No events for the new end reasons (plan step 6 was not in this run).

### Findings
- A hurt quarry with three companions is still prey to a healthy wolf: the company's +1 band and the quarry's wounded -1 cancel. Proof 6 runs on an unhurt quarry; the running-fight scene wears the hunter down too.
- Measurements were not run: the worker host has no form for them.
- The whole `tests/mechanic_scenarios` directory did not finish inside the background time limit; the named scenarios were run.

### Moved pins
None seen. No world pin was re-recorded.

### Changed old tests
- `tests/unit/strategic/test_project_end_record.py`: the pinned `ProjectEnd` set gains the two values. Rule: a hunt or fight ends when its quarry cannot be reached; a hunt ends when its quarry is no longer prey and no fight is running.

## Test Summary

## Files Changed
- src: `ai/goals/opening_steps.py`, `ai/goals/present_threat.py`, `ai/goals/scorers.py`, `core/navigation_purpose.py`, `core/strategic.py`, `engine/movement.py`, `engine/huntable_prey.py`, `systems/strategic_systems/entity_target_objective.py`
- tests: the three new hunt, guard and no-longer-prey scenarios, `unit/engine/test_the_chased_body_is_not_a_waiter_at_its_own_place.py`, `unit/strategic/test_project_end_record.py`

## Completion Summary
