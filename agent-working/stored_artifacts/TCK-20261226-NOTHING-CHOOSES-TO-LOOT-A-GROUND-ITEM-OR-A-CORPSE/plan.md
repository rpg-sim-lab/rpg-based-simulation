---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE
phase: open
date: 2026-12-26
tags: []
---

# Plan: looting is a chosen errand (source read only, main 5b5e01f1a)

**Shape.** New `GoalKind.LOOT` with its own scorer (`src/ai/goals/loot_scorer.py`) on the #1424 errand step: new `ErrandAct.TAKE`; the objective's `target` is a known place id, `errand_act="take"`. No second mechanism. Design-fit: **triggered** (first errand whose act changes the world; possibly a new place class).

**1. Target.** A corpse is already remembered (`carcass:<id>` in `known_places`; its sign says only whether food shows). A ground item is **not** remembered at all. Smallest addition: ground items become a place class (`goods:<id>`) in the same record, written by the same perception and arrival passes, removed like any vanished place. All ground items share one `place_kind`, `goods`, so the per-kind cap (`known_places_per_kind`, 8) can push out only older goods records, never a building, node or carcass; `gone_places` learns the class (test: taken by another, the body sees the empty tile, the record is gone). No new field. Contents are read only while the thing is within sight now; a remembered-only one pulls only by "food shows".

**2. Pull.** Utility 20 to 45, the best of: food it may eat, weighted by hunger; a weapon or armour it would wear (`EquipmentService.best_wear` over bag plus the item, the #1423 comparison); coin plus the items' value. Own kill (`state.entities[corpse.original_entity_id].combat.attacker_id == body`, no new field) adds a weight from the data file, inside the cap; it shuts no other goods out. Only what `corpse_offer` says it would really take counts.

**3. Who may take.** Scorer filter before the bid: corpse through `corpse_offer` / `lootable_corpse` (taboo, bag room; the ticket's `takeable_items` does not exist, `corpse_offer` is it), ground item through `InteractionSystem.can_take`. Nothing offered, no bid. The heir takes at death (`lifecycle` estate), so a corpse holds only what no heir took. The take itself is unchanged.

**4. Act** (ruling point 5: looting follows the held-work rule with its own times). Arrived (`tactical_objective`): stage held INTERACT on the id; `execute_interact` accepts ground and corpse ids with the node's reach check; `advance_held_gathering` gives +1 a tick to held ground/corpse work as to a node; `InteractionSystem.enforce` completes at the data tick count (today a constant 10). **Delete** `route_interaction_intent`, `_take_update`, `_target_at` and `LootAction.start_loot` (no caller in `src`). Dependants: `pipeline._route_interaction_intent` (keeps the held pass only), `engine/access_audit/declarations.py`, `tile_offer.first_takeable`/`held_on_tile` (deleted if `food_observation.loot_refusal` moves to the chosen corpse).
**Hunger route to a carcass** uses EAT (`eat_at_hunger_corpse`, `tactical_rest` meal at hand), not the walk-over take, so it stays. What is lost: a hungry walk to a carcass no longer also bags the meat; the LOOT bid replaces that.

**5. End.** The act answers: `ARRIVED` (taken), `PLACE_GONE` (gone or taken by another: the place is forgotten), `REFUSED` (nothing offered at arrival, full bag, or acts refused at start). All three are resting ends, so `resting()` leaves that place alone for `rest_ticks` (2400) from the stored record. A hit or a switch ends the work at progress 0 and does not rest it.

**6. Scenes** (real kernel, a person and a wolf; main as control): a walk over an item and over a corpse takes nothing (fails on main); a seen item / own kill is chosen and taken after the data ticks; a corpse whose goods all went to the heir draws nobody; a taboo corpse draws no bid; a full bag with no coin draws no bid, with coin takes the coin; taken by another ends `PLACE_GONE` and is not chosen again; a hungry body at a carcass eats there and its bag gains nothing (on main it also bags the meat), with a control where the same body, having chosen the loot goal, has the goods in its bag. Plus a unit test that the bid stays in 20..45.

**7. Files.** src: `core/strategic.py`, `ai/goals/loot_scorer.py` (new), `ai/goals/__init__.py`, `strategy/errand.py`, `engine/known_places.py`, `engine/tactical_objective.py`, `engine/domain/core_actions.py`, `engine/pipeline_phases/interactions.py`, `engine/pipeline.py`, `engine/interaction.py`, `engine/tile_offer.py`, `engine/access_audit/declarations.py`, `ai/goals/food_observation.py`, `actions/loot.py` (delete), `content/errand_settings.py`. Data: `data/content/strategy/errand_settings.yaml` (bid base and cap, own-kill weight, take ticks for ground and corpse).
Tests: new `tests/integration/strategic/test_a_body_loots_only_what_it_chose.py`, `tests/unit/ai/goals/test_loot_scorer.py`; change `unit/engine/test_a_tile_offers_the_first_thing_a_body_can_take.py`, `unit/engine/test_loot_respects_the_food_taboos.py`, `unit/engine/test_true_map_place_lookups_have_an_allowlist.py`, `unit/core/test_migration_proof.py`, `unit/ai/test_food_observation.py`, `integration/optimization/test_force_full_scan_phase_compliance.py`, `integration/kernel/test_a_node_is_gathered_by_one_held_work.py`, `integrity/test_logic_guards.py`; rerun the looter, split-stack, carried-goods, loot-live-path, corpse-coin and resource-conservation files (those that start a take by walk target move to the chosen act). Run `tests/unit/tools` (new src file). Docs: ch03 (remove the known limit, state the act), ch04 (goal list), limits.

## Decided at the design check (rpg-planner, 2026-12-26; these win over the text above)
1. **How success is known.** `errand_end` ends with PLACE_GONE as soon as the place is forgotten, so a body that takes a ground item itself would record PLACE_GONE, not ARRIVED. "I took it" is read from the accepted transfer, not from the empty tile. Test: two bodies go for one item; the taker ends ARRIVED, the other PLACE_GONE.
2. **Layer.** `src/strategy/errand.py` is below the engine and may not import `corpse_offer` or `can_take`. The answer is handed in as a callable, as the search branch does with `GroundRemains`.
3. **Own kill.** Not `attacker_id`: read the dead body's `death_record.last_attacker_id`, and only when its cause is combat. Control: a wolf wounded earlier that starves is nobody's kill.
4. **Worth to THIS body.** Coin and price count only for a kind that keeps coin (`keeps_coin`, `src/engine/serves.py`); gear only for a kind that wears it; food by its diet. Test: a wolf draws no bid from a purse and one from meat.
5. **After a partial take** nothing on the corpse may restart the work or be rejected each tick until the next strategic pass. One assert on the rejection count.
6. **More files.** `perception_settings.yaml` (a `goods` row in `place_signals`) and its schema, and the sight-class table in `known_places`.
7. **Base.** Gather (0a547637f) changes `interaction.py`, `core_actions.py`, `tactical_objective.py`; search A/B rewrites `errand.py` (acts become `ErrandActSpec`) and touches `known_places.py`. The build starts only when gather and search B are on main; then recheck the plan's names on that tree.

## Open points, answered
1. Yes: class `goods`, a single place_kind `goods`.
2. Yes: no stored claim.
3. Last hitter only, read as in note 3; a weight, not a bar.
4. Yes: a remembered corpse out of sight pulls by food only.
5. One PR. If it does not fit one run, two worker steps on one branch (memory class; then goal, act and removal), never two PRs.

The hungry-walk change is accepted. PR body: "Watch: hunger deaths of meat eaters away from a carcass. Wrong if: they rise clearly over the last batches."
