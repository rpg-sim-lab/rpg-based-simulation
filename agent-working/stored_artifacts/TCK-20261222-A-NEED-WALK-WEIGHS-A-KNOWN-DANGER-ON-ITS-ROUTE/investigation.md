---
artifact_type: investigation
ticket_id: TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
status: active
layer: ai
authority: P1
audience: agent
phase: open
date: 2027-01-02
tags: []
---

# Code map for the danger batch (facts, not a plan)

Tree: worktree `rpg-ubuntu-known-danger`, main 662bb7303, no tracked file changed. Date 2027-01-02.
Scripts: `/data/vboxuser/pt-tmp/danger-read/` (`a.py a2.py b.py b2.py b3.py c.py d.py d2.py e.py e2.py e3.py x.py`, shared `lib.py`).
Each fact is marked **RAN** (real kernel or pytest on this tree) or **READ** (code only).

## Result of the five proofs (RAN)

| | Fault there? | Failing case | Control |
|---|---|---|---|
| a | yes, but not "as if it were not there" | The man walks to within 1 tile of an enemy on his way, then flees, then sets out again | No enemy: arrives at tick 28 |
| b | yes | Walled hare: 893 of 900 ticks on the same hunt, 2 tiles from it | One opening: hare dead at tick 77 |
| c | yes | Walled guild hall: 768 of 800 ticks on the join, 7 give-ups, the quest visit (29.9) never taken | Open hall: member at tick 34 |
| d | yes | Wolf searches harmful land until dead (tick 239) | Same land, harmless: alive after 1200 ticks. Fed wolf: leaves the land |
| e | **no** | Wolf out of the five: the hare still reads it and flees | Cap lifted: same hare, tick for tick |

### a. Walking past a known enemy (a.py, a2.py)
Scene: a compiled merchant at (21,10) of neutral bravery knows a building at (37,10). The enemy stands still 8 tiles along the straight way.
- Wolf (bands: own 0, wolf 1, so stronger): first danger reading at 4 tiles (tick 14), least distance 1 (tick 18), first flees at tick 19. It arrives at tick 95.
- Goblin (equal): danger at 4 tiles (tick 13), least distance 1 (tick 17), flees at 19, arrives at 64.
- No enemy: arrives at 28. The bid is the same 7.0 (after the time-of-day modifier) with and without the enemy.
- The goblin stands 12 tiles off on the way, and the man holds a danger report of it at that tile: he goes anyway. Within 160 ticks he has not arrived. In 800 ticks he made **12 approaches to 3 tiles or less, each followed by a flight back to 10 or more**, before the errand ended.
- A heard report (no source) on the way, nobody there: he walks over the very tile (distance 0), and the report ends when he sees the place empty.
- Starving (hunger 96), thicket past the goblin: reaches it at 29 (control 28), least distance 1, never flees. Wanted.
- Hunger 60: the same, 29 and distance 1, never flees. So a body that is only hungry also passes an equal enemy at 1 tile.
- No body was hit: the staged enemies stood still. The scenes show the walk, not the harm.

### b. Walled-in prey (b.py, b2.py, b3.py)
Wolf at hunger 65, hare 8 tiles off, all 8 tiles around the hare blocked.
- Hunger bid 82.6 at the start, 151.9 at the end; same quarry, same project throughout.
- **The no-gain limit is never reached.** The highest `no_gain` seen was 1 (ring of 1) and 3 (ring of 2); the limit is 10. So there is no "chase breaks off on no-gain" here.
- What does end the walk is the movement layer's give-up. Every 30 ticks or so it files a record with cause **OCCUPIED** ("waiting, not failure"), because the hare stands on the target tile. The task ends, `task.approach` goes with it, and the count starts again at 0.
- That record has the purpose (hunger, **PURSUE** or **INTERCEPT**), is due after 10 ticks, and its `project_giveups` stays 0. So the limit of 4 that ends a project can never be reached.
- A second, open hare 9 tiles the other way is ignored for all 600 ticks. Alone, it is killed by tick 31. The switch rule asks for less than half the way, and the wolf stands 2 tiles from the walled one.

### c. Choosing the given-up place again (c.py, b3.py)
Guild hall walled in, the world of the strict xfail:
- Give-ups at ticks 53, 175, 296 and 417, purpose (guild_join, WANDER). The fourth ends the project DESTINATION_GIVEN_UP.
- At **tick 429 the same hall is chosen again**, while the record of 417 is active and not due until 517. Bids: join 31.0, quest visit 29.9. Three more give-ups follow.
- Hunger takes over only at 789, with 39.4 against 29.9. It was ahead from about 629, held off by the margin.

Hunger's own step does the same. A man knows a walled thicket 8 tiles off and an open one 12 tiles off. In 700 ticks he goes only for the walled one (672 ticks) and never eats; six give-ups (purpose hunger). Control, near thicket open: eats at tick 39.

### d. Searching harmful land (d.py, d2.py)
Wolf, hp 16, hunger 58, land of ARCANE_CORRUPTION level 5 (0.067 hp a tick). Natural terrain does not harm a wolf (tolerance 0).
- Dies at tick 239, hunger 65. Level 2: dies at 599, hunger 76.
- The search is priced, but little: price 2.1 (tick 19), 7.5 (119), 29.9 (219); hunger left at 57.3, 60.6, 50.1. `leave_land` bids 20 and never wins.
- **Calm land 8 tiles east is no help.** The search took the wolf west and north to (12,4), where it died. `leave_land` was offered (20.0) and lost.
- Control, same place, hunger 5: `leave_land` wins at 19 and the wolf lives (26 ticks on bad land).
- Extra finding: a fed wolf 40 tiles from calm land stands still and dies. `harmless_tile_near` finds nothing that far and it knows no harmless place, so `leave_land` is not offered.

### e. Predator outside the five (e.py, e2.py, e3.py, x.py)
- Hare with five men or five goblins nearer than a wolf 4 tiles off: wolf not in the five, yet the danger reading lists it NEAR, gap -1, total 50.
- Strong hungry wolf at 4, 7 and 9 tiles with five hares nearer: the hare's rows (position, flight, death) are identical with the cap at 5 and with the cap lifted.
- **What does change is the company.** A lone hare reads a wolf at 4 tiles as stronger (gap -1, danger 45) and keeps away at tick 10. With five hares beside it the gap is 0 and the danger is 0, even for a wolf of attack 1000. That is the power judgement counting companions, not the cap.

## 1. The price of land (READ unless marked)
- `src/ai/goals/land_price.py:25-50` `price_land`: `price = min(score.utility, land_cost(entity, state, score.target_pos or score.land_pos, stay))` (line 37). The escalation is then cut to what is left: the price eats the ordinary part first.
- Called once, `src/systems/strategic_systems/intelligence.py:56`, after the routine boosts and **before** `ScoreModifierSystem`.
- Needs' additions enter earlier, in the scorers: `src/ai/goals/scorers.py:129-143`, sleep 157-178, eat 206-224.
- `src/engine/land_cost.py:53`: an L-shaped straight way, one tile at a time, not the path. It stops at 10 tiles along either axis (`DEFAULT_RADIUS`). Result: `health_weight * min(1, lost / hp)`.
- The 80 is `health_weight` in `data/content/strategy/recover_settings.yaml`. Rows per goal are in `data/content/world/hazard_settings.yaml`.
- Not priced: combat_retreat, social, leave_land. Every goal kind must have a row.
- Floor of 20: `src/core/active_goal_choice_trace.py:18`, tested at `intelligence.py:1255` on `floor_utility` (the value before the modifiers). That is why a curiosity bid cut to 7.0 by the time of day still wins (scene a).
- `leave_land`: `src/ai/goals/leave_land_scorer.py:25`, bids exactly 20, `last_resort=True`: unpriced, unmodified, placed after all others.
- No target and no `land_pos`, so price 0: social; hunger with no open step; an adventure route whose node the body cannot place (`adventure_scorer.py:247-249`, the only user of `land_pos`).

## 2. What a body already knows of danger
**Perceived.** `src/engine/decision/danger_reading.py:66` `read_danger(entity, state)`. READ, and RAN in e.
- It uses the uncapped set. Each threat has `band_gap` = own band minus its band: below 0 stronger, 0 equal, above 0 weaker. So one call gives both "who" and "how strong".
- Its `threats` is the best answer to "a perceived body that would act against me", with two limits:
  1. **It lists prey as well.** A hungry wolf with only a hare in view has the hare in `threats`, gap 1 (RAN, x.py). A price over all threats would charge a hunter for other prey on the way (80 x 0.1 = 8 each way, worst only).
  2. It also lists an enemy faction's body that merely stands in view (IN_VIEW, danger total 0). `total` is 0 until about 4 tiles; the list itself is filled from first sight.
- `src/ai/goals/present_threat.py`: `present_threat_to` = total above 0. `acting_threat_to` reads the capped, faction-only list.
- `src/engine/power_judgement.py` `judge_power`: `own_band`, `perceived_band`, `can_overcome` (strictly above). It works on a body not in view too, by belief about its kind.

**Remembered.** `src/engine/danger_reports.py`, `data/content/perception/danger_settings.yaml`. READ.
- A report is written only for an attack on **someone else** that the body saw or heard. The victim and the attacker write none (214-227).
- **Seeing a wolf or a camp writes nothing, and being bitten writes nothing.** So "remembered danger" today covers neither.
- `place` is where the victim stood, not where the enemy is. `source_id` is None when only heard, so there is no strength to judge.
- No fading. It ends hard 300 ticks after `last_tick`, or when the source is seen dead, or when the place is reached and found empty. Freshness has to be worked out from `last_tick`. At most 4 reports.
- `tests/architecture/test_danger_reports_have_one_reader.py`: only `danger_reports.py` and `core/cognition.py` may name `.dangers`. A price needs a reader function there.
- `reported_dangers` (329) answers "would I go and help", not "do I fear it".
- **Going to help aims at a report's place.** `scorers.py:300-328` bids combat_engage with `target_pos = report.place`, `target_id = report_target_id(report)` and **no `target_entity_id`**. To leave "a fight against that same enemy" unpriced, the price must also match this report target, else the town's answer to an attack is priced by the very danger it answers.

## 3. Curiosity's own surcharge (READ)
- `src/ai/goals/curiosity_scorer.py:72,79-80`. It adds 20 tiles to a place's cost when a report lies within 8 tiles of the place. It looks at the place, never the way; it changes reach and order, never the bid; and only new visits, not a running errand.
- Reader: `feared_places` (`danger_reports.py:351`) has this one caller, so it loses its last caller too.
- Names it: `src/content/settings_schema.py:354-355,367` (required fields), `data/content/strategy/curiosity_settings.yaml:8,26-27`, `docs/mechanics/04_strategic_cognition.md:2030`.
- Test: `tests/unit/ai/goals/test_curiosity_scorer.py:90`. Its reports are HEARD, with a source id that is no body in the state.
- Curiosity already bids 0 under a present threat, for a new or a running errand.

## 4. Give-ups
Gate: `propose_target` / `destination_suppressed`, `src/strategy/destination_suppression.py:93,162`. Same purpose, within 1 tile, until due.

| Goal | Asks the gate today? | Walk purpose |
|---|---|---|
| curiosity (new visit, ask; explore legs), own_land, agreed_task, gear | yes | (goal kind, WANDER) |
| sleep, recover, leave_land on a tile | yes (`rest_tile.py:99,105`) | goal kind |
| sleep, recover at an inn bed | no | goal kind |
| guild_join, guild visit, harvesting, town_return, quest, strength | **no** | (goal kind, WANDER) |
| hunger: forage, scavenge, inn, shop, work, remembered game, settlement, search cell | **no** | (hunger, WANDER) |
| hunger: hunt | no | (hunger, PURSUE) or (hunger, INTERCEPT) |
| occupation_change, social contract, adventure route | no | the **project** kind (e.g. career_change), not the goal kind |

- The purpose can be had before a project exists: `objective_walk_purpose(kind)`, `src/core/navigation_purpose.py:81`. Two exceptions, the last two rows: a hunt's mode, and the goals stored under a ProjectKind.
- Hunger would ask in `src/ai/goals/opening_steps.py`: forage 97, scavenge 133, settlement 246, remembered game 305, shop 182, work 191, search 346 (`next_search_target` already has a `usable` seam that `ground_walk.py:54` uses). The inn is chosen at `scorers.py:215`.
- Reopening (`src/strategy/experience_due.py:45`): tick due (100 oscillation, 50 bodies, 10 occupied), moved more than 5 tiles, or starving at a place that serves food.
  - **The "moved more than 5 tiles" rule matters:** a body that turns to another goal and walks away reopens the place at once.
- Project end after 4 give-ups: `src/systems/strategic_systems/blocker_lifecycle.py:185`. OCCUPIED never counts.

**The "26 + 9" hold.** `project_switch_rules.py:42-51` compares the candidate with `current.score + retention_margin`.
- For a project of a goal kind, `current.score` is **not** the stored one: `with_live_current_score` (`src/core/strategic.py:847`, called at `intelligence.py:1406`) puts in this pass's live value. ch04 line 384 says the same.
- So a scorer that returns 0 for a closed place drops the hold to the margin alone, with no further change. RAN in c: the join's live 31.0 fell to 29.9 as the bid did.
- Only adventure, contract and career projects keep a raw stored score. A closed value would have to enter there by itself.
- A lock (10 to 50 ticks, `intelligence.py:1228,1343,1373,1399`) still holds a new project.

## 5. The end of a hunt
- `src/engine/tactical.py:341-363`: above 10 decisions with no gain, and not adjacent, the body makes **one** STALEMATE_BREAK wander step. It sets no memory and ends no project (READ). In the walled scene this line is never reached (RAN, b).
- The hunt ends only when the quarry is gone, dead or no longer perceived: `src/engine/entity_target_objective.py:49-72` (READ).
- `opening_steps.py:139-153` `_chosen_prey` keeps the running quarry while it is prey, unless another takes less than half the way. `huntable_prey.py` asks hunger, diet, home range and strength, never whether there is a way.
- `hunger_way_closed` (`src/ai/goals/live_record_route.py:79`) answers None for a step with a target body, so nothing closes a hunt.
- So four things keep the hunter there: the count is lost at each give-up, the give-up is OCCUPIED, its mode is PURSUE or INTERCEPT, and no prey chooser reads it.
- The limits are in `data/content/movement/pursuit_settings.yaml`.

## 6. Search over harmful land
- `src/engine/search_cells.py:248` `next_search_target`: nearest unswept cell. It never asks the land (READ; RAN in d).
- Callers: hunger (`opening_steps.py:346`, no `rank`, no `usable`) and the explore walk (`ground_walk.py:54`, both).
- Hunger's search is priced, with stay 0 (`scorers.py:203`): only the next leg, at most 10 tiles along an axis. Against hunger of 58 or more that leaves well over 20 until the last few hp, so `leave_land` (20) cannot win.
- The price is a share of the hp **left**, so it grows only near death: 29.9 twenty ticks before the end.
- Helpers that exist: `land_harms`, `harms_more_than_here`, `harmless_tile_near` (`src/engine/rest_tile.py:157-183`), `hazard_rate` (`src/content_semantics/land_hazard.py:30`).

## 7. The five neighbours
- `src/engine/perceived_neighbours.py:44-91`: 100 / distance; +200 for a living enemy by faction (+500 sworn enemy, + grudge x 50); +300 for the current foe; a dead body x 0.1. Then the top 5.
- The bonus is by pair (RAN, x.py): man sees wolf **yes**; wolf sees man no; hare sees wolf **no**; hare sees goblin yes; goblin sees wolf no. So "a wild creature gets no bonus" is wrong for a person looking at a wolf.

| Capped caller | Needs predators in the five? |
|---|---|
| `domain/cognition.py:49` -> `tactical.py` `neighbors` | No for flight (`read_danger` is uncapped). It feeds `rest_in_place_update` and `pursue_objective` with `hostiles`; a predator is not in `hostiles` at any cap, as THREATENING and WARY are kept apart |
| the same call -> `AppraisalSystem` (emotions) | Possibly: fear is appraised from the five. Not run |
| `present_threat.py:165` `acting_threat_to` (holds back a pressing need) | Faction enemies only, which rank first. A wolf at a hare is never in it, cap or not |
| `scorers.py:271` combat engage | It looks for targets. An attacker of one's own side that is wild could be pushed out |
| `perceived_view.py:24` -> `intelligence.py:183,358` (concerns, lead check) | Faction enemies; they have the bonus |
| `danger_reports.py:208`, `quest_offer.py:40`, `quest_scorer.py:27` | Not for danger. A quest's wild quarry can be pushed out |
| `observability/run_ledger.py:445` | Report only |

Uncapped already: `danger_reading.py:72`, `threat_reading.py:107`, `present_threat.py:154`, `power_judgement.py:72`, `huntable_prey.py:34`, `rest_tile.py:89`, `tactical_hold.py:64`, `news.py:42`, `flight_end.py:51`.

## 8. Strict xfails that cite these tickets (RAN with `--runxfail`: 3 failed, 14 passed)
1. `tests/integration/observability/test_starving_wounded_merchant_eats_through_the_real_kernel.py:105` (NEED-WALK). Fails: `the pull goes to FORAGE (the next open way)`, line 113. This is a precondition, not the danger claim.
2. `tests/integration/observability/test_starving_subject_eats_past_a_hitter_left_behind_through_the_real_kernel.py:128` (NEED-WALK). Fails: `tick 19: the raider (1 tiles) is within its reach 1`, line 50. Also a precondition; its reason text says t24, now tick 19.
3. `tests/mechanic_scenarios/test_guild_join_through_kernel.py:204` (GIVE-UPS). Fails: `the hero never turned from the hall it cannot reach to the quest visit`, line 215. This is the claim itself.

No test cites the HUNT ticket. Its known limit is at `docs/mechanics/04_strategic_cognition.md:304`.

Tests 1 and 2 have **starving** bodies. The design lets a starving body go on, and adds no detours, so a goal price alone is not expected to turn them green (READ, a judgement).
