---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES
phase: done
artifact_type: plan
tags: []
---

# Plan: M1 item 4 S2b-i, subjects find WORK and SHOPS from their known places; the F1 static allowlist test (PLAN ONLY, v2, 2026-12-10, no code)

v2 re-cut after rpg-planner's rulings: the first plan (v1, kept at /mnt/data2/rpg-measure/known-places/s2b_plan_v1_full_153882c4.md) covered all of S2b. Owner's one-item rule: it is split. **S2b-i (this plan)** = work and shop finding, the no-knowledge fallback, the arrival recheck and service at the door, plus the NEW F1 static allowlist test. **S2b-ii (later, filed by rpg-planner)** = the Sleep/Recover inn reads, GuildNeed town_hall, adventure_scorer, the `state.town_center` target sites in scorers.py, and the `nearest_town_tile` legs, with the perf read; F1 reaches 0 at S2b-ii's close, as the epic says.
Base origin/main 771d0c525. Labels: **inspected** = read at the cited line on 771d0c525; **traced** = callers found by grep; **not run** = nothing executed.

## 1. S2b-i scope: what changes
1. `nearest_work` (src/engine/work_shift.py:132-143, inspected): from "every `state.buildings` with the true purse" to "the nearest KNOWN building whose sign has `work_offered`, serves the subject, inside its range"; `_can_pay_shift` (the purse) moves to arrival.
2. `nearest_sale` (src/engine/shop_sale.py:68-82, inspected): from "every shop with `plan_sale` against its true purse" to "the nearest KNOWN shop whose sign serves SELL"; `plan_sale` and the shop's purse are read at the door.
3. Their callers in src/ai/goals/opening_steps.py: `shop_sale_in_reach` (~143), `work_in_reach` (~150), `_earn_then_buy_step`, `_search_blocker` (~230, `nearest_work`), `_seek_work_step` (~178-198): read the known-place versions.
4. `_seek_work_step`'s target: today `state.town_center` (true). Becomes the nearest known hiring/shop place; with none, the fallback of section 4 (PENDING OWNER).
5. Arrival recheck and service at the door (section 5; the refusal field PENDING OWNER).
6. The NEW F1 static allowlist test (section 3): honest from day one, with every S2b-ii site on it.

## 2. The three open reads, resolved by reading and tracing (no run)
- **src/engine/need_paths.py (:32, :79, :91):** traced: the only importer in src or tools is `tools/need_path_report.py` (the offline `need_path_report`), nothing in the kernel, scorers or steps. **Not a decision input.** Allowlisted: "offline report tool, reads the true map by design".
- **src/systems/world_systems/navigation.py:36/:96 (`FlowFieldService`, the "TOWN" anchor):** traced: no caller in src/ or tools/; only tests (tests/unit/movement/test_flow_field_navigation.py, tests/unit/worldassembly/test_corpus_diversity.py). **Not a decision input in the running sim.** Allowlisted: "no src caller, test-only".
- **src/town/town_navigation.py (:21 `get_nearest_service`, :34 `is_in_town`):** traced: the one src caller is src/world/providers/requirements.py:152, the `near_service` requirement of the RequirementEvaluator (used by src/engine/intent/action_intent.py): a precondition check "is the entity within 5 tiles of a functioning service" when it attempts an action, i.e. at the door. **Not a place-finding decision.** Allowlisted: "action-time precondition at the door". `src/town/shop.py:26/:80` (buy from `next(shop in buildings)`) likewise: ShopService, called from action_intent.py (action time). Flag, not S2b-i's: it takes the FIRST functional shop in dict order, not the nearest, so it is the shop the action is aimed at only by accident; not changed here.
So: none of the three goes to S2b-i or S2b-ii; all three are allowlisted with a reason. `lead_contradiction.py:72/:80` stays allowlisted as before (a lead checked against the live node; the spec moves it to arrival in a later item).

## 3. The F1 static allowlist test (NEW; there is none today)
- File: tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py (name descriptive; no bare code).
- What it scans: `ast` over every `src/**/*.py` for (a) calls of `nearest_building`, `nearest_resource_node`, `get_nodes_near`, `nearest_town_tile`, `nearest_sale`, `nearest_work`, and (b) attribute reads of `.buildings`, `.resource_nodes`, `.corpses`, `.town_center`, `.town_tiles` on a state-like object. Each hit is `(file, enclosing function)`.
- The allowlist is a dict `(file, function) -> reason`; reasons are one of: `WORLD_BUILD`, `ARRIVAL_OR_ACTION`, `CHOSEN_TARGET`, `WORLD_SIM`, `OFFLINE_TOOL`, `NO_SRC_CALLER`, or `S2B_II: TCK-<id of the S2b-ii ticket>` for every site S2b-ii will remove (the Sleep/Recover/Guild/adventure/town_center target sites and the nearest_town_tile legs), so the test is honest from day one. The test FAILS on (1) any hit not on the list, and (2) any list entry with no hit (a stale entry), and (3) an `S2B_II` entry still present when the S2b-ii ticket is closed (it lists its own count: the test prints how many S2B_II entries remain, F1 = that count).
- The sites for the list are the ones in plan v1 section 1b plus the three resolved above, with their reason; the exact file:function keys are produced by running the scan once (a read, not a src change) and reviewing them; that first scan is the S9 read before the test is committed.
- Mutant: a new `nearest_building(...)` call inside any scorer turns it red; a deleted allowlist line for an existing site turns it red.
- It is a static test, so it runs in tests/unit/engine in the normal lane.

## 4. The no-knowledge fallback (PENDING OWNER, via the lead; no code until the answer)
Today a body that knows no hiring/shop place targets the true `state.town_center` (last step, opening_steps.py:~178-198). Options (scored brain choices, not a fixed rule), from plan v1 section 2: **A** search outward with S2a's cell sweep for work/shop places (rule 0 first: a known settlement place; reads only marks, known places and perception; opened by the earn goal's utility; the leg is deterministic), **B** ask someone nearby (deferred to S3: `_ask_step` is closed today), **C** wander toward known settlements (the rule-0 helper; no road data found), **D** keep the activity and close SEEK_WORK until something is perceived. **Recommended: A with C as its first leg, D as the closed state, B deferred to S3.** Limit stated in v1: the sweep leg is deterministic, so variety across bodies comes from range, senses, starting knowledge and kind; a scored choice among A to D would be its own slice. Status: **pending owner**.

## 5. Arrival recheck and service at the door
- Today (inspected): the writer writes on perception and on arrival (`arrival_places`) and removes a decayed remembered place on arrival (`gone_places`). `PlaceSign` holds `open`, `serves`, `work_offered`, `food_visible`; no purse, pay or refusal (cognition.py:289-300).
- Needed: on arrival read the chosen place's true state, update the memory, remember a refusal or a closed/changed place WITH THE TICK, and retry only after a recheck window.
- Data home: data/content/perception/perception_settings.yaml, new key `place_recheck_ticks` (schema src/content/schema.py, loader src/content/perception_settings.py). Default **600**, an unmeasured tuning guess (the spec says "e.g. 200"). Status: **pending owner**.
- New durable field: `KnownPlace.refused_tick: Optional[int]`, None by default and omitted from `to_canonical_dict` when None (the same digest-neutral precedent as `known_places` and `swept_cells`); needs its typed model change, canonical dict row, checkpoint row and tests. Alternative with no new field: re-write the place with `seen_state.open=False` and the refusal tick in `last_seen_tick` (overloads "closed"). I prefer the explicit field. Status: **pending owner**.
- Service at the door: the sign decides at the finder (open, serves, work_offered); purse and pay (`_can_pay_shift`, `plan_sale`) are read only at the door, where a refusal writes the field.
- Until the owner answers, section 4 and 5 produce no code; the F1 test (section 3) and the finders' known-place conversion that do not depend on them can start.

## 6. Expected gate-world digest movement and the proof plan
- Expected: the proof digests of all three gate worlds (crowded_frontier, frontier_living_world, urban_political) MOVE where a body used to pick a shop, a shift or the town centre from the true map. No number is predicted. Named and explained before the S10; owner-approved re-anchors as in S2a.
- Proof plan (each step needs an S9 and a HOST GO): (1) a twin/determinism read, base vs head, same seeds; (2) the gate rows base vs head; (3) the F2 spy run (section 7); (4) **the hunger rows (owner 11-19), run in FULL** (rpg-planner's ruling: the arrival and service-at-door change affects paid buildings, and the inn is a food place; if they are unchanged, that is the result).

## 7. F2 and its spy
- Definition (docs/plans/systemic_world/m1_kernel_spec_items_2_6.md, "Own-job counts (HARD)"): **F2 = a chosen place the subject neither perceived, remembered nor was told of: 0.** Spy: every chosen target place is in known_places or the current perception at choice time.
- No F2 spy exists (checked: tools/rpg_measure has other spies, none by this definition; no F2 test in tests/ or tools/). **S2b-i's kit carries one**; its fields are in test_plan.md.

## 8. Test scope before the S10
New: the F1 test (3), SEEK_WORK picks a known hiring/shop place over the true centre, the finders read the sign and never the purse (spy), arrival recheck and service at the door including a place that closed or changed since seen, and the recheck boundary ticks. Existing: tests/unit/engine, strategic, ai, mechanic_scenarios, integration/scenarios, every test naming the changed modules (nearest_work, nearest_sale, shop_sale_in_reach, work_in_reach, `_seek_work_step`, `_search_blocker`, work_shift, shop_sale, the perception settings loader and schema), mypy (mypy_gate fresh cache), import contracts, tests/architecture, and the value-change trees (tests/unit, tests/integration, tests/mechanic_scenarios, tests/tools). Any changed expectation or pin (including scope_files/unbound_files if a src file is added) is an owner ask.

## 9. Lane B overlap (unchanged from v1, narrower now)
S2b-i src files: src/engine/work_shift.py, src/engine/shop_sale.py, src/engine/known_places.py (a shared helper), src/ai/goals/opening_steps.py, src/core/cognition.py (refusal field, if approved), data/content/perception/perception_settings.yaml, src/content/{schema,perception_settings}.py, plus new tests. **No src overlap with lane B's diff** (tactical*.py, reflex_id.py, the observability writers). Doc/registry overlap (registries/mechanisms.yaml, docs/mechanics/04_strategic_cognition.md, docs/parity_ledger/strategic_cognition.yaml, tests/unit/tools/test_mechanism_registry_completeness_check.py, docs/REGISTRY.yaml): those edits go last, after lane B merges and origin/main is merged in (never rebase). Stop and ask before any tactical*.py edit.

## 10. Pending decisions
Owner (via the lead): the fallback (section 4); `KnownPlace.refused_tick` and `place_recheck_ticks` = 600 (section 5). rpg-planner: files S2b-ii and its ticket id for the allowlist reasons.
