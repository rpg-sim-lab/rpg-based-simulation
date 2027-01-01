---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL
date: 2027-01-02
tags: []
---

# Investigation: batch "a hungry body that cannot eat here now goes on" (six tickets)

Code read and run: a copy of origin/rpg-ubuntu-land-cost c2b84e9e1 (the land batch, so about main plus land cost). Line numbers are of that commit.
origin/main differs in `opening_steps.py`, `scorers.py`, `live_record_route.py`, `intelligence.py`, `curiosity_scorer.py` by the land batch: land that first.
Words: EXECUTED = run by me (real kernel through tests/helpers/scenario.py, or the function named on a hand-made state). READ = source only.
PROTOTYPE = the proposed change put in by monkeypatch in the probe copy only. It shows the effect; it is not reviewed code.
The world runs are single runs of one seed on a shared host: no claim about rates or balance.

## The core: one cause for tickets 1, 2 and 4
A current hunger project is never ended when its own way closes. In `_evaluate_strategic_intent` (src/systems/strategic_systems/intelligence.py, end checks ~L1085-1160)
a harvesting project ends when its node is no longer open in the body's memory; a hunger project has no such check, only `_purpose_is_met` (hunger < 20, ~L193).
Then two locks keep it:
- Node gone bare. The hunger bid already names the next plant, but `_route` (src/ai/goals/live_record_route.py ~L300) returns "other target, no update" and the candidate
  must win the ordinary switch check against its own live score (`with_live_current_score`), which it cannot: same goal, same number.
  With no other plant known, `_search_blocker` (src/ai/goals/opening_steps.py L264-280) keeps SEARCH shut because "a need project that serves the need is current": the bare plant itself.
- Search closed TOO_DARK. The hunger bid has no target, so it cannot be picked, but its raw score still defends the current project, and sleep has to beat it. The body stands on its last leg.

Smallest change: one end check beside `errand_record_closed`/`_purpose_is_met`: a current hunger project ends ABANDONED when (a) its target is a known node that is no longer open in the
body's own memory, or (b) it is the search and the search probe says TOO_DARK. The prototype used the existing `ProjectEnd.PLACE_GONE` (its text already names both cases for errands).
No new record, number or file. About 15-25 lines. Carcass targets (`corpse:`) were not tested; the same question should be asked there.

Prototype effect (EXECUTED, real kernel):
| scene | today: longest awake stand | prototype |
|---|---|---|
| plant eater, goblin; plant empties, other plant 3 or 15 tiles off, day, 500 ticks | 465 of 500 ticks, to the end | 8-19 ticks, both plants eaten |
| deer (not a species in species.yaml, falls back to default needs; not a second catalogue kind) | 465 | 8 |
| human, orc; 284 coin, known shop, spare goods, start world time 1770 | ~670 of 700 at the shop tile (12,14) | 7-9, then rests at (12,11), eats at world time 3249 |
| the same without spare goods | 678 on a search leg tile, not the shop | 16 |
| human from world time 1740, search begun before dark | 1,210 (whole night, sleep debt 83) | 21, debt 5.5 at dawn |
| crowded_frontier s42, 3,400 ticks: hunger stands of 100+ ticks | 39 | 20 |
Among the 14 longest stands in crowded_frontier, 5 stood beside an emptied berry thicket before, 0 after. The counter also counts bodies with a REST payload, and the two
remaining stands I opened were bodies sleeping under a hunger project, so 20 is an upper count, not 20 faults. Hp/starvation in the world was not compared.

Tests run with the prototype on, all green: tests/unit/ai/{test_search_step,test_search_liveness,test_starving_search,test_opening_steps,test_look_wait_bound}.py,
tests/unit/engine/{test_errand_search,test_wait_or_go,test_hiring_and_shop_places_are_known_places}.py, tests/unit/strategic/{test_entity_target_objective,test_expanded_goals}.py,
tests/mechanic_scenarios/{test_forage_loop_wild_food,test_grazing_on_plant_cover,test_a_hungry_body_with_coin_looks_for_an_inn,test_plant_eater_graze_and_avoid,test_a_refused_visit_ends_and_the_body_goes_elsewhere}.py.
One of them states the old rule in words although it stays green, because it only reads the step:
`test_search_step.py::test_at_dawn_the_probe_passes_and_search_reopens_on_the_same_project_from_where_it_held` (designer 2026-12-09 (b): held on its project). The rule of 2027-01-01 replaces it: change its words.

## 1. A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT: CONFIRMED, core
- Cause: lock (b) above. Control, same scene begun in the morning: no stand over 33 ticks, eats at tick 380. Control, begun when it is already dark: no hunger project starts and it sleeps.
  Goblins never show it: they search at night and ate in the same night. So the acceptance pair "human and goblin" cannot show the fault on the goblin; use human and orc, goblin as control.
- The shop is the target only if the body carries spare goods. `_can_help_now` (opening_steps.py L217-232), called directly (EXECUTED): coin 30 + goods -> True; coin 30, no goods -> False.
  Change: after the unread-sign line, `if _can_already_pay(entity): return "EAT" in sign.serves`. No existing test asserts the old answer (searched for the name and for spare goods with coin; not proven by a run).
- PROBLEM with control 2 ("starving, it searches at night"): `search_probe` on human, orc, elf, dwarf, lizardfolk at hunger 96 at night is still TOO_DARK (EXECUTED); only goblin and wolf (night sight)
  and the small plant eater (by smell) search. The Bible says so too (ch04 L479: that night gap "stays open"). Control 2 must name such a kind, or the designer changes the rule. See Q1.

## 2. A-PLANT-EATER-STARVES-BESIDE-A-BARE-PLANT: CONFIRMED, core
- Trace: tick 37 the meal takes the last charge (wait 1,199), the bid then names the second plant every tick (53.7 rising to 159.9), the project stays on the bare one. Same by day and by night, with and
  without a second known plant. Control, five charges: no stand of that kind at first, the same lock appears once the patch is empty while hunger is still over 20.
- The night is not needed for it. Starting beside an already bare plant shows no fault (it searches): the fault needs a project made while the plant had food.
- Scope item 2 (ask the wait-or-go comparison) does not fit as it stands. `wait_or_go.py` answers only for a crowded building with an OCCUPIED record, and a body does not know a plant's wait
  (`PlaceSign` has open/food_visible only). Declared bare waits of plant cover are 1,200, 2,400 and 4,800 ticks (a berry thicket: about 100); 15 tiles cost 19-23 ticks. The control "it stays when the other plant is farther than the wait"
  would need a plant some 800+ tiles off: no shipped map has that. Berry thickets declare no wait. Recommend: a bare plant simply ends the project; drop that control. See Q2.
- Only one plant-eating species is in the catalogue (small_plant_eater). "Two kinds of plant eater" cannot be met; use small_plant_eater and goblin with berries.

## 3. A-HUNGRY-PLANT-EATER...SEARCHES-THE-TOWN-FIRST: CONFIRMED, own cause; the rule as written misses its own test
- EXECUTED with the xfail scene (frontier_living_world s42, start (78,38), cover (93,38)): not taken in 900 ticks. Control, only the town region removed: taken at tick 348.
- Cause: `_start_region` (src/engine/search_cells.py L77) asks `get_region_at`, where the town wins the tile; `area_tiers` L208 and `_homed_tiers` L191 build every ring from that one region.
- Prototypes of the order (same scene):
| order for a body with no coin | cover first taken |
|---|---|
| start from ALL wild regions on the tile, town-ONLY cells last (the designer's rule 2 and 3) | tick 1,180 (not within the row's 900) |
| the same, but a cell ANY town region holds comes last | 468 |
| the same, but last INSIDE its ring | 468 |
  Reason: region near_forest (45..90, 10..55) covers the whole town (45..80, 10..45), so no cell there is "town-only" and the nearest-first order still walks the town. See Q3.
- Where: `area_tiers`/`_homed_tiers`/`_area_regions` only (30-50 lines), guarded by `keeps_coin` so coin keepers are unchanged. Use `settings.settlement_region_types`
  (importing `is_settlement` from known_places makes an import cycle). Two side effects to check: curious walks (`ground_walk.next_leg`) and `look_open` use the same tiers.
- Tests with the prototype of the written rule on: test_search_step, test_search_liveness, test_starving_search, test_search_cells, test_errand_search green. To change: the xfail marker.
- Not run: the wolf, and a coinless body in a town-only region (acceptance 2 and 3).

## 4. A-FORAGER-WITH-FOOD-THREE-TILES-AWAY: SAME CAUSE as 2 is the best reading; old episode not reproduced
- EXECUTED: goblin, thicket empties, other thicket 3 tiles off: `forage` is open all the time and it never eats (465 ticks). That is the ticket's signature (forage open, food 3 tiles away, no meal). Prototype: eats.
- EXECUTED: crowded_frontier s42 to tick 3,400 on this head: goblin 30 is elsewhere (orc stronghold, fights, dead at t2751), so its episode t1470-3351 no longer exists. Goblin 29 stood
  290 ticks beside the emptied thicket at (109,40) with forage open.
- No own change. Close it with the core and a goblin row (other thicket 3 tiles off, meal within a bound). Its acceptance "USE_OPEN_NO_EAT falls on the gate worlds" and the 11-19 hunger rows need the
  measure tool: not done here.

## 5. A-PAUSED-SEARCH-PAST-ITS-TIME (item 1): CONFIRMED, own cause
- EXECUTED (scorer, strategic pass, kernel): a paused curious search past `until_tick` bids 30 like one inside its time, suspends the running goal, becomes current, and ends TIME_SPENT at the next pass (t500 -> t520).
- Cause: `_held_search` (src/ai/goals/curiosity_scorer.py L154-163) does not read `brief.until_tick`. Also `_held_ask` L140: same shape, READ only.
- Change: the bid alone is not enough. With `return None` when the time is over (prototype; test_errand_search, test_curiosity_scorer and the curious-search scenario green) the record stays SUSPENDED and would end
  SUSPENSION_EXPIRED, and `_search_bid` may open a new search at once because nothing rests yet. Acceptance wants TIME_SPENT, so end it where suspended records are expired
  (`evaluate_strategic_intent_with_expiry` / `expire_suspended`, src/core/strategic.py ~L687) before scoring. `strategic.py` is core: it can read `errand_search.until_tick` on the objective without an import.
- No existing test asserts the old behaviour. `test_a_walk_is_spent_at_its_tick_suspended_ticks_included_and_then_rests` asserts the end after a resume and stays true.

## 6. A-WILD-BODY-PLACED-ON-TOWN-GROUND: CONFIRMED, own cause, both checks done
- Check 1 (EXECUTED, `build_newborn` from each species' newborn archetype): children of human, goblin, orc and lizardfolk keep coin; wolf, spider, small_plant_eater children do not. The trait is read from the
  species and the newborn has the mother's species. Elf and dwarf were not in the worlds used; READ: their newborn archetypes are elf and dwarf.
- Check 2 (EXECUTED, all 24 shipped worlds compiled, seeds 42 and 1-4): a town resident ONLY by the home clause exists in frontier_extended, frontier_living_world and swamp_border_world, and only as wild kinds:
  small_plant_eater (2-6 bodies) and wolf (swamp s42: 2; living_world s4: 1). No people, no undead, no other kind. Bodies born or moved later in a run were not checked.
- So the home clause serves nobody it was meant for. Change: `_uses_town` (src/ai/goals/scorers.py L234-241) -> `return keeps_coin(entity) and not held_against(state, entity, town)`; drop the then unused imports.
- Asserts the old behaviour: tests/unit/ai/goals/test_a_town_return_needs_a_town_that_serves_the_body.py::test_a_body_homed_in_a_settlement_is_scored_without_coin (fails with the prototype; the other 20 rows of three files pass).
  Changing it is a changed test expectation: it needs the designer's word in the ticket.

## The extra clue (thicket 4 tiles off, no known place): only staging
`_state` in test_a_body_leaves_land_that_harms_it.py sets no world_time, so it is 0 = midnight. EXECUTED, same scene: human at world time 0 never knows the thicket (it sees a food node at 1 tile at night, not at 2-4) and
never eats; at 1200 it knows it at tick 5 and eats. Goblin and plant eater know it at tick 5 at both times. Not tickets 2 or 4. Fix in that test only if the scene is meant to be by day.

## Files, shared lines, order
| ticket | src files |
|---|---|
| core (1, 2, 4) | intelligence.py (end check); perhaps live_record_route.py for the helper |
| 1 item 4 | opening_steps.py `_can_help_now` |
| 3 | search_cells.py |
| 5 | strategic.py or intelligence.py (expiry), curiosity_scorer.py |
| 6 | scorers.py `_uses_town` |
Only real overlap: the core and 5 both touch the start of the strategic pass in intelligence.py (neighbouring, not the same lines). 3 is alone. 6 is three lines.
Order: land batch on main -> 6 (smallest) -> core with 1 + 2 + 4 -> 3 after Q3 -> 5. Core before 3: 3's scene stands or walks by the core's rule at night, and its trace should be read on the final rule.
5 shares no cause with the rest; it may be left out without harm, but it is small and sits in the same pass.
Docs: docs/mechanics/04_strategic_cognition.md (L479 paragraph: search at night, search order; town return), docs/guidelines/intentional_divergences.md, docs/parity_ledger/strategic_cognition.yaml
(rows ~L4519 opening steps, ~L4860 known places food readers), registries/mechanisms.yaml through rpg-planner.

The questions asked here are answered in plan.md.
