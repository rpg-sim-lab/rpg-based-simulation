---
artifact_type: plan
ticket_id: TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
status: active
layer: ai
authority: P1
audience: agent
phase: open
date: 2027-01-02
tags: []
---

# Plan: known danger and known failure lower a goal

One plan for four tickets: TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (N), TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE (G), TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS (H), TCK-20270102-A-BODY-FINDS-ITS-WAY-OFF-WIDE-HARMFUL-LAND (L).
In one sentence: a creature weighs the danger it knows of and its own failures before it sets out.
Facts and proofs: investigation.md. Design: rpg-designer, part C and C.3 of 2027-01-02, and his four answers of the same day (built into steps 1, 2 and 5).

## Builds on
- The land price: `price_land`, `land_cost`, its 80 (`health_weight`) and its goal rows.
- `read_danger` (who would act against me, and how strong), the danger reports, `huntable_prey`.
- The give-up memory: `destination_suppressed`, `due_reason`, `objective_walk_purpose`, the limit of 4.
- `next_search_target` with its `rank` and `usable`; `harmless_tile_near`, `hazard_rate`.

## Adds to it
1. (N) The price of a way is land plus known danger, together at most 80.
2. (N) A report about a foe that struck the body itself, that it fled from, or that made it turn back, and a price that falls with the report's age.
3. (G) The goals that do not yet ask whether a place is given up now ask it.
4. (H) A walk blocked by its own quarry counts as a failure, not as waiting.
5. (L) A hunger search takes calm ground before harmful ground.

## Its own
Two numbers in data: the share of health by strength (0.1 / 0.5 / 1) and the distance (5 tiles). One pure function for the danger of a way. No new durable record, no random draw.

## Steps

### Step 1. The price of danger (N)
- New `src/engine/danger_cost.py`, `danger_cost(entity, state, target) -> float`: 80 (read from the land's setting) x share x freshness, for the WORST known danger only.
- Known: every threat of `read_danger`, except a body this one would hunt (`huntable_prey`) and the goal's own target; and every report, through a new reader function in `danger_reports.py` (the architecture test allows no other place).
- Share from `band_gap`: own band higher 0.1, equal 0.5, lower 1. A report with a known source: `judge_power`. With no source: 0.5.
- Freshness: 1 when perceived; a report falls evenly from 1 at `last_tick` to 0 at the end of its life. Worked out, never stored. A perceived source replaces its report.
- It counts when the straight way (the same way as `land_cost`, but to its end) or the place comes within 5 tiles of the danger, AND nearer than the body stands now. So a way that leads away from a foe costs nothing. This second condition is mine: without it, every goal of a body near a foe has the same price.
- `price_land` becomes the one place for both: price = min(80, land + danger). `GoalScore` keeps land and danger apart for the trace.
- Not priced: a flight, leave_land, social (as today), and a fight against that same enemy, also when the goal points at the REPORT's place without a target id (scorers.py:300-328).
- Floor: a need past its own critical line (hunger 95 and its like, read from the needs' data) is never priced below the winner floor of 20, for land and danger alike. No goal kind is named in code.
- Curiosity's own 20 tiles go: the scorer branch, both settings, `feared_places`, the line in ch04, the test. Its reach must not change otherwise.

### Step 2. What is remembered (N)
- The body keeps the same kind of report with ITSELF as the affected one, at the place where the foe was last perceived, in three cases: the foe struck it; it fled from the foe; a goal of it was lost or ended while the price of that PERCEIVED foe counted in it. Not for every foe in view.
- The third case keeps the merchant from setting out again once the foe is out of sight. `DangerReportPhase` stays the one writer, so the phase must be able to see that fact. The implementer names how before coding: the typed record of the decision, or a pure recomputation. No hidden side channel.
- Such a report only feeds the price: no cry, no answering step, no help for others, no flight, no wake-up. It never pushes out the report the body is answering (`_acted_on`; one unit row).
- The life is read from `danger_report_forget_ticks`; the number is not written a second time.

### Step 3. Given-up places (G), ruling points 1 to 5 and 8
- One helper beside `destination_suppressed`: "is this place closed to a goal of this kind", purpose from `objective_walk_purpose(kind)`. OCCUPIED records do not count.
- Asked by guild_join, guild visit, harvesting, town_return, quest, strength; by hunger's forage, scavenge, settlement, remembered game, shop, work, search and inn; and by sleep and recover at an inn bed.
- A scorer with several places takes the next one. A need with no other place keeps its value and reports no open step. A plain want with no other place bids 0.
- The running project is compared at its live value (already so for goal kinds; prove it). Adventure, contract and career keep their stored score: out of scope, named as a limit.
- Known limit: walking more than 5 tiles away reopens the place. Count in the proof how often a body comes back; the 600-tick window stays dropped unless the count shows the need.

### Step 4. A hunt that cannot reach its prey (H)
- The give-up of a PURSUE or INTERCEPT walk whose target tile is held by the quarry ITSELF gets the cause of a blocked way, not OCCUPIED. Another body on the tile stays OCCUPIED.
- `_chosen_prey` and `huntable_prey`'s callers ask the gate for the prey's tile with the hunt's purpose. Prey that moves more than a tile from that place is open again by the gate's own rule.
- A hunt also ends when its quarry is no longer prey for this body (company, strength) and the body is not in a running fight.
- Then hunger takes its next way: other prey, food, search. The ticket asked for the chase's own no-gain count; the proof shows that it never gets there (3 of 10), because each give-up ends the task. The give-up count that exists is used, and no second one is made.

### Step 5. Harmful land in a search (L)
- Hungry: cells whose ground does not harm this body come first, by what it perceives or knows. A harmful cell only when the way there and back to calm land takes less health than it has, by the land price's own estimate (`land_cost`'s lost health). With no such cell left it does what a fed body does. Past the critical line of hunger it may still go.
- Fed, or no cell left (`leave_land` with no calm tile in reach): the nearest calm place it knows; else the way that hurts less; else straight on, in a direction from the seeded draw. Blocked, it turns ONCE to the freer side and keeps that direction, so it never swings back and forth.
- The direction must not become a new saved field without need: first see whether the held goal's own target carries it from leg to leg.

### Step 6. Law, divergence, events
- ch04: the price of a way, what is remembered, given-up places, the end of a hunt, search and bad land; the limits that go and those that stay. Divergence 2.386. Parity rows.
- Events on change only: `hunt_ended` gets the reasons unreachable and no_longer_prey; a goal that lost its win to the danger price records `goal_held_back_by_danger`. Common-sense weight or listed as unscored.

## Proofs (real kernel, one control each, tests/mechanic_scenarios)
1. Curious and starving human, goblin near the way: one stays, one goes. Control: no enemy. Also a goblin and a wolf as the walker (kinds).
2. The curious one in 800 ticks: sets out at most twice (today 12). Control: no goblin, goes at once. A fed body does not stay home all day for one old report.
3. Equal, weaker, stronger enemy: the price 40, 8, 80.
4. Town defence: who goes to help today still goes.
5. Walled hare: left for the open hare, or for a search. Control: one opening, killed.
6. Prey that gains strong company is let go; a hunter in a fight does not let go.
7. Walled guild hall: not taken again while its record is not due; the strict xfail passes, its marker goes. Walled thicket: the open one is eaten from.
8. Hungry wolf on harmful land with calm land 8 tiles off: alive. Control: harmless land, same positions as today. Fed wolf 40 tiles from calm land: reaches it, or dies on the way and not standing still.
9. Hunger 95 or more on priced ground: bids at least 20 and goes.
10. No danger known and no give-up: bids equal to main, bit for bit.
The two strict xfails of starving bodies (merchant, worker) stay: there is no way round yet. Named in the PR, tests unchanged.

## Shared with other work
rpg-planner changes power_judgement, decision/danger_reading, appraisal (can_overcome, strong_enough_to_stand), ai/personality and the combat posture next. This plan only reads them.

## Dropped
Predators pushed out of the five neighbours: no such fault when a body decides to flee (same behaviour with the cap lifted).

## Risks
- Fewer errands everywhere: compare three worlds, three seeds, for deaths, hunger, errands, goals given up because of danger per kind and day, and stands over 200 ticks.
- Cost per tick: `read_danger` once per decision, not once per goal.
