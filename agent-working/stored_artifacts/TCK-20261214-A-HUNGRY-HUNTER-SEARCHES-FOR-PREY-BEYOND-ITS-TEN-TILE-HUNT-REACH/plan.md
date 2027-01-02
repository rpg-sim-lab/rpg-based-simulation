---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
artifact_type: plan
date: 2027-01-02
tags: []
---

# Plan

One sentence: a hungry body goes after the food its own senses tell it about, changes it only for a much better one, and goes back to where it last noticed game.

Shared plan of four tickets, one core: `src/ai/goals/opening_steps.py` (which food, which place) and `src/ai/goals/live_record_route.py` (when a running food goal is pointed elsewhere). One commit per ticket, in this order. The rulings are rpg-designer's of 2027-01-02; numbers are first values in data.

## What it is made of

**Builds on** (used as they are): the perception gate (who notices whom), `relation` and its power judgement (is this prey, can I take it), the known-places memory and its writer, the search by cells, `way_in_range` (home range), the objective step that walks to a target, the run of projects and objectives, the early wake of the strategic pass.

**Adds to it** (the general part goes into the shared system):
- perception: `uncapped_perceived` takes a radius, the gate says how far a body can notice at most;
- known places: one more class, a place where something was last seen, with its own forgetting;
- search: one more kind of food to look for;
- diet: `first_meal`, the one test "is there food here that this body can eat", used by every place that asks it;
- projects: a running objective can be pointed at a better target of the same kind, the old one is closed as failed.

**Its own** (really different): `huntable_prey`, because only a hunt asks for prey while hungry and inside the home range; and the rule that a starving hunter dares an equal, because only hunger changes what a body risks for food.

## 1. TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE

- A carcass shows food to a body when it holds at least one item that body can eat. `carcass_sign` takes the seeing body and asks the same diet test the meal asks (`corpse_meal`). The sign is written per body already, so nothing new is stored.
- The far-corner test of a mark (`is_partial_mark`, `src/engine/search_cells.py`) is used for centred cells too: a mark is full only when every corner of its cell lies inside the distance the probe asked.

## 2. TCK-20261209-A-SEARCH-TARGET-IS-KEPT-UNTIL-REACHED-OR-INVALID

Not built: a count shows that searches no longer flip between targets. The ticket is closed with the numbers.

## 3. TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH

a. Noticing is the reach. One pure function in `src/engine`, "the huntable prey this body perceives" (relation PREDATION, hunger allows a hunt, home range), nearest first. `_hunt_step`, the wake-up (c) and the writer (e) read it. Its outer bound is worked out from the perception settings (the distance past which the gate can never say yes, 20 tiles today), not a new literal; `HUNT_RADIUS` goes, with its tuning rows. Prey is filtered out of the uncapped set first and the nearest is taken then, because the cap of five goes by how much a body stands out, not by distance. Only a body whose hunger allows a hunt (40) pays for the wide look.
b. A hunt is kept while its quarry is perceived. `entity_target_outcome` drops the 10 tiles for the objective of a hunt only (`same_kind(project, GoalKind.HUNGER)` with a `target_entity_id`); a fight, a contract and a report keep `ENTITY_TARGET_PERCEPTION_RADIUS`. Both callers in src have the project.
c. Waking in time. The objective step already walks to a perceived quarry at any distance, so no walk is added and `tactical.py` is not changed. The hunter stands because its hunt is written after that tick's turn and it then waits ten ticks: `sights_a_fight` (`src/ai/goals/present_threat.py`) wakes a body only for what is within 10. It also asks for huntable prey within the hunt's reach, from hunger 40 on. The quarry is NOT added to the danger reading: that would feed the threat list and flight.
d. Prey's company. `uncapped_perceived` takes an optional radius; the default stays 10 for its other readers. The function in (a) passes the wide set to `relation(..., perceived=)`, so companions of both sides are counted over the hunt's reach.
e. Where it last saw game: a new class of known place with a neutral name and prefix, `sighting:prey`.
   - Key: one constant id per body, so the newest overwrites. Position and tick as every `KnownPlace`, empty sign. Home: `src/core/cognition.py` and `_known_places_write`.
   - Written on the place ticks for the nearest prey of (a).
   - Gone, by a rule of its own (`gone_places` never drops such a class), applied only when it was not rewritten this tick: older than `prey_sighting_ticks` (2,400, `perception_settings.yaml`), worked out from its tick; or the body stands at it and perceives no such prey, or only prey it now judges too strong.
   - Read by `_search_step` only, before rule 0: in home range, and its cell not searched AFTER the sighting (a mark older than the sighting does not count).
   - `ground_walk.py` (compass) leaves it out. `checkpoint_fields.py` must include it: it upgrades saved records. News, errand, curiosity and the API already pick their classes; one test holds them to it. No new saved field; the hash is unchanged while none is held.
   - Moving prey rewrites it every five ticks: the cost is measured.
f. Living prey is one more thing to search for: a prey class for bodies whose diet takes meat. A commit of its own. NOT in the default of `search_probe` (errands and told places ask it too): `food_search_probe` and `_walk_sight` both pass it, or a search opens that never marks ground. It may open a search, it never closes one that is open today. At night "any one class is enough" holds only from `search_night_hunger_line` on; below it as today. Ground where only some of its foods could be perceived gets the existing short night mark.

## 4. TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY

- One chooser, in `_hunt_step`: while a hunt runs and its quarry is still huntable, it stays, unless another prey takes LESS THAN HALF its travel time (`travel_ticks`, the walking clock). Never while the body swings, has the quarry in reach, or has already wounded it.
- `_route` gets one more re-point in its existing chain: for the current HUNGER project with a `target_entity_id` and a HUNT candidate at another body. Same project, objective replaced. The dropped quarry's objective ends FAILED, not RESOLVED (`repoint_to_consume` says RESOLVED), so the count of hunts by their end stays true.
- The fight goal that takes over a hunt close by (`combat_engage`) is not touched.

## 5. TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT

- One function in `src/engine/appraisal.py`, beside `strong_enough_to_stand`: true when the band gap is above 0, or is 0 with hunger at `STARVING_LINE` (`need_lines.py`, 95) and this body can eat the other. The diet test keeps a starving plant eater from starting on a wolf. Read by `appraise` and by `may_start_on`; `can_overcome` itself stays, WARY reads it.
- The other body's own reading of the hunter does not change. It may strike back and has a reason to fight, as all prey has: both are tested.
- All else stays: never its own kind, no forage for a meat eater, people do not eat people, as diet says. Below the line nothing changes.
- The ticket's time limit on a hunt is replaced by "a chase ends when it stops gaining" (delivered, divergence 2.361). "Prey easier to catch" is not built; it waits for a new count. Said in the ticket.

## Seams (functions called from outside their module)
- `huntable_prey(entity, state) -> tuple of bodies` (src/engine/huntable_prey.py): who this body would hunt now, nearest first. Callers: the HUNT step, the sighting writer, the wake.
- `hungry_enough_to_hunt(entity) -> bool` (huntable_prey.py): the one hunger line for hunting, reading and dropping a sighting. `PerceptionGate.sight_bound(entity)`: the farthest this body's senses can reach.
- `uncapped_perceived(subject, state, radius=DEFAULT_RADIUS)` (perceived_neighbours.py): existing function, the reach is now an argument.
- `strong_enough_to_start(entity, other, state, perceived=None, band_gap=None) -> bool` (appraisal.py): may a body go after another unprovoked. Callers: `appraise`, `may_start_on`.
- `first_meal(eater, stacks)` (appraisal.py): the first stack a body can eat, one copy for the carcass sign and the feeding step.
- `body_presence_signals(activity, alive)` (perception_signals.py): what a body gives off, one copy for carcass, sleeper and prey.
- `search_probe(..., living_prey=False)` and `carcass_sign(settings, corpse, body)` (known_places.py): existing functions, one argument more.
- `repoint_hunt_to_nearer(entity, existing, best_candidate)` (live_record_route.py): a running hunt takes the chosen prey.
- Known place `sighting:prey` (`PREY_SIGHTING_ID`): one per body, newest overwrites; written by the known-places phase, read by the food search only. Used by one need today; its class and id name no hunter. The named next user is TCK-20261226-A-WOLF-HUNTS-LARGER-PREY-WITH-ITS-PACK-OR-LEAVES-FOR-NEW-LAND (ruling of 2027-01-02).

## 6. After the finished-diff review (2027-01-02)
- A sighting is read and dropped on one condition: the body is hungry enough to hunt. Below that line a search passes it by.
- It is dropped when the body has come within `search_mark_tiles` of it on a perception tick and perceives nothing it would hunt, so a tile somebody stands on does not hold the search.
- A body that can search only for living game gets TOO_DARK at night, so its search ends.
- The prey function is not cached within a tick: the whole-world runs show no slower tick.

## Scope guards

- No meal change ("the meal goes on" waits for the eating action). No change of lodging or arrivals. No kind and no faction named in `src`. No random draw. No new saved field; the digest form must stay: if the new class changes it, stop and report.
- No pin re-recorded before the first differing tick is shown and named.
- Docs in the same change: Bible 02 (hunt reach), 04 (search, known places), divergences (number from rpg-planner), parity rows of hunting, search and known places.

## Risks

- More hunts mean more deaths of small prey. Watched in the daily report; not tuned here.
- Cost: a wider look only for a body whose hunger allows a hunt. Measured: time per tick before and after.

## Revert

One revert per commit; 3 needs 4 and 5 reverted first. Nothing saved has a new form.
