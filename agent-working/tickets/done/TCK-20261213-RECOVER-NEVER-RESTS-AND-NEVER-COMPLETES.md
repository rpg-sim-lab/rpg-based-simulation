---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
phase: done
date: 2026-12-13
tags: []
---

# TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES

## Title
A body that goes to recover stands idle when it arrives, and its recover project never completes

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 51; src >300; layers 8 (filled at close; the first estimate was files 8, src <50, layers 2)

## Request Summary
Filed by rpg-planner on 2026-12-13 from lane A's reading during TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (read in source, not executed):
- A recover project that reaches its target produces an empty update, at the inn as well as on the body's own tile. It emits no REST and no HOLD: `building_arrival_update` serves only hunger and fatigue, and `rest_in_place_update` (`tactical_rest.py:43`) serves only fatigue.
- The strategic scan has no completion check for recover. The project ends only when another goal outscores it.
- So a hurt body heals at the idle rate (stamina 2 a tick instead of 8 in HOLD; health in about 4 days instead of 2 asleep), and the inn itself gives it nothing. Standing in a town does help: a town tile heals a hurt, non-starving body 1 HP per town pass, with no coin or bed test (`town_resolution.py:25-34`, `:110`).

## Scope
1. Confirm the reading with one real-kernel scene at an inn and one in the open.
2. On arrival a recovering body rests through the same path fatigue uses. Decide whether that rest counts as sleep, since a REST marks the body asleep today.
3. The project completes when health and stamina pass one line. The line and any gap between start and end (so it does not flicker) are held in data.

## Out of Scope
- Where recover sends a body (TCK-20261117).
- Healing rates.

## Acceptance Criteria
- A hurt body at an inn it paid for heals faster than one standing idle in the open.
- The project completes at the line and does not start again at once.
- Sleep measures do not count recover rest as sleep, unless the design says they should.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT (filed here, open)
- TCK-20261227-THE-ADVENTURE-RECOVERY-ROUTE-STOPS-BESIDE-ITS-SPOT-AND-DOES-NOT-REST (filed here, open)
- TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT (waits for this one)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/life-body/survival-needs.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES/ (plan, investigation, test_plan, design_fit_review)

## Related Code Areas
- src/ai/goals/scorers.py
- src/engine/tactical_rest.py
- src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Since TCK-20261117 a hurt body the inn refuses (too far, under 10 gold, no bed free) rests where it stands and loses the town tile's healing.
- The adventure route's recover family (`adventure_scorer.py:280-287`) still takes the nearest inn at any distance, else the town centre; it was not brought under the rule here: TCK-20261227-THE-ADVENTURE-RECOVERY-ROUTE-STOPS-BESIDE-ITS-SPOT-AND-DOES-NOT-REST.
- Settled by rpg-designer on 2026-12-25, see Implementation Notes: a refused body near a town, resting and sleep, the end line.

## Durable state, lifecycle and clocks
The recover project is started below a start line, suspended when another goal takes over, resumed from that state while the record is live (it keeps its end line), completed at the end lines, and expired by the ordinary suspension time. The held act `REST_AWAKE` ends with it, or on the tick its goal is gone. No new stored field.

## Problem
Going to recover does nothing once the body arrives, and the goal has no end of its own (as filed: `src/engine/tactical_rest.py:43` served only fatigue).

## Approach
An awake rest (`REST_AWAKE`) on arrival, in a paid bed or on the body's tile; end lines and bid weights in data; an interrupted recovery resumes its project; awake rests are recorded.

## Revert Path
Revert the branch's commits; no data migration.

## Implementation Notes
### Ruling by rpg-designer, 2026-12-25 (read on main 1937b1fd5, nothing run)
Owner, #1093 8071951008: the free heal on town ground goes once resting works properly, so this ticket comes before TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT.
Lands after #1394 and before TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT, in its own PR; the two not in one daily run. Plan to rpg-planner.
1. A body the inn refuses does not walk into a near town for it: it rests where it stands. Danger decides first.
2. Resting to heal is not sleep. Health and stamina recover at the resting rate, but the body is awake: it keeps deciding, notices a foe, and its sleep debt does not fall. At an inn it pays the bed once and gets the bed's 5 HP once.
3. It ends at health of 80% or more, the SAME data value that ends "injured" (TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS, not a copy), and stamina above its own data line. It starts again only below 70% health or below the lower stamina line. If the scorer starts it at another line today, the plan says so.
4. It stays an ordinary bid among the others, no lock.
5. Expected: from 65% to 80% health in about 720 ticks.

Conditions by rpg-planner on the plan, 2026-12-25 (read at #1394's head e5c4f534a, nothing run):
- The bid must stay above the winner floor of 20 until the end line: today 70% health bids 24 and 76% bids 19. Test row: a body that starts at 65% ends at 80%, not at 75%.
- HOLD only if a hold can carry "I rest to heal" as a typed fact and its reset rule does not end or keep it wrongly; else an own task action. One of them, not both.
- A blow that lands wakes the brain at once, and the rest ends by the ordinary comparison.
- Stamina lines (rpg-designer): start below 0.50, end at 0.90. Low stamina alone never sends a body to a bed: the inn is a way only when health is the cause; for stamina alone it rests where it stands.
- Once started, the bid does not fall below its start line (24 for health, 20 for stamina) until the end line is reached; hunger, sleep, danger and work above the margin still beat it. If a held project is never dropped by the floor today, the plan says so and only the test is added.
- Further tests: a healthy body at 0.45 stamina beside an inn pays no gold; health 0.69 reaches 0.80 without a restart; health 0.75 never starts.
- The lines are the fields `enter` (0.70) and `leave` (0.80) of the row `injured` in data/content/combat/body_states.yaml, which comes with the injured-state PR; this ticket is coded after that PR.
- The merge ask says that a body between 70 and 90% health no longer goes to recover. Wrong if: bodies stand at an inn without healing, or hurt bodies starve while they rest.

Step 1 (2026-12-27): the held act `REST_AWAKE` and "one stay, one price" are built; nothing starts the act yet. Open for step 2: `lodging._is_resting_project` and `tactical_objective._continue_lodged_rest` still know only fatigue.

Step 2, part (2026-12-27): the lines (data), the start of the act, the goal's bid and bed choice, and the end are built. Open, waiting for rpg-planner:
- When a fatigue project supersedes a recover project held by a lodger, the held awake rest ends before the body takes its sleep, so it steps out and pays again (with no coin it sleeps on the ground). The two rows of `test_a_long_recovery_turns_into_sleep_in_the_same_bed_with_one_charge` are red for this.
- A recover project suspended with health between 0.70 and 0.80 is not bid again, so it expires.
Not built yet: the events, the docs, divergence 2.320, the follow-up ticket, most unit rows of the goal and the end.

Step 3 (2026-12-27, rulings of rpg-planner): the two open points are closed. A holder of the awake rest with no active recover project wakes and decides on that tick; a suspended recover project keeps its end line and is resumed. The bid weights are data. Awake rests are recorded (`awake_rest_started`, `awake_rest_ended`, tally counts; `rest_refused` names the action). Docs, divergence 2.320 and the follow-up ticket TCK-20261227-THE-ADVENTURE-RECOVERY-ROUTE-STOPS-BESIDE-ITS-SPOT-AND-DOES-NOT-REST are written. A refused awake rest is also counted in `rest_refused_at_start`. The level-up unit row stages refilled health and stamina; it does not drive a real level-up.

Step 4 (2026-12-27): missing tests for the interrupted recovery and four doc sentences; no `src/` change. Seen in the two-kind hunger scene: a person's sleep that starts before the recovery ends outlasts the 200-tick suspension time, so its recover project expires (`SUSPENSION_EXPIRED`) at 83% health instead of completing; the wolf's completes at 80%. Raised to rpg-planner as a question. A wolf standing beside a lodger did not drive it out of its bed, so those two scenes use a stronger errand and pressing hunger instead.

Step 5 (2026-12-27, rulings of rpg-planner): a woken holder whose goal is gone and whose decision starts no act now lets go of the rest on that tick. Before, nothing ended the held task and the body kept resting. The check is `lodging.let_go_of_dropped_rests`, run on the strategic pass's update (the brain runs before the pass, so only there is "no active recover project after this tick's pass" known); a lodger whose current project is now sleep keeps its bed. The new row was seen red without the call. A recovery that a quest takes over goes on to its end line, for a person and a wolf. Seen in that scene: a held quest bid by a person at its night is turned down by the time of day and does not take the recovery over, so the scene runs each kind in its active hours. Points 14 to 27 of the plan are not built yet.

Step 6 (2026-12-27): points 14 to 27 are built. A body rests only on land that takes no health from it (`content_semantics/land_hazard.hazard_rate`, the drain's own rate). A body on harmful land with no harmless tile in the search heads for the nearest harmless place it knows (home or a remembered building not held against it), and a tile is named once it stands on harmless land. One narrowing of point 16, for rpg-planner: the known place is given only to a body whose own tile's land harms it (plan, Deviations). The six-world results of point 26 (hazard deaths, collapses, bodies with no place to sleep) were not measured: a worker has no measurement form on this host.

Step 7 (2026-12-27, after the finished-diff architecture review; planner): a holder of the awake rest is woken when its own goal names another place than the one it lies on (`lodging_rules.awake_rest_is_where_its_goal_is`, one general test). Before, a body whose land turned harmful, or that could pay for a bed by then, lay there. rpg-planner accepted the narrowing of point 16, ruled that a meal at the inn ends the stay as on main (texts corrected, no code), and dropped the six-world runs before the merge.

Step 8 (2026-12-27): the branch `rpg-implementer-recover-rests` is this host's copy of `rpg-ubuntu-recover-rests` at e0f186ebbb1613df27a84b10f34b71ce68dd0e2f (owner yes, #1093 8124806155). After the design check of the finished diff: the served rest also stands at a building with no beds (no second charge or health), with unit rows; chapter 04 and divergence 2.320 state the refused body's lines, what the tile search reads, and three limits. The new rows were not run by this step; q968 ran them.

Step 9 (2026-12-28, rpg-planner): main e674c1aae4 merged in (3c0ad5343; two lists joined by hand, no code conflict) and the ticket closed by hand. The closing worker had stopped at a command its limits refuse, before it changed anything.

## Test Summary
Results, on the host:
- q967 at 3c0ad5343 (main e674c1aae4 in), a short process: arena, unit quest, core, progression, tactical, systems, and the monitoring worker's test file: 1166 passed, none failed.
- q968 at 3c0ad5343: all mechanic scenarios, unit strategic, ai, engine, content, world and observability, simulation_quality, architecture, integration content: 10152 passed, 89 skipped, 5 expected failures, 1 failed: `test_worker_lifecycle_in_process` (`DEGRADED` instead of `RUNNING`, late in a long process; it passed in q967). mypy on src: nothing new.
- q964 at e0f186ebb, before the last fixes: 10211 passed, 8 failed: that worker test, the birth test that waits for a birth by chance, and six arena tests that limit the memory of their own process and had shared it with thousands of tests. The seven arena and worker tests passed in q967, the birth test in q968.
- Design check of the finished diff (architecture-reviewer, e0f186ebb): follows the design; its findings are fixed in 515636ea9.
- Not run: the six worlds of plan point 26. rpg-planner dropped them before the merge; the daily batch reads them.

By step:
Step 7: four unit rows for two kinds on when a holder's own goal wakes it, and a real-kernel scene in which the land turns harmful under a resting person and wolf (control: it does not, and nobody moves). The scene fails without the wake.
Step 6: unit rows for own, walked-to and searched tile, a known place, a home, a held place, none, an enduring body, a sleeper that stays, and the walk to a known building for recover and sleep (`tests/unit/engine/test_rest_tile.py`, `tests/unit/world/test_land_hazard.py`). Real kernel, `tests/mechanic_scenarios/test_a_hurt_body_leaves_harmful_land_to_rest.py`: a person walks off harmful land and a wolf that endures it rests where it stands, with a no-hazard control; recover and sleep walk to a known building and rest beside it. One changed expectation: ground no worse than the body's own is no longer taken.
Step 5 added: a holder with no goal that acts lets go on the next tick and the bed is free (two kinds); a lodger whose new goal is sleep keeps its bed (control: in the open it lets go); the quest takeover scene (two kinds).
Scenarios: `tests/mechanic_scenarios/test_a_hurt_body_rests_awake_until_it_has_recovered.py`. Unit: `tests/unit/engine/test_resting_awake.py`, `tests/unit/engine/test_recover_lines.py`, `tests/unit/content/test_recover_settings.py`, `tests/unit/observability/test_sleep_ledger.py`. Step 4 added: the interrupted project's bid while live, expired and ended; the hunger interruption for a person and a wolf with a switch bound; a new stay paid once; a taken bed refused without a charge; the scheduler wake of a holder whose goal is gone.

## Files Changed
- config/simulation_quality/scoring_weights.yaml
- data/content/strategy/recover_settings.yaml
- docs/event_ledger/entity.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- src/ai/goals/scorers.py
- src/ai/goals/ways.py
- src/content/body_states.py
- src/content/matrix_settings.py
- src/content/recover_settings.py
- src/content/repository.py
- src/content/settings_schema.py
- src/content_semantics/land_hazard.py
- src/core/lodging_rules.py
- src/engine/apply.py
- src/engine/building_arrival.py
- src/engine/building_services.py
- src/engine/domain/action_router.py
- src/engine/domain/core_actions.py
- src/engine/lodging.py
- src/engine/pipeline.py
- src/engine/pipeline_phases/actions.py
- src/engine/rest_tile.py
- src/engine/scheduler.py
- src/engine/serves.py
- src/engine/service_admission.py
- src/engine/tactical_objective.py
- src/engine/tactical_rest.py
- src/observability/awake_rest_ledger.py
- src/observability/sleep_ledger.py
- src/systems/strategic_systems/intelligence.py
- src/world/environment.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/mechanic_scenarios/test_a_hurt_body_leaves_harmful_land_to_rest.py
- tests/mechanic_scenarios/test_a_hurt_body_rests_awake_until_it_has_recovered.py
- tests/unit/content/test_recover_settings.py
- tests/unit/engine/test_recover_lines.py
- tests/unit/engine/test_rest_tile.py
- tests/unit/engine/test_resting_awake.py
- tests/unit/observability/test_sleep_ledger.py
- tests/unit/strategic/test_resting_in_place_never_walks.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_land_hazard.py
- docs/performance/phase_inventory.md and .json (regenerated after CI: the strategic pass is now called inside `let_go_of_dropped_rests`)
- the ticket, its artifacts and the two follow-up tickets

## Completion Summary
A hurt or worn-out body now rests awake where it arrives: in a bed it pays for once, or on a tile. It starts below 70% health or 50% stamina and is done at 80% health and 90% stamina, and then the project completes. An interruption (hunger, sleep, a quest) suspends the recovery, and the body goes on with it afterwards while the project is live. It does not lie down on land that takes health from it; with no harmless tile near, it goes to a harmless place it knows. Awake rests are recorded as events and counted, and sleep measures do not count them. The three acceptance criteria hold by the two scenario files.

Left open: the adventure recovery route still does not rest, and a body with no goal on harmful land still stands there (two follow-up tickets). A sleep that outlasts the 200-tick suspension ends the recovery with natural healing doing the rest. No limit on how many beds recovering bodies hold. All limits: divergence 2.320.
