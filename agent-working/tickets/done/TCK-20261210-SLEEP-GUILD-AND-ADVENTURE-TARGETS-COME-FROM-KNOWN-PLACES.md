---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
phase: done
date: 2026-12-10
tags: []
---

# TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES

## Title
Sleep and recovery targets come from known beds, and a walk to a gone place ends (M1 item 4, slice S2b-ii PR A)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
The second half of slice S2b of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY, under owner R3 (#1045 7451903965). rpg-planner narrowed this ticket to PR A of plan v2 (beds and gone places) on 2026-12-26; PR B (halls) is TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS and PR C (town) is TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES.

## Scope
1. Sleep, recover and the adventure recover route choose their inn from known places.
2. A fatigue or recover arrival with no bed is remembered as a refusal and ends the project way-closed.
3. A walk that arrives where nothing of its target stands ends way-closed.
4. The bed reach (30 tiles) is data.

## Out of Scope
- Guild join and guild visit targets: TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS.
- Town, retreat, blocker and adventure-ask targets, and the F1 = 0 criterion: TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES.
- S3 (leads, GuildAction.visit, the starvation record's a column).
- src/town/shop.py ShopService picking the first functional shop in dict order at the door (action-time check, flagged by lane A 2026-12-10).

## Acceptance Criteria
- [x] A tired or hurt body walks only to an inn it remembers, open as last seen, not refused for a bed, within bed reach and home range; knowing none, it rests where it stands (recover: nothing under threat).
- [x] A full or unaffordable inn is a `bed` refusal that is skipped inside the recheck window and does not stop meals or work there.
- [x] A walk that arrives where nothing of its target stands ends way-closed.
- [x] The three inn rows leave the true-map allow-list (S2B_II 9 to 6), and the remaining rows name the PR B and PR C tickets.
- [ ] Gate-world digest moves and the hunger rows (the inn is a food place) are watched in the daily world review after merge (#1093 8024911069). Pin and expectation changes are owner asks.
- [x] Bible 04, the parity rows and mechanisms.yaml match.

The unchecked box is not tested before merge: it is watched in the daily world review.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent)
- TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (S2b-i)
- TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS (PR B)
- TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES (PR C)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (own-job counts)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/investigation.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/test_plan.md

## Related Code Areas
- src/ai/goals/, src/engine/known_places.py, src/engine/building_arrival.py, src/engine/tactical_objective.py, src/core/cognition.py

## Assumptions / Open Questions
- It depends on S2b-i's fallback ruling (owner) and on its recheck and refusal rules.

## Durable state, lifecycle and clocks
`KnownPlace.refused_tick` becomes `KnownPlace.refusals`, one entry per purpose (trade or work, bed). `bed` is written and cleared by the known-places phase on arrival and expires after `place_recheck_ticks`.

## Problem
Sleep and recovery read the true map, a full inn was chosen again at once, and nothing released a body that arrived where its building no longer stood.

## Approach
Sleep, recover and the adventure recover route pick the bed with one selection over known places (`known_bed`). A full or unaffordable inn is a `bed` entry of `KnownPlace.refusals`, written on a fatigue or recover arrival. A walk that arrives where nothing of its target id stands ends as way-closed. Bed reach is data. Left out: guild targets (PR B) and town-centre targets (PR C).

## Revert Path
Revert the PR. The older code refuses any checkpoint written by this change that holds a known place (the `KnownPlace` field name and the `PlaceRefusal` class are in the schema header), with or without a refusal; re-create such checkpoints.

## Implementation Notes
PR A, on branch rpg-known-places-pr1 after the shape commit c9e62c369.
- `known_places.py`: `_errand_building`, `_earn_door`, `arrival_refusals` (keys `(place_id, purpose)`), `with_refusals`, `refused_for`, `known_building_of_kind`.
- `ways.known_bed` replaces `_bed_is_a_way`. `tactical_objective._place_is_gone` joins the way-closed end.
- F1 allow-list S2B_II rows 9 to 6; at close the six rows were pointed at the PR B and PR C tickets and the count assertion, left at 9 by the earlier commits (it would have failed), was set to 6.
- Old saves (read, not run): `checkpoint_schema._change` reads the saved `refused_tick` name as `refusals` through the row's `replaces`, and `fill_missing_fields` converts the value.

Known limits:
- With a free bed a recovering body still idles at the door: no REST, no claim (belongs to the RECOVER ticket, plan a0687edd1).
- An adventure recover arrival gets no BED verdict: its project kind is `recovery` on a REACH_SERVICE objective, which never reaches the building arrival. No branch added.
- Place-gone also ends a walk to a decayed carcass, learned on arrival only.
- A place is judged gone only on arrival at the remembered spot (ruling). The rule would also end a walk to an int target naming an entity without `target_entity_id` (no production producer found).
- A coin keeper never told of an inn (caravan merchants and guards) rests where it stands until it has seen one.

Ruled by rpg-planner after the first cut (expectation changes approved): a recover arrival gets the fatigue arrival's BED verdict (`building_arrival._bed_arrival`, `known_places.arrival_refusals`), and with no bed for it the project ends way-closed. Without it a wounded body would choose the full inn again each time.

For the PR body:
- The adventure RECOVER route uses the one bed selection (`known_bed`).
- tests and tests/tools are run only for the files that read this change; CI runs the rest.
- A body WITH a refusal gets a new digest; a body with none keeps its digest.
- `activity_settings.yaml` gained `sleep.bed_reach_tiles`, so the catalog fingerprint changes.
- Behaviour: the adventure recover route now needs a known inn within bed reach that would serve the body (before: the nearest inn anywhere, for any body).

Test setup changed: bodies are now told their scene's inn; the adventure recover case uses a human with 10 gold in place of a goldless "hero". Expectations changed (approved): the recover arrival unit case now expects a BED refusal; `test_with_every_bed_held_it_rests_where_it_stands` is replaced by a seeded split (not yet refused: the inn; refused inside the window: rest here).



After q755: the project-lookup and retreat tests are told their scene's inn (setup only); `_place_is_gone` returns early on a None target (mypy). `test_sell_is_a_chosen_act` now reads `arrival_refusals` by the `(place_id, purpose)` key.

## Test Summary
Result: q755 (on 1aa8031ee) scenarios 607 passed, 2 failed; affected 2945 passed, 11 failed; affected_slow 3 passed; architecture 406 passed. q761 (on 50979617c) 151 passed, 0 failed.

- The 2 scenario failures (the two full-inn rows) were fixed and rerun in q761.
- The 11 affected failures were all fixed or restaged and rerun in q761, which ran the new files, the allow-list test and the three restaged test files.
- On 50979617c: mypy gate 0, code health OK (2 new, 2 worse, report-only), import contracts 0.
- Test stagings changed: a known inn is seeded in the project-lookup and retreat scenes; the sell test uses the `(place_id, purpose)` key. No assert was weakened.

## Files Changed
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/tickets/done/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES.md
- agent-working/tickets/todos/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES.md (moved)
- data/content/perception/perception_settings.yaml
- data/content/strategy/activity_settings.yaml
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md
- docs/parity_ledger/strategic_cognition.yaml
- src/ai/goals/adventure_scorer.py
- src/ai/goals/scorers.py
- src/ai/goals/ways.py
- src/content/activity_settings.py
- src/content/schema.py
- src/core/cognition.py
- src/core/strategic.py
- src/engine/building_arrival.py
- src/engine/checkpoint_fields.py
- src/engine/checkpoint_schema.py
- src/engine/known_places.py
- src/engine/sleep_debt.py
- src/engine/tactical_objective.py
- tests/integration/optimization/test_force_full_scan_dirty_set_completeness.py
- tests/mechanic_scenarios/test_a_tired_body_walks_only_to_a_bed_it_knows_of.py
- tests/unit/ai/goals/test_adventure_goal_scorer.py
- tests/unit/ai/test_a_world_with_no_town_has_no_town_goal.py
- tests/unit/ai/test_need_scorers.py
- tests/unit/ai/test_search_step.py
- tests/unit/engine/test_a_bed_is_chosen_from_known_places.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_hiring_and_shop_places_are_known_places.py
- tests/unit/engine/test_hunger_arrival_at_a_shop.py
- tests/unit/engine/test_known_place_refusals.py
- tests/unit/engine/test_leads_without_coordinates.py
- tests/unit/engine/test_search_cells.py
- tests/unit/engine/test_service_admission.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- tests/unit/strategic/test_expanded_goals.py
- tests/unit/strategic/test_project_lookup_live_record_first.py
- tests/unit/strategic/test_recover_goes_only_to_a_bed_in_reach.py
- tests/unit/strategic/test_retreat_ends_with_its_threat.py
- tests/unit/world/test_work_shift_pays_a_wage_from_the_inns_purse.py
- tests/unit/world/test_sell_is_a_chosen_act.py
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/investigation.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/test_plan.md
- agent-working/tickets/todos/TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS.md
- agent-working/tickets/todos/TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES.md
- docs/plans/systemic_world/m1_disclosure.md
- registries/mechanisms.yaml

## Completion Summary
PR A is implemented: sleep, recovery and the adventure recover route choose a bed from known places, a bed refusal is remembered, and a walk to a gone place ends. The allow-list rows fall from 9 to 6; the rest is TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS and TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES. It was tested on 1aa8031ee and, after fixes, on 50979617c (see Test Summary).
