---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF
phase: done
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Title
A body can set out for a place it knows or has heard of

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 11; src M; layers 2

## Request Summary
Slice 4, second PR: no goal takes a body to a place just to be there. Seeing the world, finding new land and reaching prey out of sight all need this one step. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. One step with a target from the body's own memory or leads, never the true map.
2. It ends on arrival, when the way is closed, or when the place is seen gone.
3. The same step serves every kind; who uses it is data.

Added by rpg-planner, 2026-12-26 (owner #1093 8086210617: actions before ambitions). This is the shared errand step every new way uses, so it comes first:
4. Shape: walk to a place the body knows, do one act there (the act is named by the goal), end with a typed result (done, refused, gone, way closed), then leave that target alone for a day (number in data). The walk of the own-land rounds is the pattern; own land moves onto this step if that is a small change, else the plan says why not.
5. The first user is in this ticket: a curiosity scorer (drive x how little is new nearby) with the option "visit": a known place it has not been to, or not for some days; nearer and less feared is better; a short look around refreshes what it knows. Searching and asking for news are later options of the same scorer.
6. A brief design review of the plan before code; the later ways do not repeat it.

## Out of Scope
Plans and ambitions (slices 5 and 6). Learning places from others (C4). Searching for an unknown building.

## Acceptance Criteria
- [x] Real kernel, two kinds: a body that knows a far place and is asked for it by a goal arrives; a body that does not know it never sets out; a remembered place that is gone ends the step. (Scene file, merchant, village worker and wolf.)
- [x] A second, different case is added by a data row only, with no code change. (A `visit_node` option row, a copy of the shipped row with node places; the scene injects it by patching the loaded settings, not by editing the yaml.)

Narrower than the Scope text:
- Scope 1: known places only; places only heard of (leads) are not read until C4 (planner ruling Q2).
- Scope 2: the way-closed end is tested at unit level only; no kernel scene.
- Scope 4: own-land rounds were not moved onto the step; plan.md says why.
- Scope 5: only the "visit" option ships (building places); searching and asking for news are later.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF/

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
It lands with or just before own land, its first real user; then the default aim of slice 5, later the walk to a body that asked for help.

## Durable state, lifecycle and clocks
One new optional field, `ObjectiveState.errand_act` (which act the walk is for); it lives and ends with its project record. The place record exists. The day's rest is read from ended project records.

## Problem
Aims beyond the body's sight have no act that serves them.

## Approach
It is a step, not a wish: it has no score of its own, ever (rpg-designer, 2026-12-25). The goal or plan that asks for it brings the bid. It reads places through the existing reader.
An errand is an ordinary project with one walk objective that names a place and an act. One call in the strategic pass ends it; an ended record rests the place. `CURIOSITY` (visit a building, look) is the first user. Left out: places only heard of, any act but look, drive rows for more bodies.

## Revert Path
Revert the merge commit.

## Implementation Notes
`src/strategy/errand.py` (`errand_end`, `errand_closed`, `resting`, `ERRAND_ACTS`), `CuriosityScorer` (goal `CURIOSITY`), `ObjectiveState.errand_act`, `ErrandAct`, the errand settings family, `drive_of`, `feared_places`. Departures from the plan are under Deviations in plan.md.

- A data row naming an unknown place class fails at load.
- The bid for an errand under way finds its option by the place id's prefix, so a node errand keeps its held bid.
- With a node row, a body that cannot use the node ends the visit arrived; one that can is outbid and harvests it.
- Docs: ch04 section 16, divergence 2.303, content usage matrix, `errand_step` in `registries/mechanisms.yaml`.

Limits:
- A walking body (errand or any walk) rethinks every 10 ticks and nothing wakes it when a hostile closes in (probe 2026-12-26: a hunger walk does the same). TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET covers the wake.
- A foe only seen does not weigh on the choice of a visit; only held danger reports do.
- Adventurers do not visit until their drive rows exist.
- A visit broken off on the spot within 50 ticks may be made again.
- Any refusal of the way, even a passing crowd, ends the errand `WAY_CLOSED` and rests the place for 2400 ticks.
- An errand under way does not react to new danger reports (a danger the body perceives itself still stops it).
- An errand abandoned by the rejection backoff sets no `ended_by`, so the place does not rest.

Follow-ups for the second user of the step:
- Settle `WAY_CLOSED` on any refusal.
- Settle the backoff abandon that rests nothing.
- Split the step's settings from curiosity's bid and options (first commit, no behaviour change).

## Test Summary
Result: scene file 22 passed on 402e1f08b (host q842); 3779 passed in tests/unit/{ai,engine,content} on 56f9da11a (host q834); CI runs all.

- q834, on 56f9da11a: 3779 in tests/unit/{ai,engine,content}, mechanism caller 11, architecture 406, phase inventory match, mypy 0, code health, import contracts 17 kept.
- q842, on 402e1f08b: scene file 22 passed.
- q845, on d938666ff (after the merge of main): all of tests/unit 15123 passed, 13 skipped; architecture 406; code health. Mypy and import contracts were not rerun locally after the merge; CI ran them green on d938666ff.
- Not run here: integration, tools, @slow, SimQ sample (planner ruling on the plan).

## Files Changed
- agent-working/stored_artifacts/TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF/investigation.md
- agent-working/stored_artifacts/TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF/plan.md
- agent-working/stored_artifacts/TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF/test_plan.md
- data/content/strategy/activity_settings.yaml
- data/content/strategy/errand_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- registries/mechanisms.yaml
- src/ai/goals/__init__.py
- src/ai/goals/base.py
- src/ai/goals/curiosity_scorer.py
- src/ai/goals/live_record_route.py
- src/content/errand_settings.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/settings_schema.py
- src/core/strategic.py
- src/engine/body_drives.py
- src/engine/checkpoint_fields.py
- src/engine/danger_reports.py
- src/engine/own_land.py
- src/strategy/errand.py
- src/systems/strategic_systems/goal_end.py
- src/systems/strategic_systems/intelligence.py
- tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py
- tests/unit/ai/goals/test_curiosity_scorer.py
- tests/unit/content/test_errand_settings.py
- tests/unit/engine/decision/test_near_when_weighed.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_errand_step.py
- agent-working/tickets/done/TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF.md
- agent-working/agent-monitoring/ (this close's records)

## Completion Summary
A body can set out for a place it knows: the shared errand step and its first user, the `CURIOSITY` goal (visit a known building and look), with data, tests and docs. Both acceptance criteria are met on the scene file; places only heard of, more options and own land on the step are not in this ticket. The full suite is left to CI.
