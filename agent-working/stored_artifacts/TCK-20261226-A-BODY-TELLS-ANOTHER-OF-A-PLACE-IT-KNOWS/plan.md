---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS
artifact_type: plan
tags: [cognition]
---

# Implementation Plan — TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS

## Summary
A third act of the errand step, `ask`: walk to a body in sight that can understand you; the existing known-places writer records ONE place that body saw itself, with who told it and when; the errand ends typed. It is a third row of the `CURIOSITY` scorer and competes on the same scale. No new phase, goal kind or project record. Builds on the search work (base f2c2ffa19b); starts only when that is on main.

**Design-fit review on this plan is required before code** (new durable record, shared mechanism, cross-domain seam).

## Delivery
One PR, one commit per step, this ticket only. No second ticket.

## Steps (one commit each)

### 1 — The provenance record
- `core/cognition.py`: frozen `Told(source_id: int, tick: int)`; `KnownPlace.told: Optional[Told] = None`, last field, in the canonical dict only when set (the `refusals` precedent). `last_seen_tick` stays the tick the TELLER saw it, so the age is real. C4 can add certainty beside it; not now.
- `engine/checkpoint_fields.py`: `FieldRule("told", _known_places, "told", fill None, record="KnownPlace")`; confirm it restores as a record.
- Writers of `known_places`, all in `engine/known_places.py`: `KnownPlacesPhase` (perception, arrival, forget, refusals) and `with_starting_knowledge`/`starting_places` (compile, births). Own sight replaces a told record and so clears `told` (`_write_if_due` writes at once because the records differ). A told place never overwrites a remembered one.
- One reader changes, `ai/goals/curiosity_scorer._worth_by_age`: a place with `told` set has not been seen by this body, so it is worth going to whatever its tick. Without this the teller's fresh tick keeps the asker away for `stale_ticks` (4800). No other reader changes.
- What clears `told`: the body's own sight of the place, either `perceive_places` on a perception tick or `arrival_places` (at or beside it, any tick). The new record has `told` None, differs from the stored one, and `_write_if_due` writes it at once, not waiting for `known_place_refresh_ticks`. From then on the ordinary age rule applies. A gone place is forgotten by `gone_places` instead.
- Verify: T1, T2.

### 2 — Who can understand whom
- New `engine/understanding.py`: `can_understand(a, b) -> bool`, symmetric, SOC-06 as worded in TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER (both `language_capacity` above "none", or same species with `social_reasoning: pack_basic`). Profile: the body's own `cognition_profile_id`, else its species'. No role branch.
- Recruitment does not call it here; that ticket reuses it. If it lands first, use its function and skip this step.
- Verify: T3.

### 3 — The step asks the engine through one object
- Today `errand_end` takes `ground` only (`strategy/errand.py`; passed by `ai/goals/live_record_route.py:54-56`). Replace with a frozen `ErrandWorld` of engine callables: `ground_remains` now; step 4 adds two. `present`, `on_the_way`, `at_place` all receive it. The step imports no engine module and names no goal.
- Verify: T4 and the existing errand tests unchanged.

### 4 — The `ask` act and hearing
- `ErrandAct.ASK`. Target `"body:<id>"` (not `target_entity_id`: that field runs the combat and contract lifecycles, `entity_target_objective.py:56,153`). `target_position` = where the body was last perceived. `moving=True`, `marks_cells=False`.
- Brief: reuse `ErrandSearch(classes, known_before, until_tick)`; it already means "what I set out to learn".
- Who can be asked: pure `can_be_asked(teller)` in `engine/news.py`: awake (`not is_asleep`), not lodged (`not is_lodged`), and in no fight (`combat.fight_record is None`: a fight stays open until it has been quiet for `fight_quiet_ticks`). The scorer calls the same function.
- `present`: the body is perceived now and can be asked (engine callable), else `PLACE_GONE`, which rests only that body. No live position is read for a body out of sight.
- `on_the_way`, in order: a known place of `classes` not in `known_before` -> `ARRIVED`; `tick >= until_tick` -> `TIME_SPENT`; within `talk_tiles` (row data) of a body that can be asked, and `tell_candidate` is None -> `REFUSED`; else None. No timer and no stored counter.
- `tell_candidate(teller, asker, classes)`: pure, new `engine/news.py`. The teller's places of `classes` with `told is None` (first-hand or known from the start), not already known to the asker, that would survive the asker's per-kind bound; first by newest `last_seen_tick`, then `(len(id), id)`. Copies position and `seen_state`; never `refusals`.
- Hearing: `KnownPlacesPhase` (still the only writer) stages it for a body whose current active errand is `ask`, within `talk_tiles` of the perceived, understanding target that can be asked. The teller stays passive: it decides nothing and pays nothing. Reads the pre-phase state of both; writes the asker only. The teller takes no action.
- `_target_position_moves` already follows `moving`.
- The rest (`strategy/errand.resting`, read from the ended records, no new field): an `ask` ended `REFUSED` ("this one knows no more") rests the act `ask` for `rest_ticks` whatever body is meant, so nobody goes round a whole town asking. Every other resting end, `ARRIVED` included, rests (ask, that body) only. A flag on `ErrandActSpec` says whether a refusal rests the act; only `ask` sets it.
- Verify: T5, T6.

### 5 — The option
- `curiosity_settings` row `ask_news`: `act: ask`, `drive: curiosity`, `places: [building]`, `stale_ticks: 4800`, `nearby_tiles: 15`, `give_up_ticks: 200`, `talk_tiles: 2`, `bid_per_bravery: 0`. `stale_ticks` and `nearby_tiles` are needed by every row (dullness). Row validation: `ask` needs `give_up_ticks` and `talk_tiles`, not the visit fields.
- Scorer `_ask_bid`: the nearest perceived, non-hostile, understanding body that `can_be_asked` and is not resting for `ask`; ties by id. It does not read that body's memory. Utility is the existing `_utility`; there is no "ask only when nothing to visit" condition. A told place is worth going to (step 1): within `nearby_tiles` it lowers dullness and so the bid, and within reach the visit ties or beats ask and wins the tie by row order (ask is listed last). So asking stops by itself while there is something to go and see. A told place beyond reach does not stop it.
- Held bid: same target, the body's current perceived position.
- "Not again for a day": the rest of step 4.
- Verify: T7.

### 6 — Scene and docs
- Kernel scene, two rows (test_plan.md); ch04 §16 with the limits (one place per ask, buildings only, no relaying, can be out of date); divergence entry (next free number); KNOW-05 needs no change; `content_usage_matrix.md`, `registries/mechanisms.yaml`. Parity ledger at the milestone.

## Scope guards
No beliefs, certainty, trust, lies or relaying (C4). No payment. No danger telling. No walk to an inn or hall to ask. No new phase or goal kind. No change to hunger, own land, search cells or `PlaceSign`. No recruitment change. No tuning run.

## Dependencies
Search (curiosity settings, `moving`, `ErrandSearch`) on main. 1, 2, 3 independent; 4 needs all three; 5 -> 6.

## Acceptance map
| AC | Steps | Test |
|---|---|---|
| Told body walks there afterwards, two kinds | 1, 4, 5 | T1, T8 |
| No shared language learns nothing | 2, 4, 5 | T8 control |
| Told place gone is given up on arrival | existing `gone_places` + `PLACE_GONE` | T8 row 2 |
| Teller and tick survive save and load | 1 | T2 |

## Seams for design review
1. `Told` on `KnownPlace`: is it enough for C4 and not shaped to this act?
2. `ErrandWorld`: engine callables handed into the strategy step.
3. `ErrandSearch` reused as the brief of a second act.
4. `engine/news.py` + `KnownPlacesPhase`: one body's memory read to write another's.
5. `engine/understanding.py`: shared with recruitment.
6. A `moving` act whose target is a body (perception-bounded position).

## Planner rulings (2026-12-26)
1. Danger news: separate, later.
2. The told body is passive, but must be awake, not lodged and not in a fight; the same check in the step and the scorer.
3. Exact position for first-hand places: yes.
4. No "ask only when nothing to visit" condition.
5. A refused ask rests the act for every body; an arrived ask rests only that body.
6. Walking to an inn or hall to ask: dropped, no ticket. A visit already takes the body there, and it can then ask whom it sees.
7. One PR, one commit per step; no second ticket.

Added for the first acceptance row: a place with `told` set is worth going to (step 1).

## Deviations
- A hostile body cannot be asked in the step and at hearing too, not only in the scorer; hostility is read through `perceived_hostiles` (the faction-verdict site list may not grow).
- Hearing stops once the brief is met or spent.
- The two new `ErrandWorld` reads: `can_ask(state, asker, teller_id) -> bool` and `nothing_to_tell(state, asker, teller_id, classes) -> bool`; the step reads no `talk_tiles` itself.
- The schema field `talk_tiles` lands in step 4, the row and the scorer in step 5.
- Planner review: `perceived_hostiles` takes `radius` and `max_targets` so the ask judges every body it sees; `ask_news` is listed before `search_unknown`; `refusal_rests_the_act` became `rests_the_act` (a set of ends).
- `strategy/errand.resting` takes a new argument, the project kind (`resting(body, kind, act, place_id, tick)`), so another kind's ended errand does not rest a place for this one.
- Two events the plan did not name: `fact_told` (teller) and `fact_taken` (hearer), from `observability/extraction/strategy.py`, listed as unscored in `config/simulation_quality/scoring_weights.yaml`.
- Reviewer repairs: a place this body's errand ended `PLACE_GONE` is not told again while that record is held, nor a place known at set-out (`nothing_to_tell` takes the brief, not the classes); enmity held by either side stops the ask; the asker must be awake, not lodged and in no fight; the ask bid passes over a refused way; missing content raises (ask brief, held ask, the one `ask` row, a cognition profile); `language_capacity` is checked at load.
- Planner ruling after the finished-diff review, replacing "neither holds the other as enemy": choosing and walking read only the asker's own side (asking the other side read that body's memory); at talking distance a body that holds the asker as enemy tells nothing and the ask ends REFUSED (`engine/news._answer`).
- Design-fit verdict on the plan (8fdc8a4b29, 2026-12-26): FIT. `Told` has no place in its type; later beliefs and danger news reuse it and `can_understand` unchanged. Notes: a refusal rests every ask (a limit; keyable later on the brief's classes); `tell_candidate` is places-only.
