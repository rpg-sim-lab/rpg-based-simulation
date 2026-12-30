---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN
artifact_type: plan
date: 2026-12-30
tags: []
---

# Implementation Plan

## Summary
A body weighs how much health a flight would cost it. If the one after it is not slower, it expects one normal blow for each bar the pursuer fills on the way, and the chance to get away is its health left against that loss. This replaces the count of blows already taken. One behaviour: the chance to get away reads the paces.

## Changes after the designer's answer and the design check (2026-12-30). These win over the text below.
rpg-designer: only the worst pursuer counts; 20 tiles and 0.2 are the first values; blows count only after the foe has caught up. Design check: FIT_WITH_NOTES, changes 1 to 5, all accepted by rpg-designer.
1. **Blows on the way.** `o`, `f` = ticks a tile of the body and the foe; `way = flight_way_tiles x o`; `gap` = tiles by which the foe is short of its reach.
   - Foe faster: `floor((way - gap x o x f / (o - f)) / interval)`, at least 0.
   - Foe as fast: `floor(way / interval)` at gap 0, else 0.
   - Foe slower: at gap 0 `floor(min(way, (1 + inside) x o x f / (f - o)) / interval)`, with `inside` = tiles the body stands inside its reach; else 0.
2. **Gap.** 0 while the foe is on the body (`_on_me`), else Manhattan distance less `LegalityServiceV2.effective_attack_range(foe, state)`, at least 0. Never the bare ENGAGED standing.
3. **The foe's pace is its kind's pace.** A seen slowdown is not read: it would make the one who is winning run. It comes in on both sides at once with TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE. So `seen_pace` has no `slowdown_seen`. The limit goes into the law text: a weak body does not yet know that a limping foe cannot catch it. The body's own slowdown does count.
4. **One blow is always the guess by band.** The last hit is not read here: with two attackers it would swing the chance from hit to hit.
5. **A grudge** may now hold a brave body against one band stronger, because flight looks bad. Named in the PR.
6. **Added unit rows:** gap 0, 1 and 4 for an equal and a faster foe; pace just above and just below the foe's; a slower archer; two attackers who strike in turn (chance unchanged by who struck last); healthy equals: average bravery leaves, bravery 0.65 and more at caution 0.8 stands.
   Two more from rpg-designer: a fleeing body struck a moment ago, the foe two tiles behind, does not turn only because of the "on me" reading when it would have fled with the foe beside it; two bands weaker at chance 0.48 with full bravery, full stamina and a full grudge still flees (about 127 against 200).
7. **Added scene row:** a turned body whose foe steps off one tile and back changes its action at most once.
8. **Follow-up A:** no rule that friends yield. A tile is open when it is free or when today's push would really move the one on it; the bid and the walk ask the same function.

## As built in run 1
- `flight_loss(entity, state, fled, on_me, rules)`: `decide.py` hands over the ids of the bodies on it (`_on_me` stays there, so there is no import circle), and the state is needed for the foe's effective range.
- `blows_on_the_way(chase, interval, rules)`: the two paces, the gap and the tiles inside the reach come in one `Chase` record (the code health limit on parameters).
- `seen_pace(other)` takes no `slowdown_seen` (change 3).

## The rule
1. **Paces.** The body's own: `own_pace(entity)`. The foe's: its kind's ticks for a plain tile, times the slowdown of the states it is seen to hold. Both come out of the walking clock.
2. **Blows on the way.** Foe slower (its ticks a tile are more): 0. Else `floor(way tiles x own pace / interval)`. The interval is one bar at the ordinary speed: 11 ticks.
3. **One blow.** What this foe's share of the last hit took, if it was one of its attackers. Else `flight_blow_share x harm for the band gap x own largest health`. Never the foe's attack, health or readiness.
4. **Chance** = health left / (health left + blows x blow). It is 1 only when no blow is expected and is never 0 by the pace. No way out stays the one thing that makes it 0.
5. **Whose pace.** The bodies the flight is from that are engaged or closing; the one that would cost most counts. A body that is only near is not after it, so keeping away stays as it is.

Numbers in `decision_settings.yaml`: `flight_way_tiles: 20` (how far a body reckons it must get) and `flight_blow_share: 0.2` (the share of a fresh body's health a blow of a foe two or more bands stronger is expected to take). `flight_chance_lost_per_hit` goes. First values, not tuned.

| Body (person's pace), foe as fast, blow not felt | blows | chance: equal foe | two bands stronger |
|---|---|---|---|
| unhurt | 2 | 0.77 | 0.71 |
| just under 70%, injured | 3 | 0.61 | 0.53 |
| 55%, injured | 3 | 0.55 | 0.48 |
| 55%, pace effect off | 2 | 0.65 | 0.58 |
| 30%, injured | 3 | 0.40 | 0.33 |
| any, foe slower | 0 | 1 | 1 |

Reading it: with caution 1, bravery 0.5 and full stamina the strike weighs 0.55 against an equal and 0.15 against one two bands stronger. So the unhurt body leaves an equal, the badly hurt one turns at about half its health, and the one that cannot win still flees at 30%.

## Decisions taken
- **The count goes from the bid.** The hits already taken are in the health left. Its saved field `hits_since_fleeing` loses its only reader. Removing it changes the saved form and the digest scheme, so it is follow-up B, to ride with the next change that moves them.
- **A fixed way in tiles**, not the distance to the flight point: a corner is near and would look safe. In tiles, so that a slower body is longer on its way and takes more blows.
- **Not the sum of all pursuers:** the body's chance to win does not fall with their number, so a sum would make it stand against a pack. Disclosed.
- **The lead a body has is not counted.** An equally fast foe four tiles behind is expected to strike. The ruling says "not slower". Question 1 below.
- **The two older questions are follow-up A.** They ask where a body can go, this asks how fast; a game PR carries one behaviour.

## Steps

### Step 1 (run 1): the two readings
**Files:** `src/engine/walking_clock.py`, `src/engine/engagement_hold.py`, `tests/unit/engine/test_walking_clock.py`, `tests/unit/engine/test_engagement_hold.py`.
**Change:**
- `walking_clock.py:27-36`: move the last lines of `step_ticks` (base, load, wounds) into one private helper that both callers use. Add `seen_pace(other, *, slowdown_seen: bool) -> float`: the helper with the kind's ticks, load 1.0 and `held_pace(other)` when `slowdown_seen`, else no state. Docstring: what another body may know; it never asks the load.
- `engagement_hold.py:31-33`: add `attack_interval(readiness_speed: float = DEFAULT_READINESS_SPEED, recovery_scale: float = 1.0) -> int` with the existing formula; `longest_default_attack_interval()` returns `attack_interval(recovery_scale=MIN_RECOVERY_SCALE)`.
**Do NOT touch:** the results of `step_ticks`; `blow_choice._landing_tick`; the hold value 21.
**Verify:** new rows; all old rows of both files unchanged.

### Step 2 (run 1): the arithmetic and its numbers
**Files:** `src/core/decision_bids.py`, `src/content/schema.py`, `data/content/strategy/decision_settings.yaml`, `tests/unit/core/test_decision_bids.py`, `tests/unit/content/test_decision_settings.py`.
**Change:**
- `BidRules` and `DecisionSettingsDefinition`: `flight_chance_lost_per_hit` out; `flight_way_tiles` (> 0) and `flight_blow_share` (0 to 1) in. The loader copies the fields by itself (`decision_settings.py`).
- `BodyInputs.counted_hits` becomes `flight_loss: float = 0.0`: the health a flight is expected to cost, as a multiple of the health left.
- Pure functions: `expected_blow_share(band_gap, rules)` = `flight_blow_share x _harm_step`; `blows_on_the_way(own_pace, foe_pace, interval, rules)` = rule 2.
- `answer_bids:198-201`: `chance = 1 / (1 + body.flight_loss)`, 0 with no way out. The line that ignores the count when there is nobody to strike goes: flight then bids the whole danger at any chance above 0.
- `broken_checks` keeps its lines; its docstring says they are asked for a foe the body can outrun.
- Rewrite the comments of the yaml.
**Do NOT touch:** harm, win, resolve and caution numbers; `danger`; `choose`.
**Verify:** the rows of the table above; the rewritten guard rows.

### Step 3 (run 1): the engine fills it
**Files:** new `src/engine/decision/flight_loss.py`, `src/engine/decision/decide.py`, new `tests/unit/engine/decision/test_flight_loss.py`, `tests/unit/engine/decision/test_two_enemies.py`, `tests/unit/tactical/test_no_strike_on_sight_and_the_lethal_blow.py`, `registries/mechanisms.yaml`.
**Change:**
- `flight_loss(entity, fled, perceived, rules) -> float`: over the ENGAGED and CLOSING threats in `fled`, the largest `blows_on_the_way(own_pace(entity), seen_pace(t.body, slowdown_seen=perceived.gate.get(t.body.id, False)), attack_interval(), rules) x blow`, divided by the health left (at least 1). `blow` by rule 3: the entry of `last_hit_damages` at the foe's place in `last_hit_attackers`, when above 0, else `expected_blow_share(t.band_gap, rules) x max_hp`. `own_pace` is asked once.
- `decide.py:248` and `304-321`: `_body_inputs` takes the threats in place of their bodies and calls it; the lines on `fight_record` hits go. Compute it only when something is fled.
- Bind the new file under `tactical_decision` in `mechanisms.yaml` beside `flight_end.py`, and add it to the importer list in `test_decision_bids.py`.
**Do NOT touch:** `_can_step`, `retreat_destination`, `_to_get_clear_of`, `_on_me`, the `chance == 0.0` branch (it now means exactly "no way out"), `fight_record.py`, the trace row's shape.
**Verify:** `test_flight_loss.py`, all of `tests/unit/engine/decision`, the tuning-literal and layer tests.

### Step 4 (run 2): existing tests and scenes
**Files:** those that are red among the lists in `investigation.md` (at most about 15; hand back if more).
**Change:** first a run of every listed file on old and new code. For each red say which: it states the old rule (rewrite), its staging is no longer in the zone it names (move bravery, health or the foe's kind, never the claim), or a real defect (stop and report). `test_a_placed_body_is_as_cautious_as_its_profile.py` needs a bravery between the two weights again.
**Do NOT touch:** the data numbers, to make a scene green; the scenes named "should not move".
**Verify:** the listed files, collected equals run.

### Step 5 (run 3): the scene, law text, divergence
**Files:** new `tests/mechanic_scenarios/test_a_slowed_body_turns_to_fight_sooner.py`, `docs/mechanics/04_strategic_cognition.md` (the "Flight weight" line, "So a weaker body with a way out flees", "Limits"), `docs/core/state.md:74` (the count has no reader until follow-up B), `docs/guidelines/intentional_divergences.md` (next free number, class Intentional Gameplay Change), the ticket.
**Verify:** `test_plan.md`, "Scene".

## Scope Guards
No change to where a body flees, to who counts as a threat, to the danger number, to the chance to win, to movement or combat. No saved field. No kind, role or state name in code. No row in the frozen tuning-literal baseline. No reading of the foe's load, health, readiness, attack or task.

## Dependency Map
1 and 2 are independent; 3 needs both; 4 needs 3; 5 needs 4. **Three worker runs**, about 14, up to 15 and 5 files.

## How the later changes fit
- **Running (TCK-20261228-RUNNING-COSTS-BREATH).** Its `Gait` factor goes into the same `step_ticks` helper, so `own_pace` and `seen_pace` get the same argument and `flight_loss` passes the gait a flight would use; the species' `run_factor` is part of the kind's ordinary pace. "Out of breath" is a held state, so it slows the body's own pace and is seen on a foe by `held_pace` with no change here. The rule does not reckon with breath running out on the way.
- **The swing (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING).** Only the interval passed to `blows_on_the_way` changes: bar plus the time to catch up after standing, about 28 ticks for a wolf after a walking person. Its planned one function for the time between two blows is `attack_interval` of step 1. An equally fast pursuer then falls behind at each swing; that ticket must say what it still counts, or the chance goes back to 1.
- **The estimate of a fight (TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE).** It changes the body's own side (chance to win), not this one. If a believed size of the foe's blow is built, it replaces the unfelt branch of rule 3 and `flight_blow_share` goes.

## Follow-up tickets (to file)
**A. A body with a free step beside it is not cornered** (standard, strategy, P3). Takes the two "Also" paragraphs and the last acceptance criterion of this ticket.
- One question for the world's edge, wall, water and bodies: is there a step onto a neighbour tile that brings the body farther from the nearest one on it, or not nearer with open ground behind it (from that tile a point out of its reach exists)?
- It replaces `_can_step` plus "straight away only", and `flight_from` walks the tile the bid found, so bid and walk agree. The way home stays the last choice.
- A tile held by a body that movement would push aside counts as open. Today priority decides that (`movement.py:270-289`), not friendship: rpg-designer rules first whether friends yield to one who flees.
- Files: `tactical_destinations.py`, `decide.py`, `tactical_avoid.py`, units, one scene (last row, true corner, wall, water, friend; two kinds). The daily run counts bodies held in by their own side.
- Out: taking cover, paces.

**B. The count of blows since fleeing leaves the saved form** (hotfix, engine, P3): `fight.py`, `fight_record.py`, `checkpoint_fields.py`, `REMOVED_FIELDS`, `docs/core/state.md`, its tests, digest scheme. With the next change of the saved form.

## Acceptance Criteria Map
| AC from ticket | Step | Verified by |
|---|---|---|
| Two kinds, injured body turns sooner than unhurt; control with pace off | 1 to 3, 5 | scene, rows 1 to 3 |
| An injured body that cannot win still flees | 2, 3, 5 | unit table, scene row 4 |
| A healthy body facing an injured foe weighs flight no lower | 1, 3 | `test_flight_loss.py`: chance 1 |
| Last row, corner, wall, water, friend | follow-up A | the criterion moves with it; edit the ticket before the start |

## Known limits
- Healthy equals of one pace stand sooner than before, above all in a fight they chose; a chosen fight or a grudge can now hold against a stronger foe when flight looks bad.
- A foe's blow never felt is guessed from its band only. A blow felt long ago still counts while it is the last hit.
- Several pursuers count as the worst one. The bar a pursuer already holds is not counted.
- A slightly slower pursuer counts as no danger on the way, though it may strike once at the start.
- SimQ does not see the chance; it is in the reflex trace row only.

## Unresolved Questions (rpg-designer; the default is built if there is no answer)
1. An equally fast foe that is not beside the body yet: count blows (default, as ruled), or only from where it would catch up?
2. Several pursuers: the worst one (default)?
3. First values 20 tiles and 0.2: is "an unhurt body flees an equal, turns at about half its health" the wanted picture?
4. Follow-up A: does a friend yield to a fleeing body?

## Revert Path
Revert the PR. Data and code go together; no saved form changes.
