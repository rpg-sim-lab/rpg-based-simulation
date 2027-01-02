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

One sentence: a hungry body goes after the food its own senses tell it about, sticks with that choice while it is a good one, and goes back to where it last noticed game.

Shared plan of five tickets, one core: `src/ai/goals/opening_steps.py` (which food, which place) and `src/ai/goals/live_record_route.py` (when a running food goal is pointed elsewhere). One commit per ticket, in this order. The rulings are rpg-designer's of 2027-01-02; numbers are first values in data.

## 1. TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE

- A carcass shows food to a body when it holds at least one item that body can eat. `carcass_sign` takes the seeing body and asks the same diet test the meal asks (`corpse_meal`). The sign is written per body already, so nothing new is stored.
- The far-corner test of a mark (`is_partial_mark`, `src/engine/search_cells.py`) is used for centred cells too: a mark is full only when every corner of its cell lies inside the distance the probe asked.

## 2. TCK-20261209-A-SEARCH-TARGET-IS-KEPT-UNTIL-REACHED-OR-INVALID

- The search keeps the spot it walks to while that spot is unswept, still allowed (range, tier, and for a known place `_can_help_now`) and not reached. The spot is read from the current SEARCH objective's `target_position`; no new field.
- Order of a fresh choice: unchanged. Only a better KIND of target (food seen, prey, "game here") breaks a running one, because those are other steps or come first.
- `tests/helpers/search_observer.py`: STUCK skips a tick by SEARCH's own closed reason, not by the probe.

## 3. TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH

a. Noticing is the reach. `_hunt_step` looks as wide as the gate can perceive (the same outer bound the danger reading uses; `HUNT_RADIUS` goes, with its tuning rows). Every other condition stays: diet, hunger 40, can overcome, home range, nearest five.
b. A hunt is kept while its quarry is perceived. `entity_target_outcome` drops the 10 tiles for the objective of a hunt only; a fight, a contract and a report keep `ENTITY_TARGET_PERCEPTION_RADIUS`. The project is passed in; a hunt is a HUNGER project with `target_entity_id`.
c. The walk. Today `tactical.py` reads neighbours within 10 and the strike is proposed from that list only, so a hunter with a quarry at 14 stands still (scene, t16 to t36). The chosen quarry, when perceived, is added to what the comparison reads, so the same strike proposal leads the walk from farther off. No second way to walk, no new reflex. If adding it changes the danger reading, give the objective step the walk instead and say so in the investigation.
d. Prey's company. `uncapped_perceived` reads 10 tiles around the hunter, so the companions of a prey at 14 are not counted (scene: two companions, still "can win"). For judging a quarry the company read uses the same reach as the noticing. Both sides are counted over that reach. The rule who counts as company stays.
e. "Game here": one new class of known place.
   - Key: one constant id per body, so the newest overwrites. Fields: position and tick, as every `KnownPlace`; the sign is empty. Class name and prefix in `src/core/cognition.py`.
   - Written in `_known_places_write` on the place ticks, by a body that perceives prey it would hunt now (relation PREDATION, which holds diet, hunger and "can win"). Nearest one, its tile now.
   - Gone when: older than `game_here_ticks` (2,400, in `perception_settings.yaml`), worked out from its tick; or the body stands within the cell of it and perceives no such prey; or it perceives there only prey it now judges too strong.
   - Read by `_search_step` only, before rule 0: if it is in home range and its cell is unswept, go there. Then outward as today.
   - Not read by anything else. Every other reader of "all classes" (`ground_walk` compass, news, teaching, the checkpoint counts) is checked and leaves it out; it is no place to tell others about.
f. Living prey is one more thing to search for: `search_probe` gets a prey class for bodies whose diet takes meat. It may open a search, it never closes one that is open today. At night "any one class is enough" holds only from `search_night_hunger_line` on; below it as today. Ground where only some of its foods could be perceived gets the existing short night mark.

## 4. TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY

- One chooser, in `_hunt_step`: while a hunt runs and its quarry is still huntable, it stays, unless another prey takes LESS THAN HALF its travel time (`travel_ticks`, the walking clock). Never while the body swings, has the quarry in reach, or has already wounded it.
- `_route` gets one more re-point in its existing chain (`repoint_earn…`, `repoint_search…`): a running hunt whose chosen quarry differs is pointed at the new one. Same project, objective replaced, as the other two do.
- The fight goal that takes over a hunt close by (`combat_engage`) is not touched.

## 5. TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT

- From hunger 95 (`search_night_hunger_line`'s neighbour: the critical line hunger already has, one home, no new number) a tie is enough: prey as strong as itself counts as prey. Asked in one function read by both gates: the relation (`appraise`, can overcome) and `may_start_on`.
- All else stays: never its own kind, no forage for a meat eater, people do not eat people, as diet says. Below the line nothing changes.
- The ticket's time limit on a hunt is replaced by "a chase ends when it stops gaining" (delivered, divergence 2.361). "Prey easier to catch" is not built; it waits for a new count. Said in the ticket.

## Scope guards

- No meal change ("the meal goes on" waits for the eating action). No change of lodging or arrivals. No kind and no faction named in `src`. No random draw. No new saved field; the digest form must stay: if the new class changes it, stop and report.
- No pin re-recorded before the first differing tick is shown and named.
- Docs in the same change: Bible 02 (hunt reach), 04 (search, known places), divergences (number from rpg-planner), parity rows of hunting, search and known places.

## Risks

- More hunts mean more deaths of small prey. Watched in the daily report; not tuned here.
- Cost: a wider look only for a body whose hunger allows a hunt. Measured: time per tick before and after.

## Revert

One revert per commit; 3 needs 4 and 5 reverted first. Nothing saved has a new form.
