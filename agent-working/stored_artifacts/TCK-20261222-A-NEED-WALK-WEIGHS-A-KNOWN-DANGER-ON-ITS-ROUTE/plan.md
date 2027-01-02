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
Facts and proofs: investigation.md. Design: rpg-designer, part C and C.3 of 2027-01-02, (copy: .claude/handover/drafts/ubuntu-designs-hunt-rest-danger-2027-01-02.md) and his four answers of the same day (built into steps 1, 2 and 5).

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
Two numbers in data: the share of health by strength (0.1 / 0.5 / 1) and the distance (5 tiles). One pure function for the danger of a way, and one new kind in the existing danger report. No new durable record. One seeded draw (the direction out of wide bad land).

## Order of building
Two stages on one branch, each measured by itself: first G and L, then H (its points 1 to 3 together, after the owner's answer), then N. N moves every errand, so mixed with the others nobody could tell which part cost them. If N misses its proofs, stage one ships alone.

## Seams (functions called from outside their module; no name holds a kind or a use)
- `danger_cost.danger_on_way(entity, state, dangers, target) -> float` (called by the price)
- `danger_cost.priced_dangers(entity, state) -> tuple[PricedDanger, ...]`: once per decision, each marked as perceived now or remembered, so that a report never renews itself (the price, and the report phase through a passed-in function)
- `danger_reports.remembered_foes(entity, tick) -> tuple[RememberedFoe, ...]`: place, source, age share
- `land_cost.health_lost_on_way(entity, state, target, stay, limit) -> float`, cut out of `land_cost`, which keeps its name, its 10 tiles and its result; step 5 asks for the whole way
- `straight_way.tiles(start, end, limit) -> Iterator[Tile]`: the way `land_cost` walks today, shared by land and danger
- `destination_suppression.given_up(entity, pos, tick, kind, modes) -> bool`: `destination_suppressed` for a goal kind before its project exists, without OCCUPIED records
- `rest_tile.ground_harms(entity, state, tile) -> bool`: the private question of today, made the one seam for the search, the explore walk and leave_land
- `rest_tile.way_off_bad_land(entity, state) -> Tile | None` (leave_land)
Planned later users: biomes (health lost on a way, way off bad land), a home to rest in (given_up, priced_dangers).

## Steps

### Step 1. The price of danger (N)
- New `src/engine/danger_cost.py`, the functions named under Seams. The price: 80 (read from the land's setting) x share x freshness, for the WORST known danger only.
- Known: every threat of `read_danger`, except a body this one would hunt (`huntable_prey`) and the goal's own target; and every report, through a new reader function in `danger_reports.py` (the architecture test allows no other place).
- Share from `band_gap`: own band higher 0.1, equal 0.5, lower 1. A report with a known source: `judge_power`. With no source: 0.5.
- Freshness: 1 when perceived; a report falls evenly from 1 at `last_tick` to 0 at the end of its life. Worked out, never stored. A perceived source replaces its report.
- It counts when the straight way (the same way as `land_cost`, but to its end) or the place comes within 5 tiles of the danger, and the way comes strictly nearer to it than the body stands now. The PLACE itself counts when it is within 5 tiles and NOT FARTHER than the body stands now: a bed 3 tiles from a foe is dear to a body that is 3 tiles away too. A way that leads off costs nothing.
- `price_land` becomes the one place for both: price = min(80, land + danger). `GoalScore` keeps land and danger apart for the trace.
- Not priced: a flight, leave_land, social (as today), and a fight against that same enemy, also when the goal points at the REPORT's place without a target id (scorers.py:300-328).
- A source this body would hunt is left out also when it is only remembered.
- Settled after run 6 (2027-01-03):
  - A body's own prey is no danger to it, hungry or fed. One definition for the hunt and the price, in `huntable_prey.py`.
  - The enemies within 5 tiles of the one a goal is aimed at belong to the same fight; the courage judgement weighs them, not this price. Measured: a guard's bid against one of two raiders fell from 60 to 20, later to 0, because of the other one.
  - A report whose known attacker is on the body's own side (a guard who struck a goblin) is no danger to it.
  - A resting place beside an idle foe is dear, so a hurt body rests somewhere else. Wanted.
- The price steps from 0 to 80 at the 5-tile line and the margin of 9 does not hold that. Scene: a foe pacing on the line; at most 2 goal changes in 200 ticks.
- Floor: min(bid, `TIER5_WINNER_UTILITY_FLOOR`), before the modifiers. It amends 2.371. A need past its own critical line (hunger 95 and its like, read from the needs' data) is never priced below the winner floor of 20, for land and danger alike. No goal kind is named in code.
- Curiosity chooses among several places: one with a priced danger on its way is passed over while another is open (this replaces its 20 tiles, so a body does not stay home for one old report when another place is free).
- Curiosity's own 20 tiles go: the scorer branch, both settings, `feared_places`, the line in ch04, the test. Its reach must not change otherwise.

### Step 2. What is remembered (N)
- The body keeps the same kind of report with ITSELF as the affected one, at the place where the foe was last perceived, in three cases: the foe struck it; it fled from the foe; a goal of it was lost or ended while the price of that PERCEIVED foe counted in it. Not for every foe in view.
- It is a NEW `DangerKind` (a danger to myself), not ATTACK: `attack_victims_by` reads ATTACK only, otherwise hostility and strike_candidates would see a reason to FIGHT the foe as long as the report lives.
- Third case, recomputed and not detected: the phase runs before the strategic pass. For the current project's target at the start of the tick it asks the price over the PERCEIVED foes; if one counts, it writes or renews the report. The function is passed in where the pipeline calls the phase, as its neighbour does. Only on the strategic cadence. Only dangers perceived now count. The early exit of the phase opens for it. Limit: a goal that never won leaves no report.
- Left out of these reports: `_acted_on`, `reported_dangers`, `reported_ally_attackers`, the wake-up. The phase must not end one at once beside a foe that is on no hostile list (a wolf). When four are full, a self-report goes before a cry for help.
- The life is read from `danger_report_forget_ticks`; the number is not written a second time.

### Step 3. Given-up places (G), ruling points 1 to 5 and 8
- One helper beside `destination_suppressed`: "is this place closed to a goal of this kind", purpose from `objective_walk_purpose(kind)`. OCCUPIED records do not count.
- Asked before the early return of the scorer. Purposes: WANDER for places; PURSUE and INTERCEPT for a hunt.
- Asked by guild_join, guild visit, harvesting, town_return, quest; by hunger's forage, scavenge, settlement, remembered game, shop, work, search and inn; and by sleep and recover at an inn bed.
- A scorer with several places takes the next one. A need with no other place keeps its value and reports no open step. A plain want with no other place bids 0.
- The running project is compared at its live value (already so for goal kinds; prove it). Adventure, contract and career keep their stored score: out of scope, named as a limit.
- Walking more than 5 tiles away reopens the place. Measured 2027-01-02 (d8352b312): 7 returns to the walled hall in 1,000 ticks, one each time the record comes due, above the limit of 2 set here. So points 6 and 7 of rpg-designer's ruling of 2026-12-22 are built, WITHOUT a new field:
  - `NavigationExperience.project_giveups` no longer starts again with another project. It starts again at 1 when the last give-up there is older than the long window, or when the long window has been served.
  - At `access_giveup_limit` (4) the record is due after the long window (`closed_place_ticks: 600`, navigation_experience_settings.yaml), also for a wall. Until then a change of approach does not make it due; a severe need that the place serves still does.
  - OCCUPIED changes nothing in the count, as today. The project still ends at the limit. This amends 2.220 (the #996 rework, its point 4).
  - Proof: after the fourth give-up the hall is not taken up for 600 ticks, then tried again. (The limit of 2 was the trigger for building this, not the target.)
- Goals aimed at a creature do not ask here (ruling point 8): strength's teacher is left out.

### Step 4. A hunt that cannot reach its prey (H) [owner: yes, rpg-private#2 8310338676]
1. The quarry itself does not make its place "occupied": `_place_occupied` leaves out the body the walk closes on (`SlidingTick.quarry`). No new cause; the give-up then counts as a blocked way. Another body beside the quarry keeps it OCCUPIED (limit, stated). This narrows divergence 2.220 Amendment 4 (owner #715 7130979190: others at a spot are waiting) and is written as Amendment 5, citing rpg-private#2 8310338676 (a chased body on its own spot that cannot be reached is a failed try; inns, beds and doors keep waiting).
2. The choice of prey asks `given_up` for the prey's tile with the hunt's modes. Prey that moves more than a tile away from there is open again by the gate's own rule.
3. This reaches every chase, not only hunts: the fight goal (scorers.py:263-328) asks the same, or a scene proves that a guard before an enemy he cannot reach stands no longer than today. No hunger test in movement.
4. A hunt also ends when its quarry is no longer prey for this body (company, strength) and no fight is running.
5. Then hunger takes its next way: other prey, food, search. The chase's own no-gain count never gets there (3 of 10), because each give-up ends the task; the existing give-up count is used, no second one.

### Step 5. Harmful land in a search (L)
- `next_search_target` orders by `rank` only inside a tier, so calm first is TWO passes with `usable`. The explore walk (ground_walk.py) and the remembered-game step ask the same.
- Hungry: cells whose ground does not harm this body come first, by what it perceives or knows. A harmful cell only when the way there and back to calm land takes less health than it has, by `health_lost_on_way`. With no such cell left it does what a fed body does. Past the critical line of hunger it may still go.
- Fed, or no cell left (`leave_land` with no calm tile in reach): the nearest calm place it knows; else the way that hurts less; else straight on, in a direction from the seeded draw. Blocked, it turns ONCE to the freer side and keeps that direction, so it never swings back and forth.
- The direction lives in the running leave_land objective as one far `target_position`; no new field. It needs its own keep rule there, and a walk resumed after a break gets its tile back. Draw only when no tile is held, as `tactical_destinations.py` draws.

### Step 6. Law, divergence, events
- ch04: the price of a way, what is remembered, given-up places, the end of a hunt, search and bad land; the limits that go and those that stay. Divergence 2.386. Parity rows.
- Events on change only: `hunt_ended` gets the reasons unreachable and no_longer_prey; a goal that lost its win to the danger price records `goal_held_back_by_danger`. Common-sense weight or listed as unscored.

## Proofs (real kernel, one control each, tests/mechanic_scenarios)
1. Curious and starving human, goblin near the way: one stays, one goes. Control: no enemy. Also a goblin and a wolf as the walker (kinds).
2. The curious one in 800 ticks: sets out at most twice (today 12). Control: no goblin, goes at once. With a second place on a safe way it goes there. A fed body does not stay home all day for one old report.
3. Equal, weaker, stronger enemy: the price 40, 8, 80.
4. Town defence: who goes to help today still goes.
5. Walled hare: left for the open hare, or for a search. Control: one opening, killed.
6. Prey that gains strong company is let go; a hunter in a fight does not let go.
7. Walled guild hall: not taken again while its record is not due; the strict xfail passes, its marker goes. Walled thicket: the open one is eaten from.
8. Hungry wolf on harmful land with calm land 8 tiles off: alive. Control: harmless land, same positions as today. Fed wolf 40 tiles from calm land: reaches it, or dies on the way and not standing still.
9. Hunger 95 or more on priced ground: bids at least 20 and goes.
10. No danger known and no give-up: bids equal to main, bit for bit.
11. A foe remembered by a self-report is not attacked for it: the body that only turned back never strikes first.
12. Town defence and a guard's stand: as on main.
The two strict xfails of starving bodies (merchant, worker) stay: there is no way round yet. Named in the PR, tests unchanged.

## Shared with other work
rpg-planner changes power_judgement, decision/danger_reading, appraisal (can_overcome, strong_enough_to_stand), ai/personality and the combat posture next. This plan only reads them.

## Dropped
Predators pushed out of the five neighbours: no such fault when a body decides to flee (same behaviour with the cap lifted).

## Risks
- Fewer errands everywhere: compare three worlds, three seeds, for deaths, hunger, errands, goals given up because of danger per kind and day, and stands over 200 ticks.
- Cost per tick: `read_danger` once per decision, not once per goal.
