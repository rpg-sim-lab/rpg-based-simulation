---
status: historical
layer: strategy
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
date: 2027-01-01
tags: []
---
# Design-fit reply (architecture-reviewer, on the plan at e7eadbf63, 2027-01-01)

Verdict: FIT_WITH_NOTES. The core holds: one price from `hazard_rate`, taken off every goal, and leaving as one more goal. Seven changes belong in the plan before code (1 to 7). Without 1 to 4, `leave_land` does not do what the plan says. Changes 1, 2 and 3 touch the shared choice, so rpg-planner should see them.

Source read on src = main b599de692. Small hand-made states were executed where said; no simulation was run.

## Changes before code

### 1. `leave_land` must not pass the score modifiers
- Where: `_rank_tier5_candidates` (`src/systems/strategic_systems/intelligence.py`), `ScoreModifierSystem._apply_chain` (`src/ai/score_modifiers.py`).
- State: a body leaving. Each goal pass adds 0.1 boredom to the kind of the current project; each tick takes 0.05 away. The chain subtracts half the boredom. Executed: a goal at 20 with boredom 0.05 gives `utility` and `floor_utility` 19.975. That is below the floor, so whenever two passes come within about two ticks (an urgent body is weighed every tick) `leave_land` is no candidate at the second one. Passes further apart find the boredom gone. The project runs on, but its target is not updated in such a pass, and after many of them the body cannot choose to leave again until the boredom is gone.
- Change: add `leave_land` after the modifiers and the sort, with exactly `TIER5_WINNER_UTILITY_FLOOR`. Mark it by a field on the score (for example `last_resort`), not by `if kind ==` in the shared function. Row: a body that has been leaving for many passes still bids 20.

### 2. With every project place taken, `leave_land` is left out
- Where: `left_out` and `served` in `_evaluate_strategic_intent`; `needs_a_new_place` (`src/ai/goals/live_record_route.py`).
- State: three live projects (the default `max_active_projects`), for example one current and two suspended within 200 ticks, and every goal below 20 because of the land. `leave_land` has no record, so it needs a new place and is left out (executed for a full body). The body stays on the land. This is the case the goal exists for.
- `served` is right as it is: it blocks `leave_land` only when a goal at or above 20 goes on.
- Change: say that `leave_land` is never refused a place. Name what then happens in the two capacity trims (`live_projects_in_the_trim`, used by `capacity_enforcement.py` and `detour.py`), which would otherwise remove a project over the limit. Row: full places, harmful land, the body leaves.

### 3. A held goal keeps the body until its score is below 11, not below 20
- Where: `ordinary_switch_allows` (`src/systems/strategic_systems/project_switch_rules.py`).
- State: the margin is `interruption_resistance` 0.3 x 30 = 9. `leave_land` at 20 must be higher than held score + 9. A held goal at 11 to 20 wins nothing itself and still blocks leaving. The plan says "once that goal falls below the floor it no longer stands before `leave_land`".
- The margin is useful: it is what stops a body at the edge from changing its mind every pass. Do not remove it.
- It is fragile: `CapacityService.derive_profile` gives margins up to 27 (22.5 for wisdom 10 and industry 0.5, executed). With a margin of 20 or more `leave_land` can never win, even against a held score of 0. No code calls it today, so bodies have 9.
- Change: write the real line (20 minus the margin) in the plan, in ch04 and in the worked numbers. Cap the margin that counts against `leave_land` at a data value below 20 (proposal 10), or add a test that fails when a profile's margin reaches 20.
- Locks: a hurt body is held at most 10 ticks by a fresh goal and 50 by a contract, since 20 never passes the 0.8 urgency line. At level 4, tolerance 1, 50 ticks cost a sixth of full health. Acceptable; name it. A held project of a `ProjectKind` has a raw score of at most about 2.9, so it does not stop `leave_land` once unlocked.

### 4. The walk must end ON the harmless tile
- Where: `has_arrived` (`src/core/arrival.py`) is true at distance 1; `_walk_or_use` (`src/engine/tactical_objective.py`) demands the exact tile only for `REST_SPOT_TARGET_ID`.
- State: the nearest harmless tile is normally the first one over the edge. The body stops one tile before it, on the land that kills it. The goal does not end, because the land still takes health, and the body stands there.
- Change: the exact-tile rule also covers the leave target. Give it its own target id, not `rest_spot`, which also means resting. The same id is needed in `_MOVING_TARGET_IDS` (`live_record_route.py`; otherwise the walk keeps its first position) and in `_walked_to` (`rest_tile.py`; otherwise the target can jump between equally near tiles). Row: the body stands on a harmless tile when the goal ends.

### 5. The price of a stay must be the ticks still to come
- Where: "the stay is the length of the act" in the plan.
- State that walks to and fro: a goal at 50, a human (tolerance 0.5) on level 2 land, a 200-tick shift. Price 13.3 / health share. The goal wins at health 0.44 or more and is dropped below 0.34, after about 120 ticks, before the shift ends. The body heals outside, returns, starts again. With 300 ticks: in at 0.67, out below 0.51, after about 185 ticks (paper, margin 9).
- With the remaining ticks the price of an affordable act does not rise while it runs: (left x rate) / health falls or stays equal as long as the whole act costs less than the health at its start. Then the body finishes what it chose to start.
- Change: count the remaining ticks of the running act. Rows: a shift started at the lowest health that allows it is finished; the same body does not go in and out.

### 6. The signature and the stay table do not fit together
- Where: `land_cost(entity, state, target)`; the goal table.
- The function has no stay, yet every row has another one. A module in `src/engine` may not import `GoalScore` (`src.ai` is a higher layer), so it can only guess the act from the kind. The score does not carry the act for all goals either: the 200-tick shift of a hunger step is in `OpeningStep.ticks_at_target` and is lost when the `GoalScore` is made.
- Change: `land_cost(entity, state, target_pos, stay_ticks) -> float`. The scorer that knows the act sets a typed `stay_ticks` on its `GoalScore`. Whether a goal is priced and its default stay are one data row per `GoalKind`, with a load check that every kind is listed, as `activity_settings.yaml` has. Then a new goal cannot be unpriced by accident, and step 3 can call the same function with a stay of 0.
- Write the seam list into the plan, with signatures: `land_cost`, the public tile search, the accessor for tolerance, the new `GoalScore` fields. It is missing today and the process asks for it.

### 7. Two rows of the goal table
All 20 registered goals are in the table; none is missing.
- `z_adventure_route`: the reason "its score is on another scale" is not true at this point. `AdventureGoalScorer` gives `utility` already on the 100 scale; the small raw score is apart, in `metadata["raw_score"]`. `social_contract` and `occupation_change` are built the same way and are priced. Unpriced, a route at 20 or more always stands before `leave_land`, and is the one goal of this pass that can keep a body on killing land until it dies. Change: price it like the others when it has a position (`target_pos`, or the node its id names); "no position, no price" covers the rest. If rpg-planner keeps it unpriced, correct the reason.
- `own_land`: the walk ends on arrival (`own_land_walk_ended`), so by the plan's own rule ("none where the goal only walks") it has no stay, but the table gives it 300 ticks. The same question holds for `curiosity` with act `look`, and for `guild_join` and `occupation_change`, which act on arrival. Change: way only for these, or say that 300 is chosen on purpose. For own_land it decides the result: bid 20 to 35; on level 2 land, tolerance 1, full health, 300 ticks cost 40 and a 20-tick walk costs under 3.

## Notes, no new decision needed

- Night: the claim that a price taken off before the modifiers counts at night is right. One small exception: when the price is larger than the base part of a sleep goal, the hour factor shrinks a negative number. Executed: base 75, escalation 45, price 80, factor 0.6 gives 42 against 40 without the hour. Floor the base part at 0 and take the rest from the escalation.
- `live_current_score` and `with_live_current_score` work as claimed: both read the same priced list. They leave `ProjectKind` projects alone.
- Trace: it gets the scores before and after the pass, so the price shows only as an unexplained drop, and a goal priced to 0 is counted but not listed. Put the price in the trace record as its own number. Its contract ("final scores in the competition's sort order") and the text of `_rank_tier5_candidates` need the exception for the last place.
- To and fro on the way: for land the body sees, no case found. The price falls while it walks toward the target if it can survive the crossing. Land beyond its sight can change its mind in the middle, but at 10 tiles of sight and today's region sizes the sums are too small to matter.
- "A search step pays the way only": each leg is short, so a hungry body can search harmful land leg by leg until it is nearly dead. Watch it in the daily report.
- "Nearest harmless tile": the rest search also refuses tiles near doors and tiles with a body on them, and reaches 12 tiles. A body deeper than that with no known place stays. The plan says so; give it a count in the report.
- Layers: `land_cost` in `src/engine` is right; `src/ai` and `src/systems` may import it. For the tolerance, `land_hazard.py` lies below the engine and must read `warmed_catalog().get_species(species_of(entity))`, not `engine.behavior_consumers.get_kind_properties`. `health_weight` comes from `src/content/recover_settings.py`. Reuse of the search is right: one public function for walking off, sharing `_Elsewhere` and `_known_harmless_place`. `rest_tile_for` itself is not it: it returns the own tile for a sleeping or lodged body.
- Data shape: tolerance on the species row fits BODY-08 and is better than the body model (the elf differs from the human on one hazard only). Hazard kinds are free strings, so a typing error silently means full damage: check the names and the range 0 to 1 at load. Say that a body with no species row (the two kinds in `NON_LIVING_KIND_ALLOWLIST`) takes 1. Stay lengths in `hazard_settings.yaml` fit.
- Readers of `hazard_immunities` to change, not named in the plan: the tests `test_corpus_diversity.py` (its region check reads factions.yaml; the new home rule replaces it), `test_own_peoples_places.py`, `test_spawn_monster_catalog_faction.py`, `test_regional_consequences.py`, `test_catalog.py`, `test_semantics.py`; the comment at `RegionState.hazard_kind`. In `src` only `land_hazard.py`, `faction.py` and `schema.py` use it.
- Homes: the count covers start groups. Bodies made later (camp spawns, births) should be in the same test or named as not covered.
- Durable: no new field is right, but not "nothing saved". A `leave_land` project record, its boredom entry and its suspended form are stored and are in the run's fingerprint. Write its key (kind, one live record per body), when it ends (`_purpose_is_met`: the land takes nothing) and its typed end. The new kind also needs a row in `activity_settings.yaml` (the load stops without it; 1.0 and 1.0) and its event a row in the event coverage list.

## Rules

- No rule is broken. HAZ/ENV-02: its evidence text names the faction reader and must change. ENV-08: the line "a faction that declares endurance still takes no drain" and the line that calls hazard-aware goal scoring frozen must change, with the decision cited. BODY-08: its evidence changes from conflicting to supported.
- ch05 "Native Endurance" says endurance is "strictly a property a faction declares"; the section is rewritten, not noted. ch04: the winner rule, "No Free Place" and the switch margin each get the `leave_land` sentence.

Identity: `leave_land` project, one per body, names no hazard, kind or role. Coupling: none once 6 is in the plan. Consumers: step 3's fight moves, with `stay_ticks` 0, yes; adventure routes, yes (7). Principles: P1, P2, P4, P5, P7, P9 met; P3 and P6 met with 1 and 6; P8 met with 2 and 4.
