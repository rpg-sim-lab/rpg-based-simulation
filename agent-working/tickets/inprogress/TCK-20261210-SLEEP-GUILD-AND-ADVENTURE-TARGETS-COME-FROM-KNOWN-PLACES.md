---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
phase: open
date: 2026-12-10
tags: []
---

# TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES

## Title
Sleep, recovery, guild and adventure targets come from known places, and the last true-map town reads go (M1 item 4, slice S2b-ii)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
The second half of slice S2b of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY. rpg-planner split S2b on 2026-12-10 to keep branches short. S2b-i, TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES, does work and shop finding, the no-knowledge fallback, the arrival recheck and the F1 static allowlist test. This ticket removes the remaining decision-path true-map reads, which S2b-i's F1 test lists with reason "S2B_II". F1 reaches 0 at its close. Under owner R3 (#1045 7451903965). Not dispatched until S2b-i lands.

## Scope
The sites, inspected on origin/main 771d0c525 by lane A (line numbers approximate; re-check at plan time):
1. Sleep and Recover inn targets: scorers.py about :115 and :294 (nearest_building "inn").
2. GuildNeed town_hall: scorers.py about :376.
3. Adventure: adventure_scorer.py about :286-:295.
4. The town_center-as-target sites: scorers.py about :195, :276, :298, :338.
5. ~~The nearest_town_tile return legs~~: removed, not moved, by TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN. The F1 test's S2B_II count is 9 (was 15) from that change.
Each moves to the known-place readers, with the S2b-i fallback and recheck rules, or gets an owner-ruled behaviour.

## Out of Scope
- S2b-i's sites.
- S3 (leads, GuildAction.visit, the starvation record's a column).
- src/town/shop.py ShopService picking the first functional shop in dict order at the door. That's an action-time check, flagged by lane A 2026-12-10 and not changed here; a separate ticket if wanted.

## Acceptance Criteria
- S2b-i's F1 test prints 0 remaining S2B_II entries, and F2 = 0 on the own-job.
- Gate-world digest moves are named before the S10. The hunger rows run (the inn is a food place). Pin and expectation changes are owner asks.
- Bible 04, the parity rows and mechanisms.yaml match.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent)
- TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (S2b-i)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (own-job counts)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md

## Related Code Areas
- src/ai/goals/scorers.py, src/ai/goals/adventure_scorer.py, src/systems/strategic_systems/intelligence.py, src/systems/strategic_systems/redirection.py

## Assumptions / Open Questions
- It depends on S2b-i's fallback ruling (owner) and on its recheck and refusal rules.

## Durable state, lifecycle and clocks
No new record or field beyond the plan: `KnownPlace.refusals` (shape commit) gains the purpose `bed`, written and cleared by the known-places phase on arrival, expiring after `place_recheck_ticks`.

## Problem
Sleep, guild, adventure and town-centre targets still read the true map.

## Approach
PR A (inn): sleep, recover and the adventure recover route pick the bed with one selection over known places (`known_bed`). A full or unaffordable inn is a `bed` entry of `KnownPlace.refusals`, written on a fatigue or recover arrival. A walk that arrives where nothing of its target id stands ends as way-closed. Bed reach is data. Left out: guild, adventure non-inn and town-centre targets (later PRs).

## Revert Path
Revert the slice PR. A saved state holding a `bed` refusal would not load on the older code.

## Implementation Notes
PR A, on branch rpg-known-places-pr1 after the shape commit c9e62c369.
- `known_places.py`: `_errand_building`, `_earn_door`, `arrival_refusals` (keys `(place_id, purpose)`), `with_refusals`, `refused_for`, `known_building_of_kind`.
- `ways.known_bed` replaces `_bed_is_a_way`. `tactical_objective._place_is_gone` joins the way-closed end.
- F1 allow-list S2B_II rows 9 to 6.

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



## Test Summary
Result: 0 tests run (no slot). ast.parse clean, import contracts 17 kept 0 broken, codebase.health check OK. Kit goal-sweep/known_places/pr_a_kit_v2.sh written, not queued.

## Files Changed
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/tickets/inprogress/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES.md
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
- tests/unit/strategic/test_recover_goes_only_to_a_bed_in_reach.py
- tests/unit/world/test_work_shift_pays_a_wage_from_the_inns_purse.py

## Completion Summary
PR A of this ticket is implemented and not yet tested: the inn targets come from known places. The guild, adventure and town-centre targets remain, so the acceptance criteria are not met.
