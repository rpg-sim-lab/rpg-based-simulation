---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE
phase: done
date: 2026-12-26
tags: []
---

# TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE

## Title
A suspended project is resumed without a margin over the current one

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 20-80; layers 2

## Request Summary
rpg-planner (2026-12-26): divergence 2.143 calls the direct resume existing behaviour, not endorsed.

## Scope
- Beside a live current project every resume contests it through the switch check, for every goal kind (rpg-designer: yes, 2026-12-27). Remove the special condition (`contest_suspended`) from the live-record route.

## Out of Scope
The switch check itself; the suspension lifetime.

## Acceptance Criteria
- Real kernel: a suspended record under the margin leaves the current project in place; one over it resumes.
- A paused goal meets exactly the lock rule a new goal meets (rpg-planner, 2026-12-27: STRAT-236, the lock does not hold a healthy body with no hostile near; no exception for resumes). So, for a hurt or threatened body, a locked current project is not displaced by the resume of a suspended one of another kind (the case of TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK: a guild join over a running, locked guild visit).
- A suspended project with no live current project beside it is still resumed at once.

## Related Tickets
TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK (same change; this ticket closes it)
TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Related Code Areas
src/ai/goals/live_record_route.py

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.
overlap scan: 2 hits, none a duplicate: TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED (a missing test of the same path) and TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP (at which step a plan resumes, not whether it should).

## Durable state, lifecycle and clocks
No new field. A project that loses its place to a resumed one is SUSPENDED with its clock, by the switch check's own writer; it was left ACTIVE without a clock.

## Problem
A winning goal with a suspended record resumes it at once, whatever the current project is worth; only a goal picked because a higher one was left out contests the current project.

## Approach
The suspended record becomes the candidate of the switch check, as the lost ACTIVE record beside it already is. Plan: agent-working/stored_artifacts/TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE/plan.md.

## Revert Path
Revert the PR.

## Implementation Notes
Ruling by rpg-planner with rpg-designer's yes, 2026-12-27. Built before TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES, which it blocks; divergence 2.322.
- A pressing need that was itself paused (hunger replaced by flight) returns by the need rule, without the margin.
- Work with its own clock is never lost to the 200 ticks of a suspension: a held quest already (`runs_own_clock`), a plan step later.
- The return from a detour stays as it is.
- Built: a paused record beside a live current project is the switch check's candidate (`_resumed_route`); `contest_suspended` and `passed_over` are gone. A resume that gives no record returns an empty update, so no duplicate project is made.
- Built: after a lost contest `current_goal_goes_on` takes the running goal's own next step, only when it continues the current record.
- Found: a lock counts as expired for a healthy body with no hostile near (STRAT-236), so it protects a running project only when the body is hurt or threatened.
- Events: a change of the current project shows as `StrategicProjectChanged` (cognition event mapper). The end `SUSPENSION_EXPIRED` shows in `commitment_abandoned`, which now carries `project_kind` and `ended_by` (not sent for a body under 20% health).
- Fixed after review: the goal pass no longer writes `ACTIVE` again a project that a won flight or strike suspended in the same tick (`behind_suspension`).

## Test Summary
- Kernel scene, human and wolf, two goals crossing by 4: changes of the current goal after the pause, one per kind before, none after. More rows: the paused goal far ahead is taken up; it is taken up when the running one ends.
- Passed: unit strategic, ai, quest, core, engine, tools; architecture; mechanic scenarios; type, health and import checks.
- Red: `test_bravery_quartile_combat_rate_2x` (integration scenarios): 1.35x where 1.5x is needed. With both new rules switched off in place it reads 1.41x, still red. Not changed: a known red on main's own limit (TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE).
- Not run: measurements (no form on this host).
- Survival, frontier_living_world, seeds 42 to 47, 3000 ticks, governor pinned, main 64421f78f against 4ac831eb9: deaths 160 -> 178 (up in each of the six), alive 213 -> 195, two-parent births 43 -> 43. Causes: fights 116 -> 126, defeat 11 -> 13, hazard 33 -> 39, no starvation. Small plant eaters 32 -> 42, most of it from wolves (2 -> 10) and spiders (9 -> 15); human on human 26 -> 27 (three on main died by "defeat", which the first count left out), all in fights: no killer ate from any corpse in the 600 ticks after; no new people pair. With paused retreats resumed outright: 177, so the retreat is not the cause. A paused urgent need that outbid the running goal just before death: 5 on main, 4 here. rpg-planner: a survival shift, disclosed, not a defect. Why hunters kill more is not shown.
- `test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range` (extra slow) is red here by chance: TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE.

## Files Changed
- `src/ai/goals/live_record_route.py`, `src/systems/strategic_systems/intelligence.py`, `src/systems/strategic_systems/goal_end.py`, `src/observability/shapers/agency.py`
- `tests/unit/strategic/test_project_lookup_live_record_first.py`, `tests/unit/quest/test_quest_pursuit.py`, `tests/mechanic_scenarios/test_a_paused_goal_returns_only_over_the_margin.py`, `tests/unit/observability/test_event_shapers_agency.py`
- `docs/guidelines/intentional_divergences.md` (2.322), `docs/mechanics/04_strategic_cognition.md`, `docs/simulation_quality/event_type_coverage.md`

## Completion Summary
A paused goal comes back beside a running one only through the switch check (margin, need rule, lock), for every goal kind. A running goal that keeps its place after a lost contest does its next step in the same tick. A goal paused by a won flight or strike is not made active again in that tick. Known limits are in the design-fit reply.
