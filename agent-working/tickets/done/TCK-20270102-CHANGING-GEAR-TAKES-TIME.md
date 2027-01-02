---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20270102-CHANGING-GEAR-TAKES-TIME
phase: done
date: 2027-01-02
tags: []
---

# TCK-20270102-CHANGING-GEAR-TAKES-TIME

## Title
Putting on a weapon or armour takes time, and every act that takes time is listed in one table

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
files 15; src 60-200; layers 3

## Request Summary
A body changes gear at once today, also in the middle of a fight. A weapon takes 5 ticks to put on and armour 20; the new piece is worn after the last tick, a hard hit stops it and nothing is lost, and it never begins under blows. First of two deliveries cut from TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (design review, 2027-01-02). It also builds what eating, potions, trade and the hall need: one table of acts, one staged update, goods counted per target, a typed reason when something is not open. Owner: #1093 8171370268, 8171585807.

## Scope
1. One table of the acts that ask for an action record; the lists that repeat their names are made from it.
2. The running act keeps its head start for every sort, also for a body without a project.
3. The action step holds one staged update, the goods taken from a target in a tick, and a typed reason.
4. Stamina returns during an unpriced action that is no strike; the readiness bar has no part in it. No row's answer changes.
5. The sort `wear`, the rows `put_on_weapon` and `put_on_armour`; changing gear neither needs nor empties the bar.
6. Moved out: the daily report's count of long stands of bodies without needs (rpg-designer, 2027-01-02) is TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END.

## Out of Scope
Eating (the second delivery), potions, trade, work, sleep, the unused progression act EQUIP_ITEM.

## Acceptance Criteria
- Real kernel, default flags, two kinds: the better gear is worn only after the last tick; control: a hard hit before it, the old piece still worn and the new one in the bag.
- Nobody begins to change gear under blows; control: the enemy dead, it does.
- Lengths and the attribute are values of the rows; a wrong value stops the load.
- A running shift, harvest or repair of a body without a project keeps its head start.
- A test lists the stamina answer of every row.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR (first)
- TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (after this one)
- TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END (cut from this one)
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK (gives staffs a worth for magic users)

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-CHANGING-GEAR-TAKES-TIME/

## Related Code Areas
The place for actions built by the first change; the survival, equipment and item systems.

## Assumptions / Open Questions
None open. Known limit: the question whether blows fall on a body ignores a skill's longer range and a wall between.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Gear is changed in the tick it is asked for, also in the middle of a fight.

## Approach
Rows and two sorts on the record that exists.

## Revert Path
Revert the PR.

## Implementation Notes
Steps A1 (the act table and the head start), A2 and A3 are built.
- A2: `_Turn` holds one staged `EntityUpdate`; `taken` is `target -> {item: quantity}`; `_Thing.reason` (new `ReasonCode.PLACE_CLOSED`, else `SOURCE_MISSING`/`SOURCE_DEPLETED`) is counted as `ACTION_<name>` when a stop finds the thing not open; the reason is not written to `navigation`, which the brain reads. `core/conservation._carried_effects` passes every typed effect.
- A3: the sort `wear`, EQUIP in the act table (`what` names the item; a saved request without it takes `wear_choice`), the rows `put_on_weapon` and `put_on_armour`, named by each weapon and armour item (`used_by_action`, checked at load). `wear_update` is gone.
- `src/core/act_table.py` holds INTERACT, WORK, REPAIR; `ACTION_REQUESTS`, `ASKS_ONLY`, what a take takes from, `ACTS_NEEDING_NO_BAR`, the survival list and its exemptions, the scheduler gate, the held-act test, the releasable list and `requested_action` are made from it.
- `ActionRequest` is in `core/action_record.py`; `content/actions.request_of` builds it from a record, for the action step and the decision.
- `Proposal.request`: one proposal gets the head start, the one asking for the running act, else carry-on. A body with a running action (a swing too) and no project offers carry-on at the floor. No production proposal sets `request` yet.
- Also changed for other acts of bodies without a project, and for the scheduler (WORK and REPAIR pass with a short bar). State this in the PR body.
- Repairs after the two readings: `stopped_by` has `new_plan` (left out = all three); the two gear rows leave it out, so an ordinary new plan neither stops nor restarts them and going on is bid at the floor. A strike is left as it was (`content/actions.outlives_a_new_plan` excludes it). `not_begun` has `harmful_land`; `tactical_rest.may_not_begin` answers both words for the brain and the action step, and `gear_at_hand` begins nothing while the step answers a danger report. New reasons: `ITEM_NOT_WORTH_WEARING`; a node the body may not gather says `CANNOT_GATHER`.
- What a cry for help does today: every running action is let go. Mending, gathering and putting on are lost (nothing mended, taken or worn); a shift pays the part done.
- A caster's blow is magical, so no staff is worth more to it than another; the scene that expected an apprentice staff to replace a wooden one was wrong.
- `docs/core/state.md` needs no line (no new state field). `content_usage_matrix.md` needs none by hand: it is generated and checked in `tests/unit/content`.
- Not built here: the daily report line for long stands of bodies without needs and the count of one act stopped three times in a row; both are TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END.
- After the second reading: the step a body is on and the step that answers a report are looked up in one place (`core/danger_report_objective`), the staged project too (`staged_project`), and why a node gives nothing is asked of the function that already knew it.

## Test Summary
- On the finished code with main #1560 in (863c95c36b), job q1673: units of engine, strategic, combat, resource and content, the registry tests, 14 scene files (the slow ones of the touched domains among them): 7455 passed, 3 skipped, 1 expected failure, 2 failed; mypy clean on every changed source file. Both failures were one scene for its two kinds (an ordinary new plan does not start the armour again): its stage gave the creature a need already past its line, and a busy creature weighs its plan only in the tick a need crosses the line, so the new plan never came. The stage now lets the hunger cross the line during the act; job q1675 on f5f7108344: the whole scene file, 16 passed.
- Before the last small repairs (15f0c285d1), job q1668: units of economy, systems, strategic, combat, observability and tools, architecture and static tests: 6383 passed, 5 failed, all five one stale name in the mechanism registry; repaired.
- This PR's CI is the full round.

## Files Changed
- data/content/actions/action_rows.yaml
- data/content/world/items.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/strategic_cognition.yaml
- docs/parity_ledger/substrate.yaml
- registries/mechanisms.yaml
- src/content/action_checks.py
- src/content/action_schema.py
- src/content/actions.py
- src/content/schema.py
- src/content/wear_fields.py
- src/core/act_table.py
- src/core/action_record.py
- src/core/busy.py
- src/core/conservation.py
- src/core/danger_report_objective.py
- src/core/decision_bids.py
- src/core/enums.py
- src/core/equipment.py
- src/engine/access_audit/declarations.py
- src/engine/action_apply.py
- src/engine/danger_reports.py
- src/engine/decision/decide.py
- src/engine/domain/action_router.py
- src/engine/domain/core_actions.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/body_actions.py
- src/engine/scheduler.py
- src/engine/tactical.py
- src/engine/tactical_rest.py
- src/engine/wear.py
- src/strategy/resting_in_place.py
- src/systems/strategic_systems/work_and_plan.py
- tests/mechanic_scenarios/test_a_hero_and_a_raider_wear_the_gear_of_their_role.py
- tests/mechanic_scenarios/test_changing_gear_takes_time.py
- tests/unit/combat/test_swing_pieces.py
- tests/unit/content/test_gear_action_rows.py
- tests/unit/engine/test_act_table.py
- tests/unit/engine/test_action_step_shared_parts.py
- tests/unit/engine/test_mend_action.py
- tests/unit/engine/test_wear.py
- tests/unit/engine/test_wear_start.py
- tests/unit/strategic/test_a_new_plan_stops_the_work.py

## Completion Summary
Putting on a weapon takes 5 ticks and armour 20, quicker for an agile body; the new piece is worn after the last tick and a hard hit loses nothing. It is not begun under blows, on land that harms the body, or while it answers a danger report. An ordinary new plan does not stop it. One table lists every act that takes time, and the words that stop or bar an act stand in its data row. The daily report's two counts are a ticket of their own.
