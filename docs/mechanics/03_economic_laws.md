---
status: authoritative
layer: mechanics
authority: P0
audience: developer
last_verified: 2026-06-27
---

# Chapter 3: Economic Laws

This chapter defines the laws of resource conservation, trade, and industry within the simulation. Every item and gold coin follows the **Atomic Conservation Law**.

---

## 1. Atomic Conservation Law
The simulation enforces a strict "Source and Sink" balance. A resource transfer only succeeds if:
1.  **The Source** has the resource available.
2.  **The Sink (Destination)** has the capacity to receive it.
3.  **Both** updates happen in a single atomic step. If either fails, the entire transaction is rolled back.

---

## 2. Inventory & Logistics
Entities are constrained by physical limits. Inventory management is a core survival mechanic.

| Constraint | Law | Failure Outcome |
| :--- | :--- | :--- |
| **Slot Limit** | Default: **16 slots**. Each unique item type occupies 1 slot. | `INVENTORY_FULL` (Action Aborted) |
| **Weight Limit** | Default: **50.0 kg**. Sum of all item weights. | `INVENTORY_FULL` (Action Aborted) |
| **Mobility** | Walking time grows with the weight carried above a quarter of capacity (ch02 section 8, the walking clock). | Up to 1.4 times as long a step; stamina per step is unchanged. |

---

## 3. Resource Harvesting
Resources exist in the world as `ResourceNodes`.

*   **Node Charges**: Nodes have finite energy.
    *   **Regular Nodes** (e.g., Iron Vein, Stone Outcrop): Lose **1 charge** per completed harvest.
    *   **Loot Nodes** (e.g., Treasure Chest): Are **fully consumed** on the first successful interaction.
*   **Taking Takes Time** (gathering, picking up, looting, chests): a body asks with `INTERACT`, and the action step starts one action record from the row of the thing (`data/content/actions/action_rows.yaml`): what, with what, since when and until when. The effect comes at the end, through one transfer, and the record is cleared. A node gives its own `required_ticks` (a strong body is quicker at heavy work); picking up and looting take their row's ticks. The bar neither has to be full nor is emptied. Nothing else advances an action: not standing on the thing, not having it as a walk target.
    *   **Stopped early** (nothing is gained, for these rows): the body dies or collapses, is hit hard in one tick (the row's share of health or points, also in the last tick), steps away, chooses something else, or the thing is gone or gives it nothing (an emptied node, a full bag). The next item needs a new request.
    *   **Two at one thing**: the earlier starter gets it; if both started together, the lower number. The other's action stops and it thinks in the next tick. A node with more charges left serves both.
    *   **When a body takes**: only where it walked for a goal and arrived, a thing it can take is offered; passing over a thing takes nothing, and a chest is taken on request only. Known limit: nothing chooses to loot a ground item or a corpse (TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE).
*   **Depletion**: Once charges reach 0, the node is removed from the world and enters a regeneration phase (if applicable).
*   **Who May Gather What**: a body takes a food item from a node when its diet eats it (section 3.2, "Diet gate"). Any other item (wood, ore, herb) is taken only by a kind that declares the species trait `tool_user`. A body of an unknown species is not gated. The one predicate (`src/engine/appraisal.py`, `can_gather_item`) is read where a node is chosen (harvest goal, resource opportunities, material search), on arrival, by `INTERACT` (`CANNOT_GATHER`, which ends the held task) and where the action starts (`src/engine/pipeline_phases/body_actions.py`, counted as `INTERACTION_CANNOT_GATHER`). Arriving on a node objective it cannot gather, a body writes no `INTERACT`; the project ends way-closed. See divergence 2.305.
*   **A Held Gather Ends When Its Node Cannot Yield**: an `INTERACT` on a node that is missing or has no charges left spends nothing, gathers nothing and fails with `SOURCE_MISSING` or `SOURCE_DEPLETED` (`CoreActions.execute_interact`). That is an unrecoverable failure, so the held task is cleared (`ActionRoutingPhase.route()`, `src/engine/pipeline_phases/actions.py`, the same reset as a held `ATTACK`, Bible 02) and the scheduler hands the entity back to the brain. Without it the entity was re-dispatched the same no-op, annotated `SUCCESS`, every tick for hundreds of ticks (`TCK-20261008-A-HELD-INTERACT-ON-A-DEPLETED-OR-MISSING-NODE-IS-NEVER-RE-DECIDED`). The brain may pick the node again once regeneration (section 3.1) refills it.
*   **Wild Food Is Part of the Land** (SURV-06, owner decision 29): a food node (`berry_thicket`, yielding `wild_berries`, 30 hunger per item) stands only in wild land, never in town land, which holds owned food. Each biome declares how much wild food its land holds (a forest or sacred grove 10 charges, the swamp border 8, deep or cursed land and the frontier-village biome none) and how fast it regrows (the schema default, one charge per ecology interval, through the process in 3.1); the amounts are never sized to demand. Every recipe node (any kind, unless its kind opts out with `placement: uniform`) is placed on a tile its declared region OWNS by region precedence (up to 64 draws of the node's seeded stream; none found means no node and a compile warning), so a node declared in wild land never lands on a tile a town or another region owns. Eating what a subject carries consumes the item together with the meal (`CARRIED_FOOD`, 30 hunger per item); core `EAT` with nothing carried gives nothing (D73). **A meal takes time** (divergence 2.381): carried food, a carcass or the inn's meal takes the 20 ticks of the `eat` action row; the food is used up, the hunger falls and, at an inn, the coin is paid in one transfer after the last tick, and a meal stopped before it takes and pays nothing. A body with food in its bag eats that before an inn is paid.

### 3.1 Resource Regeneration

Regenerating nodes carry a `regen_rate_per_tick` field (integer ≥ 0). Nodes with
`regen_rate_per_tick > 0` are processed by the **Resource Ecology Service** on a
fixed cadence:

| Constant | Value | Meaning |
| :--- | :--- | :--- |
| `ECOLOGY_INTERVAL` | **200 ticks** | Number of ticks between ecology checks |
| `regen_rate_per_tick` | per-node field | Charges restored per ecology interval |

**Regen rules** (applied at each ecology tick):
1. Skip if `regen_rate_per_tick <= 0`.
2. Skip if `remaining_charges >= max_charges` (already full).
3. Skip if `cooldown_remaining > 0`.
4. Otherwise: `new_charges = min(max_charges, remaining_charges + regen_rate_per_tick)`.

**Bare wait** (declared `regrowth_mode: regrow`, memo row 59): the harvest that empties such a node starts `respawn_cooldown` ticks of waiting
(the typed `RESOURCE_DEPLETED` record site, `economy._record_depletion`); the wait ends with no charges added and rules 1 to 4 resume from zero.
The default mode `none` starts no wait. (A finished wait on a `none` node adds `max_charges`, a latent path no kind reaches today.)

**Events emitted** (via `StateUpdate.world_events_add` → `recent_world_events`):

| Event | When |
| :--- | :--- |
| `RESOURCE_DEPLETED` | A harvest reduces `remaining_charges` to 0 (emitted once per tick via dedup set). |
| `RESOURCE_RECOVERED` | Ecology regen brings a fully-depleted node (`remaining_charges == 0`) above 0 charges for the first time. |

**Depletion-aware adventure scoring** (from Epic 2.1C): `GATHER_RESOURCE` route
benefit is scaled by `remaining_charges / max_charges` at decision time, so agents
naturally deprioritize exhausted nodes. See `docs/mechanics/04_strategic_cognition.md` §6.2.

*Sources: `src/world/ecology.py` (`ResourceEcologyService.process_ecology`),
`src/engine/economy.py` (RESOURCE_DEPLETED emitter),
`src/domains/world_emergence/schema.py` (`WorldEventCategory`).*

### 3.2 Meat from Bodies (Decision 44)
A dead body is a source of food, and the only one that is not a resource node.

*   **Source**: at death, whatever the cause, a body whose kind declares `edible_as: [meat]` leaves `meat_yield` units of `raw_meat` on its corpse
    (the typed source `BODY_AT_DEATH`; `src/engine/carcass.py`). A kind that feeds nobody leaves none.
*   **Sink**: meat leaves a corpse only by being eaten there (an `EAT` transfer whose source kind is `CORPSE_FOOD` and whose source id is the
    corpse id, so every meal is traceable to the body it came from), by being looted (`CORPSE`), or when the corpse decays (the typed sink
    `CORPSE_DECAY`).
*   **Diet gate**: an eater may eat an item only if the item's `food_class` (`plant`, `meat`, `prepared`) is in its body's `diet`. An undeclared
    diet keeps the legacy "eats any food". Raw meat fills less than a prepared meal (20 against 30: raw flesh is harder to digest).
*   **Exclusions**: a body eats nothing its declared food taboos forbid: a species declares `food_taboos` (default `own_species`) and its faction adds its own (the people factions declare `own_faction` and `any_people`, so their members eat no person and do not hunt their own faction; a wild faction declares none, so diet and appraisal decide among its members). A person is a kind with the declared `person` trait; the taboo is per culture, so a person in a culture that does not declare `any_people` may eat people (2.278). A body does not fear what will not eat it: a same-faction pair of people-kinds whose faction declares `own_faction` is neither WARY nor THREATENING to each other, because the taboo makes `can_eat` false in both directions (at base only PREDATION was vetoed). A same-faction pair of non-people kinds (for example the `wild_beast_pack` troll and wolf) keeps predation and fear under CONFLICT-05 (pin a) (closed behaviour, 2.277). Limit: own_species holds at selection on the scavenge path (`known_places._usable_carcass` refuses via `refuses_body_kind`) and in place (`tactical_rest.py:138`); only own_faction is missing there, because the carcass key has no faction, and `eat_at_hunger_corpse` routes to the EAT action, which reads the kind taboos again where the meal is taken (`eat_at_corpse_update`) and, like selection, cannot apply `own_faction`, so a person who refuses a same-faction corpse in place can still scavenge one (follow-up TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND). See divergence 2.277.
*   **Looting**: the food taboos also apply where a body takes the item. A looter whose taboos refuse the dead body (`refuses_body`) takes its other stacks and coin, and the raw meat stays on the corpse, which keeps its `decay_tick` and leaves with MEAT_DECAYED as any corpse does. A corpse with nothing for that looter starts no interaction, and another corpse on the same tile is picked instead (`src/engine/carcass.py`, `corpse_take`, `lootable_corpse`; 2.278). The rule is per corpse: meat the dead was carrying is refused with its own. An item records no origin, so meat that already changed hands is not traced, and a corpse whose dead entity is no longer in state refuses nothing. A looter takes what fits its bag, unit by unit: food it may eat first, then by item kind. The coin always goes with a take, and what does not fit stays on the corpse for the next looter; two looters on one tick share it, and a corpse whose rest a body cannot carry, with no coin, starts no interaction for it (`corpse_offer`; TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS).
*   **Yield by size** (owner row 60, band anchors not targets): small 2, medium 5, large 12 to 15 units of 20 hunger each: a small body is one meal
    for a meat-eater, a medium one about a day's food for a same-size meat-eater, a large one several days or a pack's day. A meat-eater's hunger
    rate is the `very_low` need level (0.3 of the base, 0.03 per tick), so a full meal lasts at least a day to the starvation line. With no
    spoilage until M3 a carcass keeps until it decays (`CORPSE_DECAY`).
*   **Plant cover** (memo row 59): wild land of a biome that declares `grazing_cover` carries patches of a `regrow` resource kind (one kind per
    fertility band: 6 / 12 / 20 charges, regrowing 1 / 2 / 3 per ecology check, a patch emptied stays bare 4800 / 2400 / 1200 ticks and regrows
    from zero). It yields `grass_cover`, food class `graze` (20 hunger), eaten only by a diet that includes `graze`.
*   **Wild creatures and factions** (decision 47): a faction verdict never decides a fight with a wild creature (a body with a diet whose faction
    has the `wild` alignment). Appraisal decides, in both directions: hunt if hungry and able to overcome, defend or flee if threatened. A body that knows the other
    attacked its own side has one more reason to fight it (chapter 4, section 14).

*Sources: `src/engine/carcass.py`, `src/core/conservation.py` (`_corpse_food_result`), `src/engine/domain/core_actions.py` (`corpse_meal`),
`src/engine/appraisal.py` (`can_eat_item`), `data/content/living/body_models.yaml`, `data/content/world/items.yaml`.*

### 3.3 Resources from Bodies
A dead body also leaves what it is made of, whatever the cause of death.

*   **Source**: at death the corpse takes, beside any meat, one stack of each item its species `yields`, or its body model's `yields` when the species declares none. The quantity is the item's `quantity_by_size` at the body's `size`; zero leaves no stack (content: `data/content/living/`, `data/content/world/items.yaml`; `src/engine/carcass.py`, `body_yield`).
*   **Rot**: a stack whose item declares `rots_with_corpse` never falls to the ground. When its corpse decays or rises it leaves the world through the `RESOURCE_DECAYED` record, one per corpse and item. A stack a looter took earlier is in that looter's bag and does not rot while the looter lives. The rot belongs to the item, not to the body it came from: hide or bone somebody carries when they die rots with that body's corpse too.
*   **Load check**: a yielded item exists, gives every size band a quantity, rots with its corpse and is not food, and a body that yields declares its size (`CAT-YIELD-001`).

---

## 4. Commerce: The Market Law
Trading with shops (Buildings) is governed by liquidity and stock availability.

### Buying from Shops
*   **Rule**: The building must have the item in its stock.
*   **Cost**: `Price = Item_Base_Value * Market_Multiplier`.
    *   **Pressure term removed (`TCK-20261003-SALIENCE-WALL-CLOCK-PRICE-COUPLING`)**: `DynamicPriceService.calculate_buy_price(base_value)` returns `max(1, int(base_value))`. The former `min(3.0, 1 + global_salience)` multiplier is gone, so a buy price never depends on host timing or on a pressure signal. `Market_Multiplier` is only what `MarketSystem` derives from region and building modifiers. Recorded in `docs/guidelines/intentional_divergences.md` §2.75.
*   **Outcome**: Gold is transferred from Entity to Building; Item is transferred from Building to Entity.
*   **Who buys gear**: buying is a chosen act (the `BUY` task of a gear errand, ch04 §18), at the shop the body stands at and that serves it. A shop's start stock holds a few weapons and pieces of armour beside its staples; nothing restocks them but what bodies sell.

#### §4.1 Reputation Discount

**Relocated, 2026-09-07 (`TCK-20260905-SOCIAL-MECHANICS-BIBLE-CHAPTER`):** this subsection reads a
Social-domain field (`SocialComponent.public_reputation`), not an Economic one — it now lives in
`docs/mechanics/07_social_political_dynamics.md` §6, the Social & Political Mechanics Bible chapter.
See that section for the full formula, notes, and reference — not duplicated here.

### Selling to Shops
*   **Rule**: The building must have enough **Gold (Liquidity)** to pay the entity.
*   **Shelf room**: the shop must hold what it buys. A sale is cut to the units that fit its inventory, as the tick stands (earlier sales of the same tick count), and priced on those only; a sale that no longer fits is refused (`INSUFFICIENT_CAPACITY`) and nothing moves. A building's room is data (`shelf_slots`, `shelf_weight`; unset is a backpack's 16 slots and 50 weight; a general store has 40 and 200). Only buyers empty a shop.
*   **Benefit**: one sell law (EXCH-01/EXCH-02, `TCK-20261009-SELL-IS-A-CHOSEN-ACT-PRICED-BY-MARKET-SYSTEM-EXCH-02`): `Price = MarketSystem.calculate_price(is_buy=False)` per UNIT, i.e. base value x region modifier x building modifier x the sell factor (0.8; a buy uses 1.2; both are data, `shop_sell_price_factor` and `shop_buy_price_factor` in the coin settings), at least 1 gold, times the quantity sold. The base value is the item's catalog `base_value`, the only price source (an item the catalog does not know is worth 10); the kind a regional or building modifier keys on is the item's content kind (D79, divergence 2.132). Regional trauma no longer moves the sell price (the old `ShopSystem.get_sell_price` surcharge `base * (1 + trauma / 10)` is gone ON PURPOSE: one law; EXCH-01 allows more price factors, so trauma can return later as a declared factor). The shop pays only out of its own purse, so a sale never takes more units than the purse covers.
*   **Who sells**: selling is a chosen act (AGENCY-01): a subject whose task is the SELL action at a shop sells what it can spare; standing beside a shop sells nothing. The gathered materials (wood, ore, iron ore, fish, leather, fiber, herb) sell; the last unit of a weapon or armor stack and any item an equipment slot names stay with their owner; food sells only as surplus, keeping at least one meal's worth (60 hunger of recovery).
*   **A paid service debits exactly what its payee receives** (EXCH-02, `TCK-20261118-A-SERVICE-PAYMENT-WITH-NO-PAYEE-DESTROYS-COIN`): the price of a service is `max(0, gold_cost - gold_delta)` (`conservation.service_price`, the one definition; a bed and an inn meal price through `gold_delta`, a repair or fee through `gold_cost`). The payer pays that price as far as its purse at resolve time reaches (partial payment stays, owner decision 44), the same amount is credited to the building that serves it, else to the treasury the intent names, and the payer's debit is that amount and no more: the debit never leans on the apply-time clamp at 0, so a same-tick arrival cannot hide a debit nobody received. A service with no payee (a non-building source and no treasury) debits nothing and goes ahead. A service never pays the payer: its entity delta is never positive.
*   **Checked on every tick** (EXCH-02): after each tick the world's coin (purses, buildings, corpses, ground, treasuries) may differ from the tick before only by the purses of bodies that tick added. The run's coin check (V6) counts the ticks that leaked and names the tick and the amount of the first five, so two leaks that cancel out are both seen. It reports and never stops a run. Chests, home storage and currency items are outside the total.
*   **Paid work** (EXCH-02, owner decision 34): a subject that cannot afford a meal and has nothing to sell works a shift at an inn: the `WORK` task asks, and the body's action record runs the row `paid_shift` (200 ticks, a two-hour kitchen and yard shift at 36 seconds a tick) beside the inn; at its last tick the inn pays 6 gold (a meal and a coin) out of its OWN purse as one typed `WAGE` transfer, once per shift. A short purse pays nothing: the worker is unpaid and no coin appears. A body takes a shift only when it would stay awake to its end: its sleep debt, with the walk to the work and the whole shift added, stays under the collapse line; else it sleeps first. A shift stopped early pays the part done, cut down to whole coins (ticks done, not counting the tick of the stop, of 200, times 6: 120 ticks pay 3, 199 pay 5, under 34 pay nothing), taxed like any wage, from the same payer; it is stopped by a hit of more than 5% of the worker's health or of 10 points (also in the last tick), a collapse, another choice, a move away, or a building that no longer offers work or serves the worker. A dead worker and a building that is gone pay nothing, and only a whole shift counts as the building's maintenance. Only a kind authored with the `keeps_coin_and_trades` trait sells or works for a wage, and only while the controlling faction of the building's region is not hostile to it (owner decisions 42 and 43). While the free meal stands (owner decision 44) the sale and the shift are dormant in the measured worlds. The work a building offers is declared by its content: commercial work (`hires_for_pay`, the inn), paid from its own purse only, and maintenance work (see Section 4.1), paid with the treasury's backing.
*   **Town services are paid in full or not served** (SURV-06, owner decision 73, divergence 2.218): an inn meal (price and hunger relief are its row, `inn_meal` in `data/content/world/service_rows.yaml`: 5 gold, 60 hunger; one visit is one meal, whose payment also completes the visit, so a meal that is not paid leaves the visit open; `src/engine/meals.py`) and a bed (10 gold, hp +5, readiness +10) are each ONE transfer carrying the price and its effects, so a subject that cannot pay in full gets none of it and no gold is clamped; the building's purse is credited the full price (atomic conservation). A service naming no payee is refused (`PAYEE_MISSING`), and EAT with nothing carried is no meal at all under either payment law.
*   **A service is delivered and charged once** (divergence 2.257): an inn meal, a bed, a repair, a sale, a wage and a corpse meal each reach the resource resolver as ONE intent per action. The worker's proposal carries no resource transfer (it is reduced to its task, navigation and an interaction without progress), the action routing makes the one. Before this, a meal, a bed and a repair were charged twice, a sale was made by the proposal's copy, and a wage and a corpse meal were refused the second time by the idempotency guard.
*   **Outcome**: Item is transferred from Entity to Building; Gold is transferred from Building to Entity.

### 4.1 Treasuries, Tax and Rewards (EXCH-02, owner decisions 37, 38, 51 and 58)
*   **Treasury**: each region-owner bucket has one treasury (`global_resources`, key via `src/core/treasury.py`), started with its member factions' declared starting gold (limit below). A town spends its council's purse (`TOWN_COUNCIL`; `regional_sovereignty.md` section 1, divergence 2.286), and the forest wardens and the dwarven mine clan are declared members of that bucket. **Limit:** a faction's starting gold reaches its declared bucket only in a world where the faction has a population (the wardens in `frontier_extended` and `simq_scale_stress_seed42`, the dwarves in no world); otherwise the compiler guesses the bucket from the faction's name, and the wardens' and dwarves' gold goes to `NEUTRAL` (`TCK-20261222-UNPOPULATED-FACTIONS-COIN-GOES-TO-A-BUCKET-GUESSED-FROM-THE-NAME`). It is coin like any purse: it pays only what it holds and never goes negative by a transfer.
*   **Tax**: there is no periodic levy. A sale or a wage pays a tenth of the proceeds (declared content, rounded down per transaction, the same for outsiders) to the treasury of the faction holding the building's region, in the same transaction.
*   **Upkeep**: on the upkeep tick each functional building meets its upkeep, its maintenance shifts times the 6-gold wage (6 for an ordinary building, 18 for the town hall), from its OWN purse (nothing is paid out to a payee: coin leaves a building only as wages and tax); the holder's treasury pays its debts oldest first, then tops up only a building's shortfall; a building neither can pay is disabled and reopens when it can. No coin is minted. Upkeep is paid in work: a subject can work a maintenance shift at any building that still needs shifts this period (`maintenance_shifts`; the count resets each upkeep period and a shift past the need is refused), paid the wage from the building's purse with the treasury topping up only a shortfall. Maintenance is taken before commercial work while the count is below the need.
*   **Upkeep period**: debts, the maintenance-shift count and the treasury top-ups run every `period_ticks` ticks of game time (`world/upkeep_settings.yaml`, 20), the same in every run profile. Known limit: a shift lasts 200 ticks while the count restarts every 20, so the shift cap hardly binds (TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE).
*   **Rewards**: a kill grants experience only; the dead entity's coin and goods move to its body and a looter takes them; a body that decays leaves its coin as a purse, and each of its other items except raw meat (section 3.2) and the resources that rot with it (section 3.3) as a ground item, where it fell (with the body they fell from and the tick), and a looter can take them. The goods are left after the loots and meals of that tick are settled: a body looted whole leaves nothing, and a take on the decay tick resolves before the decay, which the remainder then goes through on that tick. A body eaten from or looted earlier keeps the rest and leaves it when it decays. A quest reward's gold is paid by its one real giver (the posting building's ground holder or the offering faction); a short giver records an owed debt, paid oldest first; a quest with no giver pays experience only. There is no gold sink: no wealth levy, surcharge or repair fee.
*   **Inheritance and repair**: an heir takes the dead entity's coin and as much of each stack as it has room for, out of what the body still holds after everything it paid, sold, ate and received on the tick its estate is settled, whatever the trade was. The rest stays with the body and is on its corpse, and an heir that the same tick leaves dead takes nothing (chapter 05, "The estate"); a repair is charged once into the smith's purse at its end, or uses up a carried repair kit (next point).
*   **Repair** (divergence 2.368): a body asks with `REPAIR`, naming the smith, or naming none for its kit; a carried kit is used also beside a smith. The action row `repair` runs 40 ticks, asks no attribute and no stamina, and stamina comes back meanwhile. It does not start while an enemy that can strike the body from where it stands acts on it. A hit of more than 5% of health or of 10 points, another choice, a step away, a smith that shuts, collapse or death stop it, and nothing is kept or paid. At its end one transfer mends and pays together, or does neither. The weapon is mended first, then the most worn piece, as far as the coin above the kept-back 20 goes, the last piece in part; a kit mends all for one kit. A full mend costs half of the piece's base value, a part its share; the sum is cut to whole coins, at least 1. The points are added to the slot, so wear of the same tick stays. Nothing worn or no coin: nothing happens and the reason is counted. The share, the least price and the mending line are the mend settings record; the item's own row names it as a kit.
*   **Conservation**: the total of entity purses, building purses, bodies, purses on the ground and treasuries changes only by declared world-creation coin.

---

## 5. Industry: Crafting & Conversion
Entities can transform raw materials into finished goods.

*   **Requirements**:
    1.  **Recipe Materials**: The exact item counts specified.
    2.  **Gold Cost**: Labor and processing fees.
    3.  **Station**: Some crafts require a specific building type (e.g., Forge).
*   **Conversion**: The source materials are **destroyed** and the product is **created** in the same tick.

---

## 6. Private Wealth: Home Storage
Every entity has a private, persistent storage unit located at their home position.

*   **Capacity**: **32 slots** and **200.0 kg** (double a standard inventory).
*   **Security**: Only the owning entity can deposit or withdraw from their home storage.
*   **Sync**: Storage is only accessible when the entity is physically present at their home coordinates.

---

## 7. Per-Physical-Item Identity: `ItemInstance` Ownership History

Added by TCK-20260831-ITEM-INSTANCE-HISTORY. `ItemStack` (Section 2) tracks *quantity by
`item_id`* only — it has no notion of a specific physical object's provenance, and this Chapter
had zero prior mentions of item identity/instance concepts before this section. `ItemInstance`
introduces a strictly additive, opt-in layer on top of it for items whose individual history
matters.

*   **Scope**: Only items explicitly flagged `significant=True` at creation receive an
    `ItemInstance` record. All other items continue through the ordinary `ItemStack` path
    unchanged — this law does not apply to the general case.
*   **Additivity Law**: `ItemInstance` never replaces or substitutes for a significant item's
    `ItemStack` entry. Both representations coexist: `ItemStack` still governs quantity/weight/
    slot conservation (Sections 1–2); `ItemInstance` separately tracks that one physical item's
    ownership lineage. A stack-merge of same-`item_id` `ItemStack`s (e.g. two same-`item_id`
    significant items ending up in one inventory) must never collapse their distinct
    `ItemInstance` records into one.
*   **Ownership Transfer Law**: Transferring a significant item (sale, gift, loot pickup by a new
    owner) appends the new owner's entity id to `owner_history` — **append-only**; prior owners
    are never overwritten or dropped. This is a typed `ItemInstanceUpdate`, and the append may
    only be committed by `ApplyPath.apply_generation` — no other code path may mutate a live
    `ItemInstance`.
*   **No Automatic Classification**: `significant` is a caller-supplied boolean with no default
    and no rarity/tier/value heuristic behind it. As of this writing, zero production call sites
    set `significant=True` — the trigger criteria for what makes an item "significant" is an
    explicit open design decision, not defined by this law. The feature is gated by
    `ENABLE_ITEM_INSTANCE_HISTORY` (default OFF).
