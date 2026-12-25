---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
artifact_type: investigation
date: 2026-12-25
tags: [cognition, economy]
---

# Investigation — TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM

[V] = read in code or text. [I] = inferred. Nothing was run. Design rules: cognition_milestone_design.md A.1 (a new step kind is code once, then rows; score weights are data), A.6 slice 4 (selling, go to a known place, own land: three PRs), A.7 (second case: another kind of goods at another kind of shop).

## Current Behavior

**1. Scored goals and data.** [V] `GoalScorer` / `GoalRegistry` (`src/ai/goals/base.py`), one class per `GoalKind`, registered in `src/ai/goals/__init__.py`. `StrategicIntelligenceSystem.evaluate_strategic_intent` scores all, `_rank_tier5_candidates` adds boosts and `ScoreModifierSystem`, floor `TIER5_WINNER_UTILITY_FLOOR` = 20, then the generic branch makes `ProjectState(kind=GoalKind)` with one `REACH_LOCATION` objective. That is the mechanism for this goal.
[V] Data scoring today: only one-record catalog families (`guild_settings.yaml` `join_utility`/`visit_utility` read by `content/guild_affinity.py::guild_settings`; `decision_settings.yaml`, which no decision reads yet). No per-goal or per-kind weight table exists. A sell goal's weights = a new settings record (definition class, `ContentFamilySpec`, matrix row, loud load), which changes the catalog fingerprint.

**2. Narrowness.** [V] Every place that names "shop" or selling in code:
- `engine/building_services.py::SERVICE_KINDS["SELL"] = {"shop"}`; `building_sign.serves` is derived from it.
- `engine/known_places.py::_refused_at_the_door` (`building.kind == "shop" and gold > 0`), `_earn_door` (`kind == "shop"`, and only for a `hunger` project).
- `engine/building_arrival.py::_hunger_arrival` (`at_shop`); `building_arrival_update` acts for `hunger` and `fatigue` only, every other project kind idles.
- `ai/goals/live_record_route.py::_earn_objective` (`SERVICE_KINDS["SELL"]`).
- `engine/shop_sale.py::spare_quantity`: kinds `(MATERIAL, WEAPON, ARMOR)` and food hard-coded; consumables and `OTHER` never sell. No per-item list.
- No data says what a shop buys: any shop buys any spare item. So "another kind of goods at another kind of shop" is not a data row today.
[I] Cheapest data route without a new record: a buyer declaration per building kind in content (which item kinds it buys), read by the scorer through the body's own `KnownPlace.place_kind` (a static law by key, the precedent is `_usable_carcass` reading kind properties) and by `plan_sale` at the door. `SERVICE_KINDS["SELL"]` and the four `"shop"` tests then read that declaration. The building's purse must exist too (content `starting_gold`). The designer must confirm that "what kind of place buys what" is common knowledge.

**3. Knowing a buyer.** [V] Record: `core/cognition.py::KnownPlace` in `cognition.memory.spatial.known_places` (place_id, place_kind, position, sign, `refused_tick`). Reader: `known_places.py::known_sale_place(state, subject, reachable)` (sign serves SELL, open, not refused within `place_recheck_ticks` = 600, keeps coin, nearest by Manhattan). Wrapper with the goods test and leash: `opening_steps.py::shop_sale_in_reach`. Writers: `perceive_places`, `arrival_places`, `_person_places` (coin-keeping body in a settlement knows that region's buildings).
True-map and town-centre traps:
- [V] `shop_price` / `plan_sale` read the shop's purse, region and building: door only. A scorer must take worth from the item catalog value (`ItemRegistry.get(id).value`), never `unit_price(state, state.buildings[id], ...)`.
- [V] `serves()` / `held_against` is read at the door in the current design; keep it there.
- [V] `TownScorer`, `ResolveBlockerScorer` fallback, `_blocker_place`, `CombatRetreatScorer`, `HomeStorageService` use `state.town_center`. None may be a sell target.
- [V] `SpatialQueryService.nearest_building` (used by sleep, recover, guild scorers) is the wrong precedent.
- [I] `objective.target = str(building.id)` resolves a resource node first when ids collide (`_earn_door` docstring says so).

**4. How it ends.** [V] Reusable: `building_arrival.py::finished_visit` (COMPLETED when `plan_sale` is None), the `SELL` task (`core_actions` no-op; `service_delta` builds the transfer), `ProjectEnd.DESTINATION_GIVEN_UP` for every kind.
| Case | Today |
|---|---|
| goods gone | `finished_visit` ends it on arrival; the goal pass needs its own check for goods lost on the way (per-kind checks in `evaluate_strategic_intent`, as for harvesting/hunger) |
| hostile town | `_refused_at_the_door` writes `refused_tick`, but only for a `hunger` project (`_earn_door`) |
| purse empty (0) | same |
| purse above 0 but below every price | **not** a refusal (the verdict judges the building, never the goods). `finished_visit` ends the project, the sign still says SELL, the goods are still held: the goal is re-adopted at the door every pass. A loop [I from the code, not run]. Bound 4 needs a verdict: "arrived with spare goods and `plan_sale` is None" for a sell project. The rule's own reason (a sold-out body must not mark the shop) still holds because that body has no spare goods |
| partial sale then purse spent | same loop as above |
| unreachable | `propose_target` suppresses; the scorer should skip a suppressed tile (`destination_open`), else it wins and is refused each pass [I] |
A refusal written here also hides that shop from the hungry body's sell step for 600 ticks [I]: intended or not is a design point. It is per place, not per goods.

**5. TownScorer's bag term.** [V] `utility += len(items)/max_slots * 40`, added to `(sleep_debt+hunger)/2` and a low-hp bonus; gate `_uses_town`; target the town centre. With floor 20, a bag at least half full is enough alone. Dependants:
- [V] `test_a_body_with_goods_and_no_goal_stays_where_it_is.py::test_a_bag_filled_past_half_still_takes_a_body_to_town_by_its_own_goal` (will fail).
- [V] Ref 368235778 plan commit 2 removes the blocker walk to the town centre and states "A full bag is drawn to town by TOWN_RETURN"; its test plan has that row. Removing the term breaks that premise.
- [V] `HarvestScorer` scores 0 with a full bag, so after the move a full-bag body that knows no buyer stays put (bound 2 accepts this; say so).
- [V] `need_pull.py` docstring and `tests/unit/engine/test_need_pull.py::TOWN_RETURN_CEILING` = 134.8 were measured with the term.
- Move: delete the two lines in the same PR that registers the new scorer. TOWN_RETURN keeps needs and hp. No second place adds bag fill.

**6. Where selling lands today.** [V] Only the hunger ladder: `EatScorer` -> `_hunger_without_open_way` -> `_earn_then_buy_step` -> arrival `SELL` -> `finished_visit`. `ways.py` reports `WayKind.BUY`. Adventure's `RouteFamily.SELL_LOOT_FOR_GOLD` is mapped but no generator path emits it (`generator.py` `kind_map` has no sell entry): dead, do not build on it. Reuse: `known_sale_place`, `LeashService.way_in_range`, `spare_quantity`, `plan_sale`, `finished_visit`, `KnownPlace.refused_tick`.

**Storing.** [V] `town/home_storage.py::HomeStorageService.transfer_to_home` has **no caller** in `src/` or `tools/`; its only access rule is distance 2 from `state.town_center`; `state.home_storage` is keyed by body id with no place; no building declares storage and no `KnownPlace` marks a home store. `navigation.home_position` exists but nothing ties storage to it. "Store" therefore needs a new access rule and a new way to know a store: it cannot be built within bound 2 from what exists, and A.6 slice 4 names selling only.

**Purpose of the coin (shared with TCK-20261123-...SELLS-ONLY-FOR-A-PURPOSE...).** [V] No typed record. That ticket is open: `FOOD_KEPT_HUNGER_RECOVERY` still sells surplus food. Coin is spent today on a meal and a bed (`service_prices.py`) and appears as `has_gold` requirements on craft, repair, information and buy opportunities. [I] Smallest single definition: one pure derived function (named spend the body cannot afford now), used by both tickets, no stored record. Consequence: a fed body that can afford everything sells nothing, which the ticket's Problem line ("goods stay in its bag") calls the defect. The designer must choose: bag fill alone may pull (for non-food goods, 1123 rule 3 keeps today's rules), or a purpose is required. [I] Until 1123 lands, this goal should not sell food at all.

**Kinds.** [V] human, goblin, orc, elf, dwarf, lizardfolk carry `keeps_coin_and_trades`. Shop modules are three settlement modules; no goblin or bandit module declares a shop, so a goblin buyer must be staged. `serves` is by region owner, so a goblin is refused in a human town and served in its own.

## Mechanics / Engine Constraints
- ch03 section 4 and EXCH-01/02 (world rules economy-exchange.md): one price law, payment from the shop's purse, selling is chosen.
- ch04 line 25: "a body that carries goods and has no goal stays where it is until a goal sends it"; line 532: known shop by sign, purse read at the door.
- KNOW-05, PERC-02: only what the body knows. SURV-07: the sell score must stay under a pressing need and present danger (hunger pull 155 at the line).
- Authoritative mutation: the sale stays `ResourceTransferIntent` -> resolver.

## Seams
Called across modules (existing): `known_sale_place`, `LeashService.way_in_range`, `spare_quantity`, `plan_sale`, `finished_visit`, `destination_open`, `keeps_coin`.
New or changed, called from outside their module [I]: a shared `has_goods_to_sell` / buyer finder (move `shop_sale_in_reach` or call it, so pull, goal and `ways` cannot diverge); a settings reader `sell_settings()`; `buys(building_kind, item_kind)` read by `plan_sale`, `building_sign` and the door verdict; a `coin_purpose(entity, state)`; `_earn_door` widened to the new project kind; a branch in `building_arrival_update`; a completion check in `evaluate_strategic_intent`; new `GoalKind` member (also `_COMMITTED_INTENTION_ELIGIBLE_KINDS` if wanted).

## New durable record or field
[I] None is unavoidable for selling: project record, `KnownPlace.refused_tick` and a content row cover it. A new `GoalKind` value is persisted inside projects: a save holding it will not load after a revert (the 1209 PR 1 plan records this for enum members). A record would be needed only for a stored coin purpose, a known home store, or a per-goods refusal.

## Conflicts with in-flight work
- #1365 (c1deaa678) [V]: removed the walk for carriers with no goal; its scenario pins the bag-term walk. Depends on the move in section 5.
- Ref 368235778 [V]: documents only, no code yet. Also edits `scorers.py` (`ResolveBlockerScorer`) and relies on the bag term. [V] `infer_blockers` writes `blocker_inventory_full`, which walks a full bag to the town centre until that commit lands; control arms must account for it.
- Scored brain PR 2 (TCK-20261209) [V plan text]: rewrites arrival meals and how a held goal's score bids. A.6 puts it first. Rebase this onto it [I].

## Docs Requiring Update
- `docs/mechanics/04_strategic_cognition.md`: new goal, its end conditions, TOWN_RETURN loses the bag term.
- `docs/mechanics/03_economic_laws.md`: who buys what (data), a second trigger for selling besides hunger.
- `docs/parity_ledger/town_resource.yaml`: TOWN-202 (selling) and a new row.
- `docs/parity_ledger/strategic_cognition.yaml`: new goal row and the TownScorer change.
- `docs/guidelines/intentional_divergences.md`: TownScorer term removed, new sell behaviour.

`docs/engine/contracts/tactical_contract.md` (path: `docs/engine/contracts/tactical_contract.md`) and `docs/engine/known_limitations.md` were read in hits only; they change only if arrival dispatch or the "store" limit is worded there (a limits line for storage is advised).

### Candidate docs (triage)
`docs_search.py` on the six planned code paths returned 32 "required", 232 candidate and 131 excluded hits plus 60 comment hits; mostly noise from common symbols. Not reproduced here; rerun it on the real diff. Comments that will need edits: `known_places.py::_refused_at_the_door` and `_earn_door`, `building_arrival.py` module docstring, `shop_sale.py` module docstring.

## Parity Ledger Overlap
TOWN-202 (verified, P1, `tests/unit/world/test_sell_is_a_chosen_act.py`), TOWN-203, TOWN-016 [V ids]; TOWN_RETURN and known-places entries in strategic_cognition.yaml. No P0 entry identified (not checked entry by entry).

## Prior Work
S2b-i (known shops and work by sign), divergence 2.100 (selling chosen), 2.223 (arrival order at a shop), #1365, TCK-20261224 scored brain PR 1.

## Risks and Open Questions
1. oracle unresolved: does bag fill alone pull, or is a coin purpose required (bound 3 vs 1123)?
2. "Store": drop from this ticket or design a known home store. Recommend drop.
3. The verdict rule for a buyer that cannot pay (section 4), and whether it also blocks the hunger sell step.
4. Spare MATERIAL includes goods a crafting `blocker_mat_` wants: "does not need" has no typed test today.
5. Second case: which building kind and goods; blacksmith needs a purse.
6. Frontmatter `layer: ai` is registered as agent tooling, not game cognition (`tools/layer_registry.py list`); the ticket carries it, `strategy` may be meant.
7. The reading cited by the ticket, `/mnt/data2/rpg-measure/town-fallback/carrier_routes_reading.md`, does not exist on this host.

## Anti-Drift Hazards
- Do not change prices, purses, or the town fallback (out of scope).
- The hunger sell step must behave as before; `TOWN_RETURN` keeps needs and hp.
- No kind list, no `"shop"` literal added; numbers in data (tuning-literal baseline).
- A new `src/` file or data file has pin tests (mechanism registry, visual assets, api).
