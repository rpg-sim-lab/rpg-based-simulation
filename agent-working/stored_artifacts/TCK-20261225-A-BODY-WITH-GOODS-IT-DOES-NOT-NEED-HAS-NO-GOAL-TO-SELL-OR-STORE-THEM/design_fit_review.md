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

DESIGN-FIT TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
Verdict: COUPLED (fixable in the plan text; no new record is needed for findings 1 and 3-6)
Reason: a "this buyer cannot pay for my goods" fact goes into a per-place field that also closes that building for paid work.
Identity: no new record; ProjectState(kind = new GoalKind) plus KnownPlace.refused_tick, keyed by place_id
Lifecycle: project made by the goal pass, ended at arrival or by the goal pass; refusal lasts place_recheck_ticks (600) or until an arrival clears it
Consumers: M1 epic Scope list has none (0 of 2). From the cognition design: slice 5 plan step "gather and sell", unchanged yes; TCK-20261123 (food only for a purpose), unchanged NO (finding 5)
Coupling: refused_tick (finding 2) | Accepted coupling: none
Seams: names are neutral; coin_purpose lacks what its second user needs
Principles: P1, P2, P5, P7 met; P6 broken (finding 2); P8 at risk (finding 3)
Read: plan at f8f1e81e3, code at origin/main 32cc0cd6c. Nothing run. [R] = read, [I] = inferred.

MUST CHANGE BEFORE CODE
1. PR 1 is not behaviour-neutral as written: "spare" and "bought" are two facts. [R]
 - shop_sale.spare_quantity takes no building; opening_steps.shop_sale_in_reach calls it with none in hand. A per-building `buys` list cannot replace its kinds.
 - Food sells today through the hunger_recovery branch, before the kind test. Food and small_potion are both CONSUMABLE (items._kind_of, items.yaml). Listing CONSUMABLE in `buys` and dropping the kind test makes potions spare; leaving it out stops food sales.
 - Fix: spare_quantity stays the one owner of "what this body can spare", kinds and keep-counts included. `buys` only says what a building accepts. A sale needs both. State how the shop row covers food but not potions, with a test row for each.
2. The refusal would hide work. [R]
 - known_places._nearest_known_building applies refused_tick to known_work_place as well as known_sale_place. A shop has maintenance_shifts 1 by schema default, so it offers shifts (offers_work).
 - A shop that cannot pay for the goods would therefore be closed to a hungry body looking for a shift for 600 ticks. The plan names only the hungry SELL step.
 - Options: (a) key the refusal by service (SELL / WORK), a small durable change needing lifecycle and checkpoint text; (b) reuse ServiceRefusal (core/service_refusals.py), already keyed (action, building), but its reader files access blockers; (c) accept the loss, by an owner ruling. I recommend (a).
3. It can still loop at a shop that cannot pay. [R code, I outcome]
 - Purse 0 is not always a refusal: _refused_at_the_door returns `not (can_buy or can_work)`, and shift_payable can be met by the treasury for maintenance. With maintenance open, a purse-0 shop is not refused, so the plan's "empty purse: existing door refusal" row is wrong there.
 - Hostile or non-functional shop with a full purse: plan_sale checks neither, so finished_visit returns None and SELL is issued, but service_building returns None and nothing sells. If the end check is "some known buyer takes my goods" and a second buyer is known, the project does not end; the other shop must beat the retention margin (ordinary_switch_allows).
 - "Spare goods held and plan_sale is None" is wrong once `buys` exists: goods this building never buys would mark a rich shop refused. Test only spare goods THIS building buys.
 - Fix: one sell verdict on the project's OWN target (serves, functional, buys some spare goods, purse covers a unit). Any failure ends the project and writes the refusal.
 - Writer: known_places is the only writer of the memory (its module text). Put the verdict in _refused_at_the_door / arrival_refusals, not building_arrival. The seam list omits _refused_at_the_door, whose docstring says "never the goods".
4. Two owners of "what a building buys / serves", and a missed ruling. [R]
 - TCK-20261101-SERVICE-KINDS-NAMES-A-BUILDING-KIND-NO-CONTENT-DECLARES (open) has a designer ruling: each building declares `serves: [...]` in content, copied to BuildingState at compile; SERVICE_KINDS is derived from it. The plan does not cite it and reads `buys` by building kind instead.
 - Settle it: "SELL" is either derived from a non-empty `buys` or declared in `serves`, never both. Say whether `buys` is a catalog read (no hash move) or building state (hash moves).
 - Readers to cover: building_services, known_places (3 sites), building_arrival, live_record_route._earn_objective. Other sell paths: town/shop.py ShopService.sell_item ("shop" literal, called only by a contract test as far as I found) and progression/resolver SELL_LOOT (flag OFF, hard-coded "broken_mug"). List both as not built on.
5. coin_purpose does not fit its second user. [R text, I conflict]
 - With "a meal" as a purpose, TCK-20261123 would sell food to buy a meal, which its criterion 2 forbids.
 - Return typed spends (which spend, how much short) so a caller can leave out the meal. That is the only change needed; do not store it.

SHOULD CHANGE
6. One finder. goods_a_known_buyer_takes duplicates shop_sale_in_reach (read by _earn_then_buy_step and ways.ways_in_reach), and the plan leaves the hunger ladder unchanged. With a second buyer row, the hungry body would walk to the nearest SELL sign even if it does not buy its goods. Make shop_sale_in_reach the goods-aware finder, or replace it. known_sale_place needs no new signature: its `reachable` filter can carry the goods test on place_kind.
7. Missing data row. activity_settings() raises ActivitySettingsError unless every GoalKind is listed. Add the new goal to activity_settings.yaml in PR 2.
8. Score bounds. Goods worth has no upper limit in the text. State a cap and check it at load. Name the number: hunger is pressing from 0.6 x 95 = 57 (need_pull), so "under a pressing hunger pull" needs an explicit value.
9. The full-bag blocker also counts bag fill. Until the 368235778 plan lands, blocker_inventory_full makes ResolveBlockerScorer bid a flat 80 for the town centre, likely above the sell goal [I]. That breaks bounds 2 and 6 in play. Land that plan first, with its "a full bag is drawn to town by TOWN_RETURN" text corrected.

YOUR QUESTIONS
- Every kind: yes. The gate is keeps_coin (a species trait) and the goods; no kind name. The plan discloses that no goblin buyer exists in content. A homed body is held to its range (way_in_range).
- Seams: every existing one named is real, but known_sale_place and destination_open need a stated purpose/filter argument. "building_sign" is a function in known_places.py, not a module.
- Deleting the bag term: I found no src reader that breaks. To update: need_pull docstring (134.8), test_need_pull TOWN_RETURN_CEILING, the "~200" comment in intelligence.py, and the #1365 full-bag row. A full-bag body that knows no buyer stays put, as the plan says.
- Tuning in data: yes, one settings record. This matches TCK-20261225-GOAL-SCORES-THAT-MEET-A-PLANS-BID-ARE-READ-FROM-DATA (selling is data from its first PR); cite it. That ticket also says of town return "selling replaces it", while this plan keeps TOWN_RETURN for needs and hp. Ask rpg-designer which holds.
- Built and unused: nothing, if `buys` keeps only the shop row and the second row is test-only. Dropping "store" is right: transfer_to_home has no caller (the plan's evidence, not re-checked).

RE-CHECK AFTER SCORED BRAIN PR 2 (from its plan text)
 a. building_arrival: under danger the inn meal leaves _hunger_arrival; re-place the sell branch on the new code.
 b. "Carry on" bids the project's stored score and is an objective step: confirm a SELL at the door is carried by it, and that a body in danger does not stand selling.
 c. The current project keeps its live score (its PR (d)): the sell score falls as goods go, so check the visit is not dropped halfway through a sale.
 d. The held-intent router and ACTION_NOT_THE_HELD_INTENT: confirm SELL is not refused.
 e. held_work_is_threatened and present_threat readers, which _work_building_arrival uses.
 f. The new GoalKind value breaks saves on revert: disclosed; repeat it in the PR body.

FOR THE DESIGNER (not blockers): plan questions 1 to 3. My view: drop store; goods alone may pull; keep an item a blocker names, but put that rule in spare_quantity so both sell paths share it.

NEXT: amend plan.md for findings 1 to 5, add finding 7, then rerun design-fit. Finding 2 goes to the owner only if option (c) is chosen.
Relevant files (under /data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-planner-ubuntu/): src/engine/{shop_sale,known_places,building_arrival,building_services}.py; src/ai/goals/{opening_steps,scorers,live_record_route,ways}.py; data/content/world/buildings.yaml; data/content/strategy/activity_settings.yaml

---

DESIGN-FIT TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM (v2, d78188796)
Verdict: OWNER_DECISION
Reason: The goal, finder and refusal fit; the "needs" rule is an open world rule, and as drafted it does not protect the material (A). The designer's ruling plus fixes A to D make it FIT.
Identity: ProjectState (existing); KnownPlace by place_id, one refusal tick per service (work, sale)
Lifecycle: sale_refused_tick set or cleared by an arrival (known_places only); lapses after place_recheck_ticks; goes with the place
Consumers: TCK-20261123 (keep food, sell for a purpose) unchanged yes, through coin_purpose; A.7 second goods and buyer unchanged yes, once B is fixed
Coupling: the needs rule reads one crafting failure record (stated, no ruling)
Accepted coupling: none
Seams: none tied to a kind; `_earn_door` stops being hunger-only
Principles: P1, P2, P5, P7 met; P6 met (the field names a service, not a kind; a third service would mean a third field, so use a map then); P3 open (A)

Read on origin/main b8ad79791; nothing run. "Inferred" is marked.

Findings 1-9
1. Spare vs bought: resolved, except B.
2. Work hidden by a sale refusal: resolved.
3. Loops: resolved in design; the verdict sits on the project's own target in known_places. B must land with it.
4. `serves`: ruling now cited; A/B still open (E).
5. coin_purpose: resolved. 6. One finder: resolved. 7. Activity row: resolved.
8. Cap: partly (D). 9. Blocker plan first: resolved.

New
A. The material rule releases the goods when they are complete. `blocker_lifecycle.resolve_blockers` removes a "material" blocker once a stack reaches target_quantity. The item is then spare and can be sold on the way to the smith. In a two-material recipe, the finished one is unprotected while the body looks for the other.
   - Narrow source: `generate_crafting_blockers` is called only from `src/engine/blacksmith.py` (lines 195, 212), after a failed try at the smith. That file's own comment says its RECIPES use materials the real catalog lacks, so the rule may protect little in play (inferred).
   - Ask the designer for the rule as "what the body has a use for, with the quantity", read from the wish (`identity.craft_target` and its recipe), not the shortage. Keep only that quantity; the rest is spare. If a blocker is read at all, use its kind and subject, never the `blocker_mat_` id text.
   - Pressing hunger: yes, one reading exists. `need_pull.entity_hunger_is_pressing(entity)` is pure, and need_pull imports only content settings and core, so shop_sale can import it without a cycle (inferred from imports). It is true from 57; starving is 95 (`need_lines.STARVING_LINE`). "Rather than die beside it" reads like 95, so give the designer both numbers.
B. `plan_sale` is listed as an existing seam and is not among PR 1's readers. It takes every spare stack and never asks what the shop accepts (`shop_sale.plan_sale`). It must filter by `buys`; otherwise the verdict and the sale disagree, and the A.7 buyer takes everything. `building_services` and `building_arrival` both call it, so one change covers them.
C. sale_refused_tick
   - Writer, reader split and clearing are sound. Carry it over on a re-sight, as `known_places.py:431` does for refused_tick; the plan does not say so.
   - Old saves and digest: right. It must be the LAST field of KnownPlace, with a FIELD_RULES row whose `record` is "KnownPlace". The pinned field set in `test_checkpoint_group_fields.py` changes.
   - Revert cost is understated. `checkpoint_schema.check_schema` compares each saved class's field list, so after a revert EVERY save holding any known place is refused, not only those holding the new GoalKind. Correct "Durable state" and the PR body.
   - refused_tick changes meaning under the same name, which check_schema says it cannot detect. Effect: at most one extra sale visit, as stated. Update its comment and FIELD_RULES ruling text.
   - Reason against ServiceRefusal: correct (`service_refusal_blockers` files an access blocker on a streak; the slots are shared).
D. The 55 cap holds inside the scorer only. `_rank_tier5_candidates` then adds routine and role boosts and leadership, and `ScoreModifierSystem` applies time of day, personality, life stage and turning points. A new kind probably gets few of these (inferred), but the load check does not prove "hunger wins". Call it the scorer's cap, and test the RANKED utilities at hunger 57 with a full bag, day and rest hours.
   Also, 55 is above a committed plan's 50 (A.4 bids 25-50), so a full bag can outbid a plan. Say it is intended, or cap below 50.
E. `buys` against `serves`: B fits the ruling, which names "shop SELL" in `serves` and puts `serves` on building state. A makes SELL the one service missing from `serves`, a second source for one fact. With B, fail the load both ways: SELL without `buys`, and `buys` without SELL.

Before code: designer's answers on A and E; plan text for B, C and D. PR 1 can go once B and E are settled and its listed order is met.

