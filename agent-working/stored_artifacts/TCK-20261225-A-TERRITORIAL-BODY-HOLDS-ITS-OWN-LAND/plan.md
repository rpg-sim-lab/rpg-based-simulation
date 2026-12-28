---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND
artifact_type: plan
date: 2026-12-25
tags: [cognition]
---

# Plan: a territorial body holds its own land

Plan only. Design: `docs/plans/systemic_world/own_land_goal_design.md` with its rulings. Source read at bb07d6b01 (scored brain PR 2 branch); nothing run.
Code starts after the scored brain's second PR, the removal of the region goal (#1352) and "go to a known place". Names are re-read on the tree of the day.

## Two things the design did not know
1. **Placed bodies carry no drive profile.** Only the birth and spawner factory writes `drive_profile_id`; the compiler writes `archetype_id` only. A wolf placed at world start reads a territory drive of zero.
   - Proposed: one function reads the body's `drive_profile_id` first (births carry it and no `archetype_id`) and otherwise the profile of its `archetype_id`. No compiler change.
   - `caution_safety` still reads only the property, so placed wolves get their territory drive but no drive safety. Disclose.
   - Rejected: writing the profile ids in the compiler. It would also give every placed body a need profile, which changes hunger rates. That is its own change.
   - The drive is read alone, not through `resolve_pressures`, which takes the larger of need and drive.
2. **The goblin and orc row misses the warchief.** `orc_warchief` has `disciplined_protector`, not `opportunistic_raider`. The follow-up PR must say so; this PR does nothing about it.

## The one place for "is this on my land?"
New module `src/engine/own_land.py`, pure reads:
- `territory_drive(body) -> float`: from data, through the archetype.
- `land_of(body) -> (home, radius) | None`: None without a home, a territory drive above zero, or a radius for its size word.
- `is_on_own_land(body, position) -> bool`: tile distance to home at most the radius. Manhattan, as the other reach tests (to confirm on the tree of the day).
- `land_feeds(body, tick) -> bool`: the last-fed tick is less than the leave-after time old.
- `aim_point(body, tick)`: the ring point of the period; the scorer and the completion check both use it.
- `after_meal(state, body, position) -> (navigation write, event) | None`: the whole move rule. Slice 7 replaces it here, in one place.

Readers in this PR: the goal scorer, the goal's completion check, the meal writer. Later: slice 5's "hold my land" aim, and the intruder rule (below). Nothing else computes a distance to home.

## Data
A new file `data/content/living/own_land.yaml` with a typed, validated loader in `src/content/`:
radius by size word (small 8, medium 15, large 25), rounds points (8), point period (300 ticks), ring share (2/3), leave-after (2 days, converted with `TICKS_PER_DAY`), bid base (20), bid per territory drive (15), arrival distance.
The size word, `keeps_a_home` and the leash do not change. A missing size row is refused at load.

## Durable state
One new field beside the home: `NavigationComponent.home_fed_tick: int | None`, absent meaning "never set, counts from tick 0".
- Set where a home is given after tick 0 (births, spawner, generator) to that tick; compiled homes leave it absent.
- Changed only by an accepted meal. A moved home sets `home_position` and `home_fed_tick` together, through two new `NavigationUpdate` fields.
- Touch list: update merge and empty check, navigation patch, `_fast_replace_navigation`, canonical dict (omitted while absent, so old hashes stand), checkpoint field rule.
- Lifecycle: lives and dies with the body. Old saves load with it absent: their first off-land meal after day 2 of the world can move the home. Disclose.

## The one place a meal writes it
All meals are `ResourceTransferIntent(transfer_kind="EAT")` (carried food, a carcass, a bought meal; grazing is harvest then carried food).
The write goes in `ResourceTransactionSystem.resolve_all` (`src/engine/economy.py`), in the per-body finishing step after both commit loops (independent and grouped), fed by one "an eat was accepted" flag set by both. Not in the per-intent or per-effect notes: one covers only independent intents, the other also runs in trials.

The writer only reports an accepted meal to `own_land.after_meal` and merges what it returns into any navigation update the body already has in `resolve_all`. The position is the body's pre-tick position in `state`, the one the meal was checked from.

The rule in `after_meal`, only for a body with `land_of`:
- meal on the land: `home_fed_tick = tick`.
- meal off the land, `not land_feeds`, and the region is not a settlement (`known_places.is_settlement`): home = that position, `home_fed_tick = tick`, event.
- anything else: no write. A refused meal never reaches the step.

## Other readers of a moved home
- `known_places._homed_places`: the food a homed body starts out knowing is read around its home. Test what a moved home does to known food.
- `newborn_home`: young born after a move inherit the new home. Intended.
- `scorers._uses_town`: check its use of the home.
- The leash readers: inert at radius 0; unchanged.

## Typed event
World event category `HOME_MOVED`: subject the body, payload `old_x, old_y, new_x, new_y, reason` (`land_not_feeding`). Added to the run ledger's counted categories so the daily run can count it. A change of home with no event is a test failure.

## The goal
- `GoalKind.OWN_LAND`, scorer `src/ai/goals/own_land_scorer.py`, registered like the others. No kind or species is named.
- Aim point: eight points on a ring at two thirds of the radius; index `(tick // 300 + body id) % 8`. Stored nowhere, drawn nowhere. A point the body has given up on or cannot stand on is skipped to the next.
- Bids `20 + 15 x drive` when off the land or farther than the arrival distance from the aim point; otherwise no bid. Floor and danger unchanged.
- Arrival completes the goal (a new per-kind completion check; a reach-location project does not end by itself today).
- Walking is "go to a known place" with the aim point as target. **Seam, not planned here:** that mechanism does not exist yet; if it takes only known places, the home is one and the ring points need its help. Settled when it lands.
- A consequence of storing nothing: a body moved off its point inside the same 300 ticks (a hunt, a flight) is called back to it. This is intended by the design's "off its land or not yet there"; said so the reviewer can object.

## Seams named, not planned
- Goblin and orc row: a territory drive in the raider profile; data only, plus its own tests.
- Intruder rule: asks `is_on_own_land(observer, other position)` for wild animals. It must choose by the kind of observer, not by whether it has land: after the goblin row a camp has land too, and a people's ground is its faction's region.
- The goblin row also lets camps move to their last meal; that PR says so.

## Tests
Real kernel (`run_scenario`, staged, each with its control), all of the design's eight:
1. fed wolf visits at least four points in a day and stays on its land; control: drive removed, it stands.
2. wolf 30 tiles out, fed and safe, comes home.
3. hungry wolf hunts off its land and is not pulled back before it has eaten.
4. barren land: after 2 days a meal elsewhere moves the home and the rounds follow; control: after 1 day nothing moves. Both a carried meal and a carcass.
5. meal inside a settlement never moves a home.
6. spider, data only, small radius.
7. small plant eater (home, no territory drive) unchanged.
8. danger during the rounds: flees or fights as before.
Also real kernel: a **compiled** wolf (not a factory-built one) and a **newborn** wolf get the goal; what a body knows of food after its home moves; a refused meal writes nothing; a moved home survives save and restore.
Unit: `own_land` boundaries (radius edge, no home, no drive, unknown size), the data loader, canonical hash unchanged for bodies without the field.
Not verified yet: that a compiled world has a swamp troll (none found in the population data) or a slime archetype (none found). The design names both kinds; this PR claims wolf and spider only.

## Also in this PR
Bible 04 section, a `registries/mechanisms.yaml` entry (none owns territory or home today), known-limits line.

## Watch (PR body)
Wolves stay around their land and walk rounds; more meetings and fights near the den. Wrong if: a wolf is held from eating or fleeing by its land, homes move many times a day, or wolf hunger deaths rise a lot.

## Revert
Revert the merge commit. A save made after it carries `home_fed_tick`; the old code ignores unknown fields only if the loader allows it (to check).

## Open for rpg-planner
1. Drive: property first, then archetype (proposed, and the design-fit reply agrees), or profile ids written by the compiler.
2. The call-back to the aim point inside one period: accept (design-fit agrees; no new fact).

## Design-fit reply (architecture-reviewer, on 01a7cbc48)
FIT, no coupling. Four fixes before code, all taken above: drive through the property first; the move rule out of the economy code into `after_meal`; the other readers of a moved home; the aim point in `own_land`.

## Changes after reading the merged scored brain (rpg-planner ruling, 2026-12-26)
These replace the matching lines above. No new stored field and no new shared mechanism, so no new design-fit.
1. **No "arrival distance" value.** Arrival is `src/core/arrival.has_arrived`, the rule the walk itself uses. A larger value would end the goal early; a smaller one cannot be reached.
2. **No "go to a known place".** The ordinary reach-location walk, with a constant objective target and the aim point as its position. The record follows a moved aim through the existing list of objectives whose position moves (`live_record_route`), now one named set; without this a given-up point is never skipped. Arrival reads the objective's recorded position.
3. **A time-of-day row for the goal** (`activity_settings.yaml`, active 1.0, rest 0.2, as other errands): the loader refuses an unlisted goal kind. A night animal's rounds are weak by day.
Also: the boredom tax applies to this goal as to any other.
