---
status: authoritative
layer: mechanics
authority: P0
audience: developer
last_verified: 2026-09-03
---

# Chapter 4: Strategic Cognition

This chapter explains the "Mental Laws" of the simulation. Entities are not simple automatons; they possess a strategic layer that manages goals, remembers locations, and resists unnecessary interruptions.

---

## 1. Goal Hierarchy & Prioritization
Entities evaluate multiple "Concerns" and select the one with the highest calculated score as their active **Project**.

| Priority Tier | Concern Type | Drive |
| :--- | :--- | :--- |
| **Tier 1: Survival** | `danger`, `fleeing` | Avoidance of death or incapacitation. |
| **Tier 2: Biological** | `hunger`, `sleep`, `exhaustion` | Maintaining operational biological stats. |
| **Tier 3: Social** | `social`, `grudge`, `bond` | Protecting allies or seeking revenge. |
| **Tier 4: Economic** | `harvest`, `trade`, `craft`, `occupation_change` | Accumulating wealth and equipment; `occupation_change` (`GoalKind.OCCUPATION_CHANGE`) is a body whose occupation may take an open job (a body with no occupation yet: only one whose role is `CITIZEN`) taking an open, skill-matched civilian job (`SHOPKEEPER`/`WORKER`/`GUARD`) when idle; taking it writes the occupation as well as the legacy role (ch01 Identity Fields, divergence 2.282). |

A completed or resolved objective carries no pull and never holds a subject against a present threat (owner point 1, #715 7076062275; AGENCY-07 and its 2026-11-22 amendments in `docs/world_rules/knowledge-agency/agency-decision.md`). A `RESOLVED` or `FAILED` objective gives no direction: no step and no walk to a resting place. `UNRESOLVED` still gives it. A body lodged for a fatigue project keeps its rest; if it leaves unrested that objective goes back to `ACTIVE`, and if it is ejected the project ends `WAY_CLOSED`. A body that carries goods and has no goal stays where it is until a goal sends it: the strategic pass writes no walk to town for it. A body that decides to idle on a door tile is the one exception: it steps aside (divergence 2.346, below).

Limits: the slow path asks for status `ACTIVE`, so an `UNRESOLVED` objective owns the direction in the fast path only. The hunt predicate of the opening steps still counts a finished objective as current. An occupancy refusal of an exit keeps the body lodged while the re-activation write survives. A decided flight holds inside the danger reading ("One comparison", below), which is not yet shown for every kind (TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS), and a need step's route can still take a subject next to a present threat (TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE). A party follower's goal copies its leader's active objective without reading its status, so a follower can still be drawn to a finished target (TCK-20261224-A-PARTY-FOLLOWER-IS-DRAWN-TO-ITS-LEADERS-FINISHED-OBJECTIVE). The walk back of a lodger that leaves unrested is covered by unit tests of `place_leavers` only; no real run is known to reach it, and a lodged body with a pressing hunger can stay in bed (TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD).

A goal pass that ends the current project and chooses nothing in the same breath chooses again in that pass (divergence 2.294). The second choice reads the subject, and the state, with everything the first one wrote: the ended project, its blockers, leads and concerns, the boredom and the turning point it added. So a body is not left without a goal until its next pass, and a contract holder that is its own source does not take up a copy of the goal it just ended. It happens once per ended goal; an ending outside the goal pass still waits for the next one (TCK-20261225-A-GOAL-ENDED-OUTSIDE-THE-GOAL-PASS-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-THE-NEXT-PASS).

Night is the night half of the time of day (`calendar.is_night`: ticks 1800-2399 and 0-599 of each 2400-tick day); the sight rules read it, not the never-wrapping `world_time` (SURV-08 clock amendment, memo row 98 Q1; divergence 2.209). No goal score reads it: what time of day does to a goal is the factor below.

**Time of day turns goals down, it never decides (SURV-08, divergence 2.267).** Each kind declares `active_peak_hour` and `rhythm_strength` (species data); each goal kind declares its multiplier at a kind's active peak and in its deepest rest (`data/content/strategy/activity_settings.yaml`), never above 1. `ScoreModifierSystem` multiplies the part of a goal's score that is not a pressing need's addition (`GoalScore.escalation`) before every other modifier, so a pressing need is never weakened; the winner floor reads the score without the factor, so a goal is turned down but never removed. The curve is `src/core/activity.py`: activity 1 at the peak, 0 half a day away, changing over 150 ticks each side of the two crossings. No branch on the hour or on the kind. Sleep is 0.6 at the peak and 1 in rest; the other ordinary goals 1 and 0.2; food, combat and recovery 1 and 1. A body of an undeclared species has strength 0.

**A walk ends with the goal it belongs to (every kind).** A stored walk names the project kind it was chosen for. A body that holds neither an active or suspended project of that kind nor a held intent drops the walk, and a held move for it ends, before the tick's movement. A held intent keeps it, so a flight is not cut short when the project it is filed under ends. A new goal at the same tile takes the walk over on its strategic pass, and a new order to that tile under another purpose is a new walk. Limits: a walk with no project is left alone, and a walk a group orders has no owner of its own yet (TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO).

**With no bed it can use, a body rests on an allowed tile (SURV-06, divergence 2.319).** It never rests where its REST would be refused, nor on a door tile (an orthogonal neighbour of a building tile). The sleep goal, the recover goal and the REST act read one refusal test (`src/engine/rest_tile.py`). It also leaves a tile closer than `sleep.door_clearance_tiles` to a door when the search holds a tile with that clearance. Only when the search holds none is one step from a door enough. The body walks to the nearest such tile (`rest_spot`, within `sleep.rest_search_tiles`, ties by row then column; free of bodies it perceives, inside its home range, not given up, on land that does not harm it); for the sleep and recover goals it stands on that tile itself before it rests. With no such tile, the goal is not offered, except as below. A sleeping or lodged body keeps its place. Where "it rests where it stands" is said below, it is on an allowed tile.

**An idle body does not stay on a door tile (divergence 2.346).** A body of any kind whose decision is to idle, and that stands on the door tile of any building, walks to the nearest tile the resting search allows that is at least `sleep.door_clearance_tiles` from a door; one step from a door is never enough here, and whether anyone waits for the door plays no part. Off a door tile it stays where it is, and with no such tile in reach it stays on the door.

A sleeping or lodged body, a body that holds an act (a shift, a gathering, an awake rest), a body that takes a step for its goal or walks for a project it still holds, a guard standing on its post while its leader is busy, and a body that weighs a danger do not step aside: whether to move near a danger is the comparison's decision, not the idle step's. A body whose meal has just ended holds no act any more and may step aside at once. Limits: only the doors of buildings the body remembers count for the clearance; a danger that stays keeps the body on the door; an aim that does not need the door (company) may still end on one; with no allowed tile in reach the body stays; a collapsed body is asleep and lies where it fell.

**No rest on land that harms the body (divergence 2.320).** Land harms a body when its region takes health from that body (ch05, "Hazard Impacts"; one rule, `hazard_rate` in `src/content_semantics/land_hazard.py`). A body that endures the hazard is not harmed, whatever its kind or role. A body's own tile, the tile it already walks to and a searched tile must each be harmless, and no rest starts on a harmful tile. The door clearance is given up as said above; this rule never is. A body that stands on harmful land with no such tile heads for the nearest harmless place it knows: its home, or a building it remembers, inside its home range, not given up, and not held by a faction hostile to it as the remembered sign says. The search of near tiles reads the land as it is, also of tiles not in sight, as before; the known place further off comes only from memory. Nobody rests on a building tile, so once the body stands on harmless land a free tile is named. With no such place the goal is not offered. Limits: whether a remembered place's land harms is read from the region as it is now, because a place record stores no hazard; whether a way leads there is not tested.

**Recovering goes only to a bed that is a way (SURV-06, divergence 2.268, parity STRAT-370).** The recover goal uses the sleep goal's place rule (`known_bed`, `src/ai/goals/ways.py`): its target is the nearest bed the subject REMEMBERS, an inn or a home by the service its sign shows (never the world's map), open as last seen and not refused for a bed within `place_recheck_ticks`, within bed reach (`sleep.bed_reach_tiles`, 30, `activity_settings.yaml`) and inside its home range, for a subject the inn would serve by its own state (the coin trait, the price in the purse); otherwise the subject rests where it stands. Whether a bed is free is found at the door, not read from afar. The door's verdict is the sleep arrival's (`no_bed_for`): with no bed for it, a recovering body's project ends way-closed, the inn is remembered as refused for a bed, and it rests where it stands only below the start lines (70% health or 50% stamina, below); between 70 and 80% health its interrupted recovery ends there and natural healing does the rest. With a free bed it takes it and rests awake there (below). Limit: a recover arrival from the adventure route (a `recovery` project on a service objective) gets no bed verdict. **Resting in place never walks:** the tile such a step records is where the body was, not a destination, so no writer of a walk reads it, an unresolved material blocker starts no walk while the step is current, and a body moved or pushed off that tile rests where it now is (sleep and recover alike). A walk the body was already on ends: a stored target on a body with no held move is cleared. A held move is a tactical decision and ends by its own rule, and a task issued on the same tick wins (clearing the held action issues none, and the old target sent again with no task is still the old walk).

**Recovering rests awake and ends (divergence 2.320).** A body starts to recover below the health share at which it becomes injured (70%) or below half its stamina, and is recovered at the health share at which it stops being injured (80%) with at least 90% of its stamina. The health lines are the injured body state's own; the stamina lines and the bid weights are data. The bid is the missing health share times 80 plus the missing stamina share times 40. Once started it does not fall below 24 while health is under the end line, then not below the winner floor until the stamina line; it stays an ordinary bid, so hunger, sleep, danger and stronger goals still beat it. A bed is a way only when health is the cause, or when the recovery already goes to or lodges in it; for stamina alone the body rests where it may. On arrival the body holds an awake rest: it pays the bed once and gets its health once, or lies on an allowed tile with no present threat. It is not asleep: sleep debt is not paid off, it wakes to a pressing need, a threat or a blow, and a walking step ends the rest. While it rests awake, health and stamina return at the resting rate. The project completes on the tick both end lines are reached. A recovery interrupted by another goal keeps its end line while the suspended project lives, with no bonus for resuming, and goes on in the same project; once that project has expired the 70% start line holds again. A rest whose goal was replaced ends on the next tick. The rest is held only while its goal is where the body lies: when the goal names another place (its land came to harm it and there is a harmless tile or known place to go to, or it can pay for a bed now), the body decides at once. Limit: on land that came to harm it, with neither such a tile nor such a place, it stays where it lies until another goal wins (TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT). One stay in a bed has one price: a lodger that goes straight from rest to sleep, or back, is not charged again. A meal ends the stay, so the next bed is paid again, and a body that left its bed and returns pays for a new stay.

**No rest beside a threat, and no town where there is none.** With no usable bed, the recover goal scores 0 while a present threat holds (`present_threat_to`), in every world: the subject weighs the fight or another goal instead of resting where it stands. An inn that is a way stays a way. The adventure RECOVER route uses the same selection (`known_bed`): that inn, else the subject's own tile, else (a threat) no score; it no longer names the town centre. In a world with no town (`town_center` is `None`, ch06) the town-return and retreat goals score 0 (tactical flight keeps its own destination), the adventure ASK_INFORMATION route scores 0, and, in every world, a blocker goal takes the first blocker that names a place of its own (an access blocker's coordinates, a material's known source) and scores 0 when none does: there is no walk to the town centre for a blocker. A full bag is drawn to town by the town-return goal.

**A step that walks keeps no sleep (SURV-07, every kind).** It is the other half of the rule above: a step that rests keeps no walk, and a sleeper does not walk. A woken body walks to any known place its current goal prefers to sleep; a search is not one. When its objective step walks off its own tile (one tile counts) and decides no task of its own, the held sleep or rest ends in the same update and the body goes, on the tick after the wake, once the next goal is chosen: a lodger leaves its bed, and each live rest project's objective is active again. Until then, and for a sleeper nothing wakes, the sleep stands and the body stays. A SEARCH leg has no known food at its end, so the body sleeps on to rested where it lies and searches after. A body whose sleep debt is at or above the collapse line still sleeps (the collapse is decided before any objective step); a step with no way (a suppressed destination) walks nowhere and the rest goes on. A body lying in a bed does not start a rest where it stands, so the rest its bed was granted for stands; nor does a later decision start that rest again while it holds it, so a bed is charged once per rest. Whether a lodger that got up goes back to that rest is decided by the next goal choice (TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST). Limit: "woken on the last tick" is read as one tick of hunger gain, so with a biological cadence above 1 (the performance profiles) a get-up may come late or without a wake.

Perception is by the body's own senses (PERC-02): the perception gate reads the sense profile of the observer's species, scores it against what the observed body gives off (`emitted_signals`: visibility by size band; noise and vibration medium while moving (a move within the last `MOVING_WINDOW` = 3 ticks: any position change by the movement apply path, i.e. a step, a swap or a yield displacement, read from `navigation.last_moved_tick`, or while the time of that step is still running), low while still, very_low while asleep or lodged; scent and life for a living body, none of life for undead and spirit bodies), and at night counts the observer's vision two levels lower unless its profile declares `night_vision`. A gate error is not perception. Every path that puts a body into a world refuses a body whose species has no usable sense profile with a typed `SenseProfileError`, before any tick: compile, spawn and archetype build, and checkpoint restore (`RestoredBodySenseProfileError`, with the `SenseProfileError` as its cause; it refuses an unknown species too, which at restore means content drift). The campaign episode and scenario-runner sites refuse a species in content with no usable profile; an unknown kind perceives with the baseline (2.210 item 3); the mid-run spawners (`EntityGenerator.spawn_*`) follow the same rule. Unknown kinds are not only test fixtures: `world_boss` (`src/world/boss.py` and `CalamityService._spawn_world_boss` in `src/world/calamity.py`; flag `ENABLE_WORLD_BOSS_SPAWN`) and `magical_demonic_entity` (`src/world/calamity.py`; flag `ENABLE_REPRODUCTION_MAGICAL_DEMONIC_PATH`) are production kinds not in content; both flags are OFF by default. The world compile refuses any content species whose profile does not resolve, before any tick. (divergence 2.210.)

- Touch: every bodily kind feels a body that is next to it (distance 1 or less). This needs no light, no movement and no keen sense, and it is a sense and a signal like the others, not an exception to the gate.

A decision sees another body only through `perceived_neighbours` (`src/engine/perceived_neighbours.py`): the radius pre-filter, then the sense gate, then the saliency cap, so a body no sense of the subject reaches never takes a slot (PERC-02b; divergence 2.211). A body lying in reach is seen through the same gate (the salience scan asks for it with `include_dead`). A subject never reads another body's intent: "coming for me" is the other's last step having closed the distance to the subject while it stands within `THREAT_RANGE` (4 tiles) AND having been made within `closing_recent_ticks` (data, 10) of the decision tick (`navigation.last_moved_tick`; a closing step is an act only while recent: a hostile that closed and then stands still or sleeps stops acting, engaging and targeting; divergence 2.253; no tick, or a body that never stepped, reads not closing), or its having hit the subject within the hit window; the other's task, target and movement mode are not read. A held entity target ends when the subject no longer perceives it, and nothing reads that body's true position after that. Limits: a still adjacent hostile, or an archer that has not hit yet, is not a threat until it closes or strikes, and prey may strike back only after that (owner #715 7208765626; `docs/engine/known_limitations.md` 1.3); a hostile that closed and only misses for more than 10 ticks stops acting (a miss is not a hit).

The gate's calibration is data (`data/content/perception/perception_settings.yaml`, PERC 3a, divergence 2.229): a channel is perceived when `sense x signal x distance factor x terrain x (0.5 + 0.5 alertness)` reaches the threshold (0.15); the distance factor is `max(0.05, 1 - 0.04 d)`; at night vision drops two ladder rungs; a body's visibility follows its size (small medium_high, medium high, large very_high; an undeclared size gives off the medium entry). A baseline observer sees a still small body to 13 Manhattan tiles by day, a medium one to 15, a large one to 16; at night medium to 6, small to 2. A still body is never heard or smelled by a baseline observer (the threshold is load-checked to stay above that ceiling, 0.135, at the default alertness). Limit: the margin holds only at alertness 0.5 (a guard test fails if a src caller passes `alertness`).

---

### Standing Needs Escalate (TCK-20261007-BIOLOGICAL-NEEDS-ESCALATE-ABOVE-ORDINARY-GOALS-BEFORE-THE-CONSEQUENCE-LINE-SURV-07)
World rule SURV-07 restates the tier order above (Survival, then Biological, then Social, then Economic): a standing biological need's pull on a subject's choice grows steeply as its consequence line approaches, so that well before the line it outranks ordinary goals (work, trade, social errands, clearing a blocker), early enough to reach a way to meet it. The goal's utility is the raw need plus a smoothstep from **0.6 to 0.85 of the consequence line** (sleep: 0.85 to 1.0, data, divergence 2.267) worth up to **+60** (`src/engine/need_pull.py`: `need_pull`, `hunger_pull`, `sleep_pull`), where the fraction is taken at the level the subject will have **on arrival**: `(need + the kind's own per-tick rate x walking ticks to the inn at the body's own pace) / line` (`need_rates`, SURV-05). The consequence lines are hunger 95 and sleep deprivation 98 (`ApplyPath`). `EatScorer` and `SleepScorer` apply it, and `CombatRetreatScorer` applies it to a wound under an acting hostile (below); no other goal's magnitude changes. A meal begun is gone on with for its 20 ticks (the `eat` action row, divergence 2.381): the comparison offers it as the only meal, with the head start of a running action.

**A born body makes its first decision on the first tick it exists; from then on it decides on its cadence (TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS, designer ruling 2026-11-30, divergence 2.251, parity STRAT-361).** A body that holds no action decides only on its cadence turn, (tick + id) % 10 == 0, so an idle newborn waited up to nine ticks for its first decision, with a hostile in sight. A birth is stamped tick T and the body first exists in state T + 1; the scheduler treats a body as woken, so never throttled by cadence or level of detail, when state.tick == birth_tick + 1 and it has a parent (`lifecycle.parent_a_entity_id`; a world-generated body has birth_tick 0 and no parent). Readiness is not asked (thinking is free), and a body holding an action is not interrupted. This changes WHEN the first decision runs, never WHAT it decides: AGENCY-07 stands (no flee on sight; no life-stage, species or person test), so a newborn flees at its first decision only when a present-threat term holds. Limit: a body that decided on its first tick may still wait up to nine ticks for a threat that arrives later (the wider wake is TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET), and risen, raid and spawned bodies have the same first-decision wait (no typed birth tick on the body; TCK-20261130-A-RISEN-RAID-OR-SPAWNED-BODY-WAITS-FOR-ITS-FIRST-DECISION).

**A pressing need wakes a held move (decision 32 applied to hunger and sleep, TCK-20261009-HEROES-ON-A-LEASH-NEVER-SEEK-FOOD-AND-STARVE-WITHOUT-ONE-EAT-ATTEMPT).** An entity that holds a move runs no brain until the move ends, so a move that cannot complete (a destination another entity occupies, a retreat whose threat is gone) held its owner until it starved, though the hunger goal already ranked first and its project was current. `DeterministicScheduler._is_need_woken` wakes the brain of a holder of `ENTITY_MOVE` on the strategic cadence (every 10 ticks, staggered by id) while either need is **pressing**: `need_pull.need_is_pressing`, hunger at or past 0.6 of 95 or sleep debt at or past 0.6 of 98 (`ESCALATION_ONSET`, no new number). The trigger is the raw need while the pull it starts is arrival-adjusted, as above. A wake is a re-decision only: a present threat to life (tier 1) is seen again by that decision and re-issues the flight, so it still outranks the need; a flight whose threat is gone is released. A range-bound subject (a leash above 0; no spawner sets a leash, divergence 2.276) judges its ways to eat and to sleep inside its range (`LeashService.way_in_range`, the Manhattan distance of home within the leash radius, used by the hunger and fatigue goals and the opening steps), and one with none stays honestly hungry (SURV-06); each goblin camp therefore has its own land's wild food within its range (`goblin_camp_forage`, D57), and a camp whose kind cannot eat it (a wolf nest) is a reported gap, not filled with berries. A pressing need takes a party member away; the group does not yet wait for or follow it.

**A held pursuit goes back to the brain, and an approach that does not close may be answered by waiting (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, divergence 2.270, parity COMB-368).** A held entity-tracking move (pursuit, intercept, bracketing, kiting, the two guard moves) ran no brain until it ended, so two bodies pursuing each other from a diagonal traded diagonals for the whole run. `DeterministicScheduler._is_pursuit_woken` now wakes its holder every `redecide_cadence_ticks` (10, staggered by id; `data/content/movement/pursuit_settings.yaml`), an event like the need wake, so level of detail does not apply; the task is kept, so the brain sees what it was doing. A release alone is not enough: the brain re-issues the same step. Each closing move therefore records `TaskComponent.approach` (quarry, tile distance, quarry position; kept only while the task is still a move toward that quarry). At a later decision, when the distance has not dropped, the attack is not yet in reach, and the subject perceives the quarry in motion (it stepped within `quarry_motion_window_ticks`, or the time of its step is still running, or it stands elsewhere than remembered) without carrying itself farther away, the subject weighs pressing on against holding its ground (`tactical_approach.await_quarry_update`): the chance to press on is `press_on_base` + `press_on_bravery_weight` x (bravery - 0.5), bounded by `press_on_min` and `press_on_max`, settled by a seeded draw per entity and tick. Waiting is a typed `HOLD` (`AWAIT_QUARRY`) one decision long. No order between bodies and no geometry case; a fleeing quarry is still chased and a standing one is still approached. Because it is a weighted draw, the time to break a lock is bounded in probability, not by a fixed number of ticks.

**A chase is broken off when it stops gaining, not after a number of decisions (TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND, divergence 2.361).** Pursuit, intercept and bracketing remember the smallest distance they have had to their quarry and count the decisions since. A new smallest distance starts the count again, a decision in reach or nearer than the last one counts nothing, and going back and forth counts more. Past the limit (data) the body gives the chase up and wanders off. A slow chase that gains is not given up; one that never gets nearer is given up at the limit. A new quarry, a blow, a wait for the quarry or a retreating move ends the count, so a body that waits now and then follows longer.

**A move ends on arriving in the area it was issued for (TCK-20261011-A-HELD-MOVE-STANDS-FROZEN-AFTER-ARRIVING-IN-ITS-AREA).** A held `ENTITY_MOVE` runs no brain, so a move that reached its area but never its exact tile (a return home onto a crowded tile, a regroup anchor, a step away whose point is a clamped coordinate) stood frozen for hundreds of ticks (measured: REGROUP 4235 to 10119 ticks a run, AVOID_HOSTILE 1923 to 2720, LEASH_RETURN 5825 on the frontier). `MovementCandidateSelector.arrived_in_area`, asked by `move_ends_here` on both dispatchers, hands the entity back to the brain when: a step away (`KEEP_DISTANCE`, `FLEE_THREAT`) is within one tile of its point (`ARRIVAL_ENDS_MOVE_REASONS`); a `LEASH_RETURN` is inside its home area (`LeashService.in_home_area`, the leash radius, the same edge `is_beyond_leash` uses, no new constant); a `REGROUP` is within the cohesion radius it was issued with of its anchor (`arrival_radius` in the move's payload, living only as long as the move). No spawner sets a leash (divergence 2.276); a monster that holds one and strays is therefore called back each time it crosses the edge and ends at the edge, so it hovers there (re-issues within 20 ticks of a completion 12 to 1644 a run on the frontier); a dead band inside the edge is a designer knob not taken. A move with no arrival rule of its own that names no entity (`STALEMATE_BREAK`, or a reasonless or radius-less move) ends within one tile of its point (divergence 2.274); a move naming a live entity gets no arrival end. A walk that never gets within a tile of its point is not bounded.

**A flight needs a threat.** A body flees or keeps away only from threats it perceives; low hit points, regional dread or a grudge with no threat in view move nobody (see "One comparison"). A flight ends on arriving within a tile of its point. With no tile to flee to, or with every tile beside it closed or taken, a body counts as having no way out: it turns on the attacker that is hitting it, and goes to it if it stands off; with no attacker on it ("Who can be struck") it holds its tile. A body's wounds heal slowly wherever it is (Bible 01, Natural Healing).

**Where a flight goes (TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND).** Every body flees inside the world (the extent of the regions), not inside its region: directly away from the threats by one step, or the nearest open tile to that point (up to 3 tiles) that is still farther from the threats, or the half step. Then the centre of its home region, when it has one; otherwise it stays. Two tests hold for every one of these points: it lies inside the body's home range when it has one (refused, not clamped), and the way there does not start toward a nearest threat (with threats on opposite sides the body may hold). The wander of a stalemate-breaking body is likewise clamped into the world and refused outside its range.

**A fleeing body decides again on the tick after its flight leg ends (TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS).** A held move with a flight reason (the panic, safety, avoid and flee retreats, and a leash return), or a walk to keep away from a threat, that has arrived where it was issued to go, on a step taken the tick before, or without a step when its target is not the body's own tile (a blocked last step), wakes the brain on the next tick, whatever the body's readiness and throttle. A decision that gives no new task ends the leg. A cornered flight, whose point is the body's own tile, has taken no step and keeps its cadence.

**Hunger wakes a held gatherer that carries food it can eat (TCK-20261012-A-HELD-GATHERER-ON-A-REGROWING-PATCH-IS-NEVER-RELEASED-TO-EAT, SURV-06 x SURV-07).** A held `INTERACT` on a node that still has charges runs no brain and ends only when the node is gone or empty, so a grazer on a regrowing patch gathered grass while its hunger climbed (traced: hunger 70 to 100, seven grass carried, no meal). A gathering now ends after one item, and the body thinks in the next tick; within an item it is woken once, when hunger comes to the SURV-07 onset (0.6 of its line). Only a gathering request that has not started is still woken on the strategic cadence, and only for a body carrying food its diet can eat.

**One rule interrupts a held sleep (TCK-20261011-HUNGER-WAKES-A-SLEEPER; owner #1093 7652092887, divergence 2.267).** A held SLEEP or REST runs no brain. A sleeper is woken when a stimulus's strength is at or above the sleep's hold (57), on a tick that stimulus is checked (`src/engine/interruption.py`, numbers in `data/content/strategy/interruption_settings.yaml`): **hunger**, its strength the hunger value, checked every 10 ticks staggered by id (the hunger wake there was before); **a hit that took health**, strength 100, true on the one tick after the hit (`combat.last_hit_tick`), so one blow wakes once. A miss, a hit that takes nothing, a hazard drain and a hostile merely in view wake nobody, and a sleeper's own debt is not a stimulus. A wake is a re-decision only: a collapsed body at or above the collapse line (98) decides the collapse again; below it the goals decide.

**A Broken Rest Is Taken Up Again (SURV-02, SURV-07, every kind; divergence 2.380, parity STRAT-390 to 392).** A body that goes to bed stays with its rest until it is rested, and one that got up still tired goes to bed again, in any bed that takes it.
- **Tiredness has one goal, the bed.** The return to town counts hunger only: a town centre gives no sleep.
- **A sleeping body keeps its goal** (`sleeping_ids`, `src/engine/interruption.py`). No goal is chosen and no project taken up, changed or set aside for it until its debt is below 5 or something wakes it (the interruption rule above). What ends by time or by the world still ends, and blockers and concerns are still kept up. A collapsed body keeps the goal it had.
- **One restart line, a debt of 20** (data, `sleep.rest_start_debt` in `activity_settings.yaml`). A rest starts from it, new or taken up again. A body that is up with less ends a rest it had set aside as COMPLETED at its next decision (`rests_finished_up`, `src/strategy/resting_in_place.py`): it slept enough. Above the line the sleep goal bids as always and takes the same project up again; a rest set aside for longer than a suspension lasts has ended, and a new one starts. That time does not end it while the body is asleep under another goal (a hungry body that knows no food and sleeps on).
- **A home is a bed.** The rest goals look for the nearest known place whose sign shows a rest (`known_rest_place`, `src/engine/known_places.py`), as a shop is found by its sale.

Limits: homes have no owner, so a home takes any person who can pay for the bed; no shipped world has a home. A collapse is woken by hunger at the same line as a chosen sleep.

**A bed is a place to lodge (F3, TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE, owner rulings 2026-10-31, divergence 2.155).** A subject served a bed at a building lodges inside it: while it lodges it stands on no tile, so it holds no tile beside the building, and, as the building is a solid obstacle (`local_world_interaction_contract` 2.1), no one outside can reach or see it, and it sees no one outside. A building lodges at most its declared beds (content `beds`: inn 10; 0 or absent lodges no one and its rest is served on the reach tile as before). Only a served REST lodges; a rough rest, a collapse (decision 41), a work shift and a meal do not. A building with no bed free does not admit a REST (`admits_at`), and a subject that arrives to find none has its fatigue project ended with the typed end `WAY_CLOSED` and re-decides. A REST whose first execution is in reach of a functional building that declares beds, for a subject it serves (the coin-and-trade trait), either lodges or does not run on that reach tile: with a fatigue project the project ends `WAY_CLOSED` and the subject re-decides, a bare REST is refused with the typed reason `NO_BED_FREE`; a collapse and a subject the building does not serve are unchanged. Lodging is arrival: granting the bed resolves the fatigue project's reach objective in the same apply (the project stays active and completes by its own debt test). A lodger leaves the tick its held rest ends, onto a free tile beside the building (the fixed reach order, else the nearest free tile within three, else it stays lodged and awake and tries again next tick), or when the building stops being functional (the only eject today); a walk target proposed for a lodger who stays never makes it leave (it is dropped and counted). While lodged only its own body wakes it (sleep debt ending its rest, and hunger as above); it keeps its memory, leads and concerns.

Only a **present threat** outranks a pressing need. A present threat, for the goals, is a danger above zero in the danger reading of "One comparison"; a hostile that acts on the subject removes the escalation below the starvation line, so there a need never outbids combat flight or engagement (past the line, see the next paragraph); a wound alone with no hostile in view is not a threat. A bed is a way only when the subject remembers its inn, within `SLEEP_DEBT.bed_reach` tiles (data, `sleep.bed_reach_tiles` in `activity_settings.yaml`) and inside a leashed subject's range; otherwise the sleep goal names no bed. A sleep already chosen is rested until the debt is below 5, and the tick it ends rested also completes its current fatigue project, so that project cannot send the body to rest again as soon as the debt is back at 5; and no other goal takes the project while the body sleeps (STRAT-371, "A Broken Rest Is Taken Up Again"); a rest starts from 20. Sleep's escalation has its own onset and full, 0.85 and 1.0 of the sleep line (data; divergence 2.267); hunger and retreat keep 0.6 and 0.85. With no bed to offer, the sleep goal targets the subject's own tile (`rest_here`), so it competes like any goal. A subject whose fatigue project cannot reach a bed (inn or home) before its sleep debt reaches sleep's full line (1.0, the collapse line; data), or that has no bed to walk to, **rests where it stands** when no threat of the older terms holds (a perceived hostile and a wound, adjacency, closing or being outmatched): the tactical pass dispatches `REST` (rough rest, SURV-06) with reason `REST_IN_PLACE` (`rest_in_place_update`, `src/engine/tactical_rest.py`). The curve constants are engineering's (Decision 24); they are measured in divergence 2.81 (`docs/guidelines/intentional_divergences.md`).

**One admission rule: a way is open iff the service would deliver it (TCK-20261029-A-PRICED-WAY-IS-OPEN-ONLY-TO-A-SUBJECT-THAT-CAN-PAY, SURV-06 and SURV-07 row 27, AGENCY-03).** Whether the inn's meal or bed is open to a subject is judged for the subject and by one function (`src/engine/service_admission.py`, `admits`) that the building service and every open test read (`ways_in_reach`, `EatScorer`, the bed test in `SleepScorer`, the starvation record). The payment law is a single constant (`SERVICE_PAYMENT_LAW`): under `CLAMP` (today) payment never closes a service, so a broke subject is fed and bedded; under `ATOMIC` (after the free-meal removal) a subject holding less than the price is not served, the meal and bed close for it, and the bed test then rests it in place. The starvation record keeps each opening step in reach and whether it was taken: an untried step is a FAIL, no open way and no step is the poverty outcome. Divergence 2.150, parity STRAT-290.

The arrival adjustment runs over the whole step by which a need's way is reached, not only the walk. For a step that earns first (a paid shift, then the meal), the level on arrival is (need + rate × (the walk to the work + the shift's length + the walk on to the meal)) / line, so a subject that cannot pay feels the pull earlier, by the real distances. The step is offered only while no present threat to life holds (by the same test that interrupts a held shift) and the subject would reach the meal alive: hunger past the starvation line (95) costs health slowly (decision 36), so the step stays open past the line until the health it would lose before the meal is all it has; otherwise it is not takeable now, and the subject falls back to its other ways or to SURV-06's poverty outcome. A step that earns first is for a body that cannot pay: one the inn would serve a meal (`admits(EAT)`) does not earn for it, it looks for a place that sells one (the earn step is closed as `CAN_ALREADY_PAY`, and the search that opens is for food). A body that carries food it can eat has no earn step either, by a sale or by a shift, and does not SEARCH: it eats what it carries once it is hungry enough (closed as `CARRIES_FOOD_NO_EARN`; divergence 2.349). This decides what it sets out for; a body that gets food on its way to a shop or a shift still finishes that visit. A held shift is woken by the events of a running action (`busy_wakes`), a need only once when it comes to press; woken, going on has a head start. The head start is every running action's, also for a body without a long-term plan: such a body then offers going on at the floor (without it there would be nothing to add the head start to). Exactly one proposal gets it: the one that asks for exactly the running action (the same sort, target and `what`), else going on (`src/core/decision_bids.py` `choose`; TCK-20270102-CHANGING-GEAR-TAKES-TIME). One of these events is a swing seen at the body, on the tick after it starts (02, "A swing can be seen"). A body at any action does not weigh its long-term plan at its usual turn. It weighs it on a need come to press or a new danger report (each with its switch in `busy_wakes`), and in the tick in which its action ends or is stopped; it does not start looking for a fight. A changed project or step that is done somewhere else (another place, a creature out of reach, a rest elsewhere) stops the action, one started in that same tick too; otherwise the work goes on. An action starts only when the time of the body's last step is over, and a request the body has not the stamina for is taken up, so it decides anew. A shift stopped before its end pays the part done (03, Paid work). (TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO; divergence 2.151, parity STRAT-291.)

**The hunger arrival order (divergence 2.223, TCK-20261023-FREE-MEAL-REMOVED-AS-ITS-OWN-STEP-BEFORE-M1).** At the building a hunger project reached: at a shop, a sale while one remains; with nothing left to sell, the visit ends only if the subject can now pay for a meal at an inn in its range (it goes to eat), else the order below runs. Fed (hunger under the need floor): the project ends. A building that serves a meal the subject is admitted to: EAT. A subject the inn would serve a meal but that knows no inn in range is given no shift, threat or not: the project ends and it looks for one (TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL). A building that offers a shift the subject can start (`shift_startable`: it offers the shift, can pay one wage, serves the subject, the subject cannot already pay for a meal, and `shift_takeable`): WORK. A present threat that makes the shift not takeable: nothing is dispatched and the project stays. Otherwise the project ends.

**A visit that gets nothing ends with its reason (divergence 2.354, TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE).** What a place does for a body is asked once per service (`door_answer`), and the arrival and the memory of the place read the same answer. A service refused by the holder ends the visit as failed, `REFUSED`; one the place cannot do now (shut, no coin, shelves full) as failed, `WAY_CLOSED`. It ends as completed only when the body is fed, when it can pay a meal and none is sold here, or when nothing but its own matter stood in the way (nothing to sell, no coin, not hungry) or the service is not offered. The ended visit names place, need, reason and the refusals in force once, in the event `visit_ended_unserved`. The open earn step reads the same `shift_startable`, so a step the planner opened is a shift the arrival gives.

**Waiting at a crowded place, or going to another (divergence 2.358, TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE).** A body on the way to sell, work, eat or join a guild that gives up its way because other bodies stand at the place compares two times and takes the shorter; equal means it waits. Waiting is the larger of 30 ticks (`usual_wait_ticks`, data) and the time it has already waited there. Going is its own walk to the nearest other known place its own choice would take next, for the same service or one it prefers (a sale before a shift, never the other way); what it finds there it cannot know. If it goes, its visit ends as failed, `CROWDED_OUT`, which is not counted as a failure, and the crowded place is passed over for the recheck time for the services the body could have used there now: one that left an inn to earn elsewhere still has that inn for its meal. A body that has arrived is answered by the door and not by this rule. Knowing no other place, it waits. Beds and gear errands are outside this rule.

**The inn for a meal (divergence 2.356).** The nearest known inn that did not refuse the body a meal inside the recheck time and lies inside its range. A farther inn that passes stands in for a nearer one that does not, and the sum "do I reach the meal alive" is made for the inn the body walks to.

**A need project re-points from its earn step to the meal or bed once the coin is in hand (divergence 2.224, #995 case (c)).** A need project (hunger, fatigue) made while the subject could not pay keeps an EARN objective (a building that offers a shift, a shop, or the seek-work town centre). When the winning goal is the same need's direct consume way, open now and admitted to this subject (`work_shift.meal_in_reach` for hunger; the bed the sleep scorer targets for fatigue), the route returns an update that re-points the SAME project's active objective to that target (`live_record_route.repoint_earn_to_consume`: the old objective RESOLVED, no new project, no switch check). A shift held in progress (`work_shift.shift_held`) is not cut: the re-point comes at the next decision after it. The arrival at a work building makes the same re-point (the one helper `work_shift.repoint_to_consume`) instead of starting a NEW shift while the same predicate holds, so the guarantee does not wait for the next strategic pass, and the project is not ended (an end would write COMPLETED while the subject is still hungry).

**Starvation that is taking health is itself a present threat (SURV-07 amendment, memo row 83, TCK-20261019-STARVATION-PAST-ITS-LINE-IS-A-PRESENT-THREAT-WEIGHED-IN-GOAL-SELECTION).** Past the starvation line (95, where health drains, `src/engine/starvation.py` `STARVING_LINE`) a present threat no longer drops the hunger goal (`_hunger_escalated_unless_threatened`, `src/ai/goals/scorers.py`); in the tactical pass a meal and the threat are bids in the one comparison. The weighing is by immediacy, not by score magnitude: at the goal level the starving pull (155-160) is weighed against the retreat goal's bid, which is the comparison's flight bid and at most 200 plus the head start. Below the line the gate above stands, fatigue is unchanged, and there is no timer. A starving subject may therefore leave a fight it chose in order to eat; an attacker that is engaged with it outbids the meal.

**Curiosity is worth nothing under present threat** (§16): while the danger reading is above zero its goal scores 0, for a visit and a search alike, and a goal scored 0 is not carried on when a comparison is due (divergence 2.308). Limit: a foe merely in view of an unhurt body adds no danger, so it does not count.

**The dead are not threats (SURV-07, memo row 84 (1), TCK-20261020-A-DEAD-BODY-IS-NOT-A-PERCEIVED-THREAT).** Threat perception, emotional appraisal (hostile, ally, nemesis) and saliency read only the living: a dead body is in the neighbour view, but it is no perceived threat (the danger reading), it is no hostile or ally in `AppraisalSystem.evaluate_emotional_state`, and it earns no hostility bonus in `SensoryFilter.filter_saliency` (`src/engine/perceived_neighbours.py`). Grief, mourning and vengeance are unchanged: they read the death record, the relationship store and the corpse, not appraisal. (Measured: a raider kept fleeing three townsfolk who had died of a hazard, and starved.) Divergence 2.136, parity STRAT-285.

**An escalated need is never refused for capacity (SURV-07, memo row 84 (2), TCK-20261020-A-ESCALATED-NEED-IS-NEVER-REFUSED-FOR-CAPACITY).** A hunger or sleep goal that wins scoring at or past its escalation onset (0.6 of its line for hunger, 0.85 for sleep: `need_pull.need_is_pressing`) is admitted even when the subject's project capacity is full (`escalated_need_wins`, `src/ai/goals/escalation.py`, read by the capacity gate in `evaluate_strategic_intent()`). Nothing is evicted, abandoned or resumed to make room. Below the onset the cap applies as before. Divergence 2.137, parity STRAT-286. Both readings make the code do what this section and SURV-07 already say.

**The retreat goal bids what flight bids (replaces the wound escalation of divergence 2.139).** The retreat goal scores the bid with which flight wins the comparison of "One comparison", head start included, and zero when anything else wins (keeping away included) or nothing reaches the floor. The goal layer adds nothing to it: there is no low-health gate, no panic term, no bravery subtraction and no wound escalation of its own. Bravery acts through the strike's weight, and a wound through the harm of each threat. A retreat goal has no escalated-need capacity exemption (§4 capacity rules apply).

**A retreat begins and ends on the same present-threat test (TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT, divergence 2.156, parity STRAT-295).** `present_threat_to` (the danger reading above zero) decides both ends of a COMBAT_RETREAT project. The retreat goal scores zero unless flight wins the comparison, so low hit points alone adopt nothing (Chapter 2 §7: a flight needs a threat in sight). The rule is **threat gone AND clear of it**: the project COMPLETES (status COMPLETED, typed end `THREAT_CLEARED`, `ProjectState.ended_by`) when `present_threat_to` is false AND the subject has reached the retreat's destination (within `RETREAT_ARRIVAL_RADIUS`) OR no present threat has held for `CLEAR_TICKS` = 200 continuous ticks (`ProjectState.cleared_since`, the tick the window opened: a returning threat restarts it, a suspended retreat's window does not advance and restarts on resume, only a COMBAT_RETREAT has one); while no threat is present the retreat keeps walking to its destination. It is read from the state of the strategic phase's tick (`retreat_outcome`, `src/systems/strategic_systems/entity_target_objective.py`); the one predicate `objective_outcome` is shared by the evaluator and the strategic work queue, so the evaluation is scheduled on the tick the window opens or drops or the end is reached. The slot frees and the next selection is an ordinary re-decision: a hurt subject whose retreat has ended picks RECOVER on its own score (a hurt subject is wounded, so any hostile still in view keeps the retreat), a returning threat starts a new retreat through the scorer, and there is no hysteresis. Before this, a retreat project had no completion fact and held its slot (and the capacity gate's full count) until a need escalated past it: measured, one entity held it 1,350 ticks at full health; the first completion rule alone (adjacent or acting) ended 32 of 52 retreats adopted with no threat within 20 ticks and the scorer re-adopted them at the next selection call. A completed retreat earns no turning point, boredom change or reward (the evaluator's close path emits none). Flight, a retreat project's adoption and its completion read the one danger reading. Divergence 2.156, parity STRAT-295.

**A pressing need and a hostile (SURV-07 LAW P, memo row 88).** In the goal layer a need past its escalation onset (0.6 of its line for hunger, 0.85 for sleep) keeps its escalated pull unless a hostile ACTS on the subject: its last step closed the distance while it stands within 4 tiles, or it took health from the subject within one brain cadence (10 ticks). Past the starvation line (95) the hunger pull is kept even then. A hostile that is only seen, or stands still beside the subject, does not count. The tactical pass has no need path of its own, no hunt exemption and no separate low-health retreat: food at hand, the hunt's strike, flight and the current project's next step are bids in "One comparison". A subject with nowhere to flee to holds its tile, unless it turns on an engaged attacker (divergences 2.200, 2.295).

**Who gets a goal pass under load (STRAT-PERF-001, STRAT-377, divergence 2.284, TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT).** A body with urgent work (a failed action, a blocker, a project transition, a biological emergency, an expiring contract, a dirty record or a give-up record) is served on every strategic pass. The rest share the background sweep, which gets `max(1, budget - urgent)` slots. A body's goal pass is **due** every `step = cadence x ceil(sweep_interval / cadence)` ticks (the goal cadence of the profile, never more often than the sweep interval). Due bodies take the sweep slots first: with N living bodies sharing a due tick, each has a rank among them, and the first rank served moves by one on every due pass of that group. A body that stays eligible therefore gets a goal pass within `max(1, N - s + 1)` of its own due passes, s being the smallest number of sweep slots over those passes, which is at most `N x step` ticks (at cadence 20, one slot and 5 bodies: 100 ticks). A birth or death in the group, or a change of step, restarts the count; a stun or freeze does not. Bodies that are not due get the slots left over, so their other sweep work (concerns, craft or collect completion, clearing a closed target, the capacity cap, returning to town) can wait until their next due pass.

### A Meal Takes Time (TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME, divergence 2.381)

**What a meal is.** One unit of food from the bag, one unit from a carcass within 2 tiles, or the meal an inn sells. It is one action (the `eat` row: 20 ticks). A body has one action, so it eats one meal at a time. Food in the bag is eaten before an inn is paid.

**When it counts.** Hunger falls, the food is used up and the coin is paid only after the last tick, all together. Whether the meal can still be had is asked again then.

**What stops a meal.** A hit of 10 points or over 5% of health, the source being gone (the food, the carcass, an open inn), the eater leaving it, or the eater's own choice of something else. A stopped meal takes nothing and gives nothing. Rising hunger, other food at hand, an ordinary new plan and a reported cry for help do not stop it, and hunger does not wake a body from its meal.

**What forbids a meal from beginning.** An enemy that can strike the body where it stands and is acting on it (a skill's longer range and a wall between are not looked at). A sleep debt that would reach the collapse line before the last tick. A body standing in a doorway walks off it before it begins a meal of carried food; a carcass and an inn meal are eaten where they are.

**Two ticks before a meal.** A meal asked for on one tick begins shortly after. Hunger therefore wakes a sleeper only when it has room for the meal and two ticks more before a collapse.

**One visit to an inn is one meal.** The payment of the inn's meal also completes the hunger project that stands at that inn. Another meal there needs a new hunger project, chosen in the ordinary comparison of goals. Each unit of carried food or of a carcass is its own choice.

## 2. Interruption Resistance
To prevent "Goal Flickering" (rapidly switching between two similar goals), entities apply an **Interruption Margin**. For adventure-domain project routing specifically, this law only governs entities whose resolved `CognitionProfileDefinition.supports_adventure_routing` is `True` (`src/content/schema.py:100`) — see `docs/simulation/domains/adventure_contract.md` for the full eligibility gate. (System B's general goal-switching via `GoalRegistry` also uses `Switch_Allowed`/`Interruption_Margin`, independent of this eligibility gate.)

**Live tier-5 candidates (as of TCK-20261225):** three `GoalKind` scorers are registered in `GoalRegistry` (`src/ai/goals/__init__.py`) and compete in tier 5's `GoalRegistry.get_all_scores()` pass, each evaluated every tick `StrategicIntelligenceSystem.evaluate_strategic_intent()` reaches for an entity (subject only to per-entity `SystemCadence` throttling): `AdventureGoalScorer` (`GoalKind.ADVENTURE_ROUTE`, `src/ai/goals/adventure_scorer.py`), `SocialContractGoalScorer` (`GoalKind.SOCIAL_CONTRACT`), and `OccupationChangeGoalScorer` (`GoalKind.OCCUPATION_CHANGE`, §Tier 4 Economic row above). `AdventureGoalScorer` wraps the same opportunities → `AdventureRouteGenerator.generate()` → `AdventureDecisionService.decide()` sequence, unchanged, and its materialization branch (`src/systems/strategic_systems/intelligence.py`) uses the candidate's raw route score, not its normalized `GoalScore.utility`, when constructing the resulting `ProjectState` via `RouteToProjectMapper` — the other two bespoke-materialization candidates follow the identical raw-score-not-utility rule via their own dedicated `elif` branches in the same function (never the generic branch). The formerly-separate `AdventureDecisionPhase` pipeline phase (TCK-20260811-DELETE-ADVENTURE-DECISION-PHASE) — which ran its own duplicate route-generation/scoring pass every tick, silently superseded by this tier-5 path's later-merged, last-writer-wins result whenever both ran — has been deleted; its eligibility helpers (`_resolve_cognition_profile_id`/`_supports_adventure_routing`) relocated byte-identical into this same module.

```python
# Switching Law
Switch_Allowed = New_Goal_Score > (Current_Goal_Score + Interruption_Margin)

# Where:
Interruption_Margin = Profile_Resistance * resistance_multiplier
```
*   **Profile Resistance**: A value (0.0 to 1.0) defined by the entity's personality or class.
*   **resistance_multiplier**: A profile-defined constant (not a hard-coded 30.0); value varies by entity profile.
*   **Generalized Bypass**: While a project's lock is active, only a `detour`-kind candidate is exempt from the added normalized floor/percentage gate below — it is not exempt from the base retention-priority comparison above (`candidate_project.score > effective_current_score` still applies to it unconditionally, like every candidate). Every other candidate kind, from either scoring system (System A/`AdventureRouteScorer`, declared ceiling `~2.9`, see §6.6; System B/`GoalRegistry`, ceiling `100.0`), must additionally clear a dual condition while the lock is active: its own score, normalized to its own system's ceiling, must exceed both (a) the current project's normalized effective score (`current.score/current_max + retention_margin/_GOAL_UTILITY_SCORE_MAX`), and (b) a fixed urgency floor of `0.8`. `current.score` is normalized to the current project's own system ceiling (`current_max`), same as always, but `retention_margin` is deliberately always normalized against the fixed universal baseline scale (`_GOAL_UTILITY_SCORE_MAX = 100.0`) rather than `current_max` — `retention_margin`'s own raw range (0-30, from `interruption_resistance × resistance_multiplier`) was calibrated against System B's 0-100 range from the start, and is not a coherent value against System A's much smaller `~2.9` scale, where dividing by `current_max` would let the margin term alone (e.g. `9.0/2.9 ≈ 3.1`) structurally exceed any real candidate percentage and make a locked System A project un-interruptible regardless of urgency (TCK-20260811-INTERRUPTION-BYPASS-RETENTION-MARGIN-SCALE-BUG). This generalizes the old "Danger score above 80" special case (which only ever applied to one concern kind on one 0-100 scale) to any kind on either scale. As of `TCK-20260811-SOCIAL-CONTRACT-GOAL-SCORER`, `SocialContractGoalScorer`-materialized projects also land on System A's `~2.9` ceiling once materialized (any real `ProjectKind`-typed candidate does, by `_score_scale_max()`'s `isinstance` check) — "System A" here means "any `ProjectKind`-typed candidate," not specifically adventure.
*   **Escalated Need Takes The Switch (SURV-07, STRAT-359)**: A hunger or fatigue candidate at or past its escalation onset (the pressing test of "Standing Needs Escalate") takes the switch from a live current project of another kind, past the lock and the retention margin, while no present threat (`present_threat_to`, the tier-1 test) exists; the current project is suspended and the need project becomes current in the same update, as for any win. A current project that is itself a need project (hunger or fatigue, by kind) is excluded: between two needs the ordinary comparison decides. This sits before the lock block, so a still-locked current is released even where the lock's own threat-resolved test is not met. Every other case is the lock-and-margin decision above, unchanged. Limit: whether the suspended project resumes in time, and the effect on a combat current, are measured, not guaranteed (divergence 2.228).
*   **Threat-Resolved Early Release (STRAT-236)**: Before the dual-condition gate above is even entered, the lock itself (`lock_until_tick > current_tick`) is treated as already expired — the entire locked-branch block (detour exemption and dual-condition gate alike) is skipped, falling straight through to the same base retention-priority comparison (`candidate_project.score > effective_current_score`) that an unlocked or detour-kind candidate already uses — when the entity's HP ratio exceeds `0.8` **and** no alive hostile entity of a different faction is within radius `10.0` of the entity's position, evaluated via the module-level `_threat_resolved()` helper (`src/systems/strategic_systems/intelligence.py`). This check only runs when the caller supplies a real `AuthoritativeState` (`evaluate_project_switch()`'s `state` parameter, default `None`); with no `state`, the lock is evaluated exactly as if this condition did not exist. Originally `AdventureDecisionPhase`-only, this early-release condition was relocated and generalized to any caller with `state` in scope — including System B's `evaluate_strategic_intent()` — by `TCK-20260811-THREAT-RESOLVED-ARBITER-RELOCATION`. Purpose: prevents cascading 10-tick relocks from creating >50-tick dead windows after combat resolves (D06 F2 — 200-tick activation delay).

---

## 2a. Regional Danger (LEG-RPG-116)

There is no goal for making a dangerous region safer today (retired by TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING; a stabilize project loaded from an old save ends on the body's next goal pass, `GOAL_RETIRED`).
A future one needs a cause the body knows of as its target, and an end when the cause is gone or the body gives up.

---

## 3. Strategic Memory: Leads & Blockers
Entities maintain a mental map of the world through two primary data structures.

### Leads (Knowledge)
A `Lead` is a stored piece of information about a resource or location.
*   **Subject**: What the lead is about (e.g., "Iron Ore").
*   **Detail**: Where it is located (e.g., `(45, 12)`). Only a PRECISE or EXHAUSTED lead may hold a coordinate (an EXHAUSTED one keeps the coordinate it failed on). A VAGUE or APPROXIMATE lead names a region (`area_region_id`) and no coordinate, on every writer and every demotion (KNOW-05). Until the area band lands (TCK-20261216-AN-APPROXIMATE-LEAD-NAMES-AN-AREA-BAND-NARROWER-THAN-ITS-REGION), APPROXIMATE carries the same information as VAGUE. A coarse location lead with no place name and no region drives no detour. Limits: a region-only lead feeds the material route (`told_area.material_destination` -> `region_walk_target`); an access or danger blocker gets no detour from a region-only lead (S3).
*   **A region lead for a material the subject is blocked on**: outside the region it walks to the open tile nearest the region's centre; inside, it looks from cell to unswept cell of that region only. Once its look there has begun, a way round that leaves the region for a few tiles keeps the cell it was going to; it is not sent back to the centre. A node it then knows becomes the destination. A tick counts only while the body is inside the region and its navigation target is where this search sends it; walking there from outside, eating, resting or fleeing counts nothing. `lead_search_ticks` (200) counted ticks mark (intent kind, subject, region) searched in its spatial memory. A region that has been the destination for `lead_search_give_up_ticks` (800) without that is given up: it is **not** marked searched, and the next told region becomes the destination. Only the selected region is timed. The selection stays with it until it is searched or given up (a region that reopens does not take it back), its time starts afresh each time it becomes selected, and the next one is the first eligible region in lead order. Either way no lead for that pair is taken up for `lead_search_recheck_ticks` (600). All three numbers are unmeasured guesses (data: `perception_settings.yaml`). A region lead gives no detour suggestion.
*   **The search does not know why the body searches**: walking, looking, counting, giving up, the searched mark and the recheck are one lifecycle. A policy per intent kind supplies only which (subject, region) searches are wanted, whether one is found (from what the subject knows or perceives, never the true map) and which one is selected. `material` is the only intent kind. An area search is for **fixed things only** (a vein, a food source, a building kind), never a moving subject. Records are keyed (intent kind, subject, region). The cells a body marks as looked at are not split by intent; sharing those marks across intents is a later option.
*   **Guild visit**: tells of veins anywhere in the world, as VAGUE leads naming the vein's region and never its tile. Limit: the guild reads the true map (stopgap, owner #1093 7791882043) until guild records written from member observations replace it (TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS). A vein outside every region is not told of.
*   **Certainty**: High, Medium, or Low. Certainty decays over time if the information is not refreshed.

### Lead Contradiction Testing (E42D; TCK-20260824-LEAD-CONTRADICTION-WIRING)
Beyond time-based decay (§5), a lead can also be invalidated *immediately* when its claimed
destination is inconsistent with current world state. `LeadContradictionSystem.enforce()`
(`src/engine/pipeline_phases/lead_contradiction.py`) runs as the `lead_contradiction` phase of
`AuthoritativeApplyPipeline.refine()` (phase 32, between `strategic_intelligence` and
`near_death_hardening` — see `docs/engine/authoritative_pipeline.md`), scanning every alive
entity's non-`EXHAUSTED` leads in deterministic sorted order every tick.

Contradiction testing is per-`LeadKind`, via `_is_lead_contradicted()`:

| `LeadKind` | Contradiction test | Coverage mechanism |
| :--- | :--- | :--- |
| `location` / `resource` | Subject resolves to a resource node whose `remaining_charges <= 0`. | State-scanned in `_is_lead_contradicted()`. |
| `person` | Subject's entity id is absent from `state.entities`, or resolves to a non-`alive` entity. | State-scanned in `_is_lead_contradicted()`. |
| `object` | Subject does not match any ground item's or chest item's `item_id` (absence is the failure signal — opposite polarity from `location`/`resource`). | State-scanned in `_is_lead_contradicted()`. |
| `event` | Subject does not match any `local_scars` entry's `source_event_id`. | State-scanned in `_is_lead_contradicted()`. |
| `concept` | Not state-scanned — always returns "not contradicted" from this phase (explicit no-op, same shape as the pre-existing `information` kind). | Routed instead through `BeliefContradictionService.detect()` at the observation call site (`ObservationBeliefBridge.process_observation()`, `src/domains/information/bridge.py`, for `claim_failed_search`/`region_danger_seen` observation kinds) and `InformationBeliefPhase.apply()` (`src/domains/information/phase.py`), not the world-state scan above. |

On contradiction, the lead is marked `certainty=EXHAUSTED`, `test_outcome="FAILURE"`,
`failure_count += 1`. The originating `InformationProvider.reliability_score` is decremented by
`0.1`, floored at `0.1`. A new `UnknownFact(subject=lead.subject, reason="lead_contradicted",
priority=0.7)` is regenerated, so the body may start asking again (next section). A `belief_contradiction` `SimulationEvent` and a
`lead_contradiction_resolved` `SimulationEvent` are emitted for both kinds. All mutations are
typed `StrategicUpdate`/`EntityUpdate` records merged through the authoritative pipeline — no
direct state writes. See `docs/parity_ledger/strategic_cognition.yaml` (`STRAT-230`) for parity
status.

### Asking About An Open Question (TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES, divergence 2.379)
An `UnknownFact` with a priority above 0.5 is an open question. It starts an `INFORMATION_SEEKING` project only under these rules:

*   **Somebody to ask.** The body itself knows (holds a creature card of) a registered information provider that is alive and active (`people_to_ask`, `src/core/creature_cards.py`). Without such a person the question stays noted and takes no project place. The world's list of providers is never searched for strangers.
*   **Once at a time.** One asking project about the same thing at most, read from the body's own projects. After any end the body waits `BLOCKER_QUIET_SPELL_TICKS` before it asks about it again.
*   **Not after an answer.** A lead that somebody gave after the question was noted, and that has not proved wrong, answers it, also when it has grown old. A lead that proved wrong, or the same question noted again later, opens it again.
*   **It always ends.** `ANSWERED` (COMPLETED) when the answer is given; `REFUSED` when the person asked does not accept; `NOBODY_TO_ASK` when nobody it knows is left to ask; `TIME_SPENT` after `SUSPENSION_TTL_TICKS`. The last two are checked at every strategic decision, so stuck projects of an old save end at the next one.

No shipped world registers an information provider yet, so today every open question stays noted.

### Blockers (Problems)
A `Blocker` is a reason why a goal cannot be achieved. The `BlockerKind` enum (`src/core/strategic.py`) defines the authoritative set of blocker kinds:

*   **`access`**: A path is blocked, a location is unreachable, or navigation is oscillating. Congestion (too many entities in an area) is also reported as `kind="access"` with `subject="congestion"`. Navigation failures reach blocker inference through `NavigationComponent.last_failure_reason`. Any action writer may set a failure code; ONLY a successful movement step clears it (`NavigationUpdate.failure_reason_clear`); an update with neither leaves it unchanged. A stale failure therefore never re-files an access blocker after the subject has moved on (TCK-20261117-A-NAVIGATION-FAILURE-REASON-IS-NEVER-CLEARED-AND-KEEPS-FEEDING-BLOCKER-INFERENCE). A move of any kind (the subject's own step, a swap, a yield displacement) leaves the reason clear; `InformationBeliefPhase` reads a non-None reason as a failed search for the lead whose subject the actor's objective targets, so a body that has just moved no longer emits `claim_failed_search`.
*   **`material`**: Missing items, resource node unavailable, out-of-stock, or liquidity exhausted.
*   **`inventory`**: No more physical space (slot or weight capacity exceeded).
*   **`capability`**: Action or navigation is blocked due to entity capability limits (e.g., entity cannot perform the required action type).
*   **`social`**: Goal blocked by social relationship constraints.
*   **`group`**: Goal blocked by group composition or group-level requirements.

### Grief Urgency & Nemesis Relations: Two Injection Paths (TCK-20260824-GRIEF-NEMESIS-REACHABILITY)

Grief-urgency `ConcernState`s and nemesis-relation `BlockerState`s (E43F/E43G) are injected via
two structurally different paths, distinguished by whether a live `Kernel`/`ApplyPath` exists at
injection time.

**Path 1 — Episode boundary (pre-existing, both mechanisms).** At the start of each campaign
episode, `CampaignOrchestrator._build_initial_state()` calls `GriefUrgencyImporter.apply()` /
`NemesisRelationImporter.apply()` (`src/domains/campaigns/grief_urgency.py:65-79`,
`:124-133`) for every `GriefUrgencyModifier`/`NemesisRelation` carried forward in
`CampaignState.grief_urgencies`/`.nemesis_relations`. Both `apply()` methods return a **new**
`EntityState` with the concern/blocker merged directly into `entity.strategic.concerns`/
`.blockers` — a direct-return mutation shape, not a `StrategicUpdate`. This is only
architecturally safe because it runs before any `Kernel` instance (and therefore any
`ApplyPath`) exists for the episode; there is no live tick to bypass. `CampaignState.grief_
urgencies`/`.nemesis_relations` are themselves populated at the *previous* episode's teardown by
`CampaignOrchestrator._advance_grief_urgencies()`/`_advance_nemesis_relations()`
(`src/domains/campaigns/orchestrator.py:214-221`), which detect new grief from `entity_death`
narrative entries and scan cumulative social-memory interaction history for repeated antagonism,
respectively.

**Path 2 — Mid-episode, tick-time (new, grief only).** A live ally death detected *during* a
running episode now injects the same `grief_ally_{dead_ally_id}` `SOCIAL_THREAT` concern within
the same episode, through the authoritative pipeline rather than a direct `EntityState` return:

1. **Detection reads state (decision 80, grief as state).** `pending_grief_triggers(state)` (`src/core/grief_triggers.py`) is a pure function of
   `AuthoritativeState`: every body with `lifecycle.active == False` whose `lifecycle.death_record.tick == state.tick - 1` (it died on the previous
   tick, the lifecycle resolver wrote the record) is a death owed a grief, and every still-active entity whose stored trust toward it
   meets `ALLY_TRUST_THRESHOLD` (`0.30`, `src/core/social_constants.py`) yields `(griever_id, dead_ally_id, urgency)` with
   `urgency = round(min(1.0, trust * 0.8), 6)`, the formula `CampaignOrchestrator._advance_grief_urgencies()` uses. Nothing depends on the
   observability mode.
2. **The watermark is typed state.** `AuthoritativeState.grief_drained_tick` (default `-1`) is the newest death tick whose triggers have been applied. It
   is written only through `StateUpdate.grief_drained_tick_set` and the apply path, in the same update as the `StrategicUpdate`s, and a death whose tick is
   at or below it is never owed again. It is in the canonical data and the replay fingerprint only once it is not `-1`, so every state without a grief
   drain keeps its digest. There is no kernel-side list.
3. On a tick's `_phase_resolution()`, `Kernel._drain_pending_grief_triggers()` converts each owed trigger into a `StrategicUpdate` via
   `GriefUrgencyImporter.build_strategic_update()` (`grief_urgency.py`) — built from the same `_build_grief_concern()` helper Path 1's `apply()` uses, so
   the concern id/shape cannot drift between the two paths. The `StrategicUpdate` is merged into that tick's `entity_updates` (`EntityUpdate.merge()`,
   preserving any decision system's own update for the same entity) and committed through the normal `AuthoritativeApplyPipeline.refine()` /
   `ApplyPath` route, together with `grief_drained_tick_set`. The mutation therefore lands one tick after the death, as before.
   `Kernel._phase_observability()` only reports: it builds a `GriefUrgencyTriggeredEvent` from the same function and emits nothing when observability is
   `OFF`; the authoritative outcome is the same either way.
4. **Last-tick edge case:** a death on an episode's *final* tick has no subsequent tick to drain into. `Kernel.drain_pending_triggers_at_teardown()` is a
   one-shot resolution+apply flush against the current (final) state — the same owed triggers from state, the same commit route, no other kernel phase,
   `tick`/`world_time` not advanced — and it sets `grief_drained_tick`, so a second flush, or a resume from a checkpoint taken after the death tick, applies
   each trigger exactly once. `ScenarioRuntimeService.flush_pending_grief_triggers()` invokes it, and `CampaignOrchestrator.run_episode()` calls that
   before reading `svc.final_state`.

**Nemesis relations do not (yet) have a mid-episode path.** `NemesisRelationImporter.
build_strategic_update()` (`grief_urgency.py:135-150`) exists for architectural symmetry with
`GriefUrgencyImporter`'s pair, but is not wired to any live call site: nemesis-relation formation
requires `NEMESIS_EPISODE_COUNT >= 2` (`grief_urgency.py:28`) distinct *episodes* of antagonism
history — a cross-episode aggregate that cannot be evaluated from a single live episode's data —
so there is no natural mid-episode trigger condition for it, unlike grief (a single death event).

**Reachability.** `CampaignOrchestrator.run_episode()` — the entry point both paths above
ultimately run under — is now reachable from a real production entry point for the first time:
`tools/calibrate_simq.py`'s new `campaign_life_arc` SimQ profile drives a new
`_run_campaign_engine()` branch (`tools/calibrate_simq.py:364-415`) that constructs a
`CampaignOrchestrator` and calls `run_episode()` in a loop, previously reachable only from tests.
Both `grief_urgency_triggered` and `nemesis_relation_formed` `SimulationEvent`s
(`event_category="social"`) are scored by the SOCIAL SimQ pillar
(`src/simulation_quality/scorers/social.py`).

---

## 4. The Project Lifecycle
Strategic goals are broken down into a multi-step hierarchy.

1.  **Directive**: High-level intent (e.g., "Improve Defense").
2.  **Project**: A specific actionable goal (e.g., "Craft Iron Breastplate").
3.  **Objective**: A granular, atomic step (e.g., "Travel to Forge", "Interact with Anvil").
4.  **Action**: The raw engine command sent to the simulation.

### Project Capacity Counts Live Projects (TCK-20261007-STRATEGIC-CAPACITY-GATE-COUNTS-TERMINAL-PROJECTS-SO-NO-NEW-PROJECT-KIND-CAN-START)
`CognitionProfile.max_active_projects` bounds the projects an entity is working on. Only a **live** project, `ACTIVE` or `SUSPENDED` (a suspended one can be resumed), occupies that budget; a `COMPLETED` or `ABANDONED` project is a record and never counts (`is_live_project`, `live_projects`, `has_project_capacity` in `src/core/strategic.py`). Every capacity check and trim reads that one predicate: the goal competition in `evaluate_strategic_intent()` (with `max_active_projects` live projects held, a goal that would need a new place is left out before the pick: see "No Free Place" below), `DetourSuggestionSystem.enforce_bandwidth`, `CapacityEnforcementPhase`, `GuildNeedScorer` and `GuildAction.visit`. A trim only ever removes live projects over the limit; finished records are never trimmed and never evict a live project. Before this change every stored project counted and nothing removed the finished ones, so an entity that had ever held `max_active_projects` projects could never start a new kind of project (`docs/guidelines/intentional_divergences.md` §2.77). The finished records still accumulate in `StrategicComponent.projects` (they are not pruned) and the lookup that decides which stored project a winning goal continues, resumes or supersedes reads only **live** records (`same_kind_record`, `src/core/strategic.py`; divergence 2.143): the current project when it is of the goal's kind (the same kind type: a goal kind never matches a project kind that shares its name), else the newest live record of that kind by `created_tick` (an `ACTIVE` one before a `SUSPENDED` one), never a `COMPLETED` or `ABANDONED` record; storage order plays no part. **One live project per kind is resumed or superseded by target**: when the live record's typed target equals the candidate's (`project_target_matches`: `target_entity_id` when either side has one, else `target_id`; both absent is a match) the current project continues; a suspended one, or an active one that is not current, is taken up when no other live project is current, and otherwise goes through the same switch check as any candidate (margin and lock), never a same-target duplicate; when the target differs and the candidate wins `evaluate_project_switch`, that one newest live record is ended (`ABANDONED` with `ended_by` `SUPERSEDED_BY_TARGET`) and the candidate is created and made current in the same update, so the live count is unchanged and the gate is not consulted; a candidate that loses the switch ends and creates nothing. A kind with no live record needs a place. **A live need project is outside both trims (SURV-07).** `live_projects_in_the_trim` (`src/core/strategic.py`), read by `DetourSuggestionSystem.enforce_bandwidth` and `CapacityEnforcementPhase`, leaves ONE live hunger project and ONE live sleep (fatigue) project alone: the current project when it is of that kind, otherwise the newest by `created_tick`. Every other live need project counts toward the limit and is trimmed like any project, so an entity switching between hunger and sleep holds at most the limit plus two. One live `leave_land` project stands outside them in the same way (divergence 2.372). `has_project_capacity` still counts all live projects for ordinary admission; the trims exempt one need project per kind (the escalated-need admission rule above, not the count, lets an escalated need in; since a kind with a live record is continued, resumed or superseded without a new place, that rule matters for a need kind the entity holds no live project of). Divergence 2.137.

### Hunting: How Far, Which Prey, And Where To Look (TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH, TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY, TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT, divergence 2.383)

The rules name no kind: any body hunts that is hungry enough (`HUNT_HUNGER`), eats what the other body is made of and is not forbidden it by its taboos.

*   **Noticing is the reach.** A hunt may start on any prey the hunter perceives by its own senses, inside its home range if it has one, and is kept while the quarry is perceived. Darkness, size, stillness and the kind's senses decide how far that is; no number of tiles does (`src/engine/huntable_prey.py`). Fights, contracts and reports keep their own distance.
*   **Nobody is left out of the count.** The prey is picked from everything the hunter perceives, not from the few bodies that stand out most, and the companions of both sides are counted over the same reach. The nearest is taken, ties by id.
*   **Waking in time.** Prey coming into reach wakes the decision of a body hungry enough to hunt, as a fight in sight does. It is no danger: it adds nothing to the threat reading.
*   **A hunt keeps its quarry.** It changes to another prey only when the walk to that one takes less than `hunt_switch_travel_share` (half, `pursuit_settings.yaml`) of the walk to the quarry, and never while the hunter swings, has the quarry in reach or has already hurt it. A quarry it no longer believes it can take, because company joined it, is left for any other prey it would hunt; with none in sight the hunt is held while the quarry is perceived. The project stays; the step for the quarry left behind ends FAILED. A strike at some other body pauses the hunt like any project, and the hunt taken up afterwards chooses afresh.
*   **Where it last saw game.** The place of the nearest prey it perceives is remembered as one known place (`sighting:prey`; the newest overwrites). A search by a body hungry enough to hunt goes there first, unless the body has searched that ground since; a body less hungry passes it by, as it would not hunt what it found. It is forgotten after `prey_sighting_ticks` (a day), or when a body hungry enough to hunt has come as near as a searched cell asks (`search_mark_tiles`) and perceives nothing it would hunt, so a place somebody else stands on is given up too. No other reader of known places takes it: it is no thing that stands somewhere, and it is not passed on as news.
*   **Living game is one of the foods a search looks for**, for a body whose diet takes meat and whose senses reach a small still body by day. It can open a search and never closes one. By night, from `search_night_hunger_line` on, one kind of food the body could still perceive is enough to search by, and ground looked over that way gets the short night mark.
*   **Starving, it dares an equal.** Below the starving line a hunter starts only on prey it believes it can overcome. At the line (95) it also starts on prey of its own strength band, by the one power judgement, if it can eat it. The same test holds where a body asks whether it may start on one that could eat it. How the other body reads the hunter does not change, and it may strike back.
*   **Events.** `hunt_started` when a body sets out after one prey, with the distance in tiles, and `hunt_ended` when it leaves it: `prey_dead` (whoever killed it), `switched`, `died` or `given_up`. On changes only, unscored.

Limits: a change of prey is weighed only at the strategic pass (about every ten ticks). A chase ends when it stops gaining (divergence 2.361), not after a time; but a hunt on prey that is seen and cannot be reached, or that has become too strong, is held while the prey is perceived, and the hunter stands (TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS). A hunter does not prefer prey that is easier to catch. Until a hunter has fought a body it judges it by what it believes of the kind, so the equal it dares may really be stronger. The distances, the share and the day are first values, not measured.

### No Free Place (TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE)
With `max_active_projects` live projects held, a goal needs a place when no live record of its kind exists and it is not an escalated need. Leaving land that harms the body needs none either ("Leaving Land That Harms" below). Such a goal is left out **before** the pick, so the next goal in order is taken if it clears the winner floor and has a target. Nothing is evicted or trimmed, and when no goal fits the current project goes on.
Beside a live current project, a paused record contests it through the switch check, as a new goal does (lock, margin, escalated need): it resumes only on a win, and the outgoing project is then paused with its clock. With no live current project it is resumed at once. A goal that loses the switch check does not leave the running project without its next step: any re-point the running project's own goal makes to its own record is taken (the next search cell, a known way, the meal after earning, the next round, another resting place, a reported enemy that is now seen), and nothing else is made or resumed. A project that a won flight or strike suspends in this tick is not written `ACTIVE` again by the goal pass of the same tick.
A goal the current project already serves needs no new place (`current_project_serves`): an adventure route, social contract or occupation change stores its project under a `ProjectKind`, so when such a goal comes up while a `ProjectKind` project is current, that project goes on and no lower goal is tried, except an escalated need.
Limits: the stored project does not say which of those goals made it, so a contract goal can keep an adventure project going. With no such current project, those three goals are left out like any other. On the unlocked path the switch check compares raw scores across the two score scales, so a weak goal can take over from a `ProjectKind` project; with a higher goal left out this now happens at full places too.

### The Price Of Land (TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT, divergence 2.371)
A goal is worth less when the land it leads over, or the land it keeps the body on, harms that body. `land_cost` (`src/engine/land_cost.py`) gives the price: 80 (the recover bid's own health weight) times the share of the health the body **has left** that the goal would take, at most 80. So the same land costs a wounded body more, and a kind that endures it nothing.
*   **Ticks counted:** the steps of the straight way at the body's own pace, as far as it stands on or sees the land, plus the stay at the target when the target's land harms it. The stay is the act's own length where its scorer knows one (a shift, a node, a step to food, a look), nothing where the goal only walks or ends on arrival, and otherwise the goal's row in `data/content/world/hazard_settings.yaml` (10 ticks for a meal at a house, 300 for the rest). Only ticks still to come count: a running act pays for what is left of it.
*   **Where it is taken off:** once, from every goal's score in the one goal competition, before the score modifiers, never below 0. The running goal is scored in the same list, so a goal has one price before it is chosen, while it runs and on the land itself: a body that crosses bad land for food does not turn round at its edge. A pressing need's addition is cut last. The time of day does not change the answer.
*   **Every goal kind has a row, priced or not,** and a kind without one stops the run. Not priced: a retreat (a flight never loses to the land it runs over), leaving itself, and `social` (no place).

Worked on paper: a healthy human on level 2 natural land pays 4 points for crossing 60 ticks and about 20 for a stay of 300 ticks; at a third of its health about 70. A goblin pays nothing there.

### Leaving Land That Harms (TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT, divergence 2.372)
A body whose land takes health from it is offered one more goal, `leave_land`: walk to the nearest harmless tile of the resting-tile search, or else to the nearest harmless place it knows, and end ON that tile. It bids exactly the winner floor (20) and stands in the last place of the competition, after the modifiers and the sort. So it wins exactly when no other goal is still worth the harm of its land, or when there is no other goal; at a tie the other goal goes first, and boredom or the hour cannot silence it.
*   Against a running goal the ordinary margin holds, so a running goal gives way once its priced score is below 11, not below 20; that keeps a body at the edge from changing its mind every pass.
*   It ends COMPLETED when the land under the body takes nothing, and records `left_harmful_land` once.
*   It needs no free project place, and one live `leave_land` project stands outside both capacity trims, as one hunger and one sleep project do. So a body with all its places taken walks off and drops no waiting project and no accepted contract for it.

### No Fighting Place On Worse Land (TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER, divergence 2.373)
In a fight, and when it closes up to its group, a body leaves a place it does not need alone when the land there takes more health from it per tick than the land it stands on: the far side of the enemy (bracketing), the point ahead of a runner, and the point where its walk to the group would end. In a fight it goes on to the next thing it would do: strike, or close in on the enemy itself; a body that closes up to nobody stays where it is. Cover is the nearest hidden tile whose land takes no more than the land underfoot. A body that endures the land takes the place. Going at the enemy is not covered, since the goal of the fight paid for that land, nor guarding an ally, nor a flight.

**Limits of these rules.**
*   Land between the body and its target that it does not see is not priced, and the route search still does not go round harmful land. Two places for one goal are not compared by their land: the nearest is chosen, then the goal as a whole is priced.
*   The hazard level is read as it is now, also for a place the body only remembers.
*   A project that no goal of this competition scores is not priced: an adventure route without a place, or one of the goals above that share a `ProjectKind`. Once unlocked such a project gives way to leaving at once, since its stored score is small. A detour (score 50 or more, made before the goals are weighed) is not priced either and does not give way: it holds the body until it ends.
*   A walk off the land that another goal interrupted takes its tile anew when it is taken up again. If the body came off the land some other way, the paused record keeps its project place until the suspension bound below ends it, and no `left_harmful_land` is recorded.
*   A decided flight and a collapse are not goals of this competition and are untouched.
*   A new goal's lock can hold a **hurt or threatened** body up to 10 ticks longer, a contract's up to 50. A body above 80% of its health with no enemy near is not held by it ("Threat-Resolved Early Release").
*   A goal whose stay has no act of its own pays its whole stay for as long as it lasts, so a body can leave such a stay and come back. A goal that pays for the way only (a search, curiosity, the rounds) can take a body in again in the same way.
*   With no harmless tile or place known there is no goal, and the body goes on as it did.
*   The tile a skirmisher steps back to (kiting) and the point a vanguard charges to are still picked with no look at the land.
*   A strike in defence needs no goal, so the land at an enemy that attacks or closes in is not priced.

### A Way To Food That Cannot Help Now Ends (TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL, TCK-20270101-A-PLANT-EATER-STARVES-BESIDE-A-BARE-PLANT, divergence 2.375)
A hunger goal that is under way ends (`ABANDONED`, `PLACE_GONE`; `hunger_way_closed`, `src/ai/goals/live_record_route.py`) at the body's next goal pass, and the same pass chooses what comes next, when its own way has closed:
*   **The plant is bare.** The body itself remembers the plant (or other node) it eats at as not open. It does not wait for it: a body does not know how long a bare plant stays bare. Its memory of the plant keeps it from choosing the same one until it sees it open again, so it goes to another it knows, or searches.
*   **It cannot see to search.** The goal is a search and the perception probe says TOO_DARK. Sleep, rest and the others bid as at any other hour; the search opens again by itself when the probe passes. Only searching blind is barred: a body that remembers a place that can feed it walks there in the dark, one that sees or smells at night searches on, and the rule from the starving line on is unchanged.
*   **It has searched everything.** The goal is a search and every cell of its area is swept (the search step's own SEARCHED_OUT). It opens again when a mark has faded or the body learns of a place with food.

A carcass, a building and a living target end by their own rules. A body that can already pay for a meal and knows no place that serves one takes one look at a town it knows through any place there that did not refuse it, whatever that place serves and with or without goods to sell: an inn may stand beside a shop. The look waits, like every farther look, until the nearer cells are swept or `search_look_wait_cells` of them are marked; it is over when that cell is searched, and the cell's mark keeps the body from going back until it fades. No building helps a body that keeps no coin.

**Limits.** A body that is hungry in the dark, has slept enough and has nothing else to do stands without a goal until sleep bids again; so does one that has searched everything. A homed body outside its range that heads home as its search step ends that walk too when it cannot see to search. A body that goes to sleep hungry wakes hungrier; it can starve no sooner than one that stood awake, since neither eats before morning.

### A Suspended Project Is Bounded (TCK-20261020-SUSPENDED-PROJECTS-ARE-NEVER-RESUMED-SLOT-LEAK)
A `SUSPENDED` project counts as live (above), so one that never resumed held its slot for the subject's whole life: a subject with `max_active_projects` suspended records could start no new kind of project (every winning goal was refused a place). A suspension is therefore finite. `ProjectState.suspended_since` is the tick the project became `SUSPENDED`; every writer of that status sets it (`suspend_record`: `evaluate_project_switch`, the tactical threat suspend, the near-death interpretation) and `resume_project` clears it. A project `SUSPENDED` for `SUSPENSION_TTL_TICKS` (200) ticks ends (except a held quest, which keeps its own deadline): status `ABANDONED`, `ended_by` `ProjectEnd.SUSPENSION_EXPIRED`, set once through `end_record`. The bound is one for every other project kind, the exempt need projects included. A paused errand whose own time is over (its brief's `until_tick`: a curious search, an ask, a lesson) ends in the same pass, `ABANDONED` / `TIME_SPENT`, before the goals are scored, so it never takes the running goal's place only to end (TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING, divergence 2.377). A suspended record with no clock (a checkpoint from before the field) is stamped with the tick on first sight, and its age counts from there.

A suspended project resumes only when its kind wins goal selection at a matching target and, beside a live current project, also wins the switch check (`route_live_record`, divergences 2.143 and 2.322), or when a detour completes.

A goal may name the record it pursues (`GoalScore.project_id`; the quest goal does). Routing, the capacity check and the live score then use that record at any target (a named paused record still passes the switch check), and a lookup by kind never returns a quest, so another goal of its kind neither takes it up nor ends it. A finished detour goes back to the project it interrupted, the one suspended on the tick the detour was made; if that project has ended meanwhile, nothing is resumed and the goals compete. Divergence 2.315.

The expiry pass runs first in the subject's strategic pass (`suspension_expiry_update`, before the worker fast-path, the objective-resolve return, the detour block and goal selection) and is staged as a `StrategicUpdate` applied by the authoritative path; the freed slot counts on the same call, and an expiring current project clears `current_project_id` and `current_objective_id` in the same update. The pass runs when the subject's strategic pass runs, so the bound a subject shows is `TTL + cadence - 1` ticks (`SystemCadence.strategic_intelligence`: 10 by default, so 209; 20 under `PROD_SMALL`, the gate-world profile, so 219). Unchanged: the live predicate (divergence 2.77), the trims, the escalated-need admission, and no eviction to make room. A project that would have been worth resuming after 200 ticks is lost and is rebuilt as a new project if its goal wins again. Divergence 2.212.

### Death Ends Every Live Project Of The Dead Body (TCK-20261031-DEATH-CLOSES-NO-PROJECT, divergence 2.226)
When a subject dies, every live project it holds, `ACTIVE` or `SUSPENDED`, ends `ABANDONED` with `ended_by` `ProjectEnd.DEATH` (through `end_record`, the one writer of `ended_by`), and its current project and objective are cleared. The update is staged in `LifecycleSystem.resolve_lifecycle`'s death block, the sole death authority, as one typed `StrategicUpdate` applied by the authoritative apply path; it covers an old-age death, whose body keeps `combat.alive` True, because it keys on the lifecycle death. A project this tick already ended or removed is not ended again; a record is never deleted, and a `COMPLETED` or `ABANDONED` record is left as it was. Limits: a passive HP death is classified one tick after its `alive=False`, so its end lags that tick; a dead body's quest project ends `ABANDONED` while the quest domain's own `quest_status` is unchanged.

### A Rewarded Quest Ends Its Project Record (TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT, divergence 2.264)
A quest is a project record (`QuestState`) with its own `quest_status`. When the reward is granted (`REWARDED`), the record ends `COMPLETED` in the same apply and no longer counts against `max_active_projects`; if it was current, the current project and objective are cleared. While the quest is complete but unpaid (`COMPLETED`, `REWARD_PENDING`) the record stays live, so the reward can be retried. The quest goal (`GoalKind.QUEST`) walks to a survey place, or to where a hunted species is seen, and continues the one record; its bid weighs the reward against the next level and the coin the body is short of, less believed danger and distance (`docs/simulation/quest_contract.md`). An unfinished quest ends `ABANDONED` / `EXPIRED` 4800 ticks after it was taken. A quest that ended is not advanced or paid by a later kill. Limit: an unseen quarry is not looked for.

### A Blocker Has A Lifecycle That A Re-Inference Does Not Erase (TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION)
A `resolve_blocker` project that is still unresolved after 50 ticks ends `ABANDONED` with `ended_by` `ProjectEnd.BLOCKER_TIMEOUT` (through `end_record`), and its blocker is suppressed so the scorer does not rebuild the project at once. The blocker (`BlockerState`) carries that lifecycle: `failure_count` (the timeouts of this blocker) and `suppression_until_tick`, which after the n-th timeout is `100 x 2^(n-1)` ticks from the timeout, capped at 800 (100, 200, 400, 800, 800, ...). Before this change the inference of the same blocker (`infer_blockers`, from the subject's own failures and navigation counters) replaced the stored record wholesale, which erased the suppression about two ticks after it was set, so the same project was rebuilt every 80 ticks. A re-inference now **merges** into the stored blocker: it refreshes only what is observed (`last_seen_tick`, severity, `resolved`) and keeps `failure_count` and the suppression, so the backoff accumulates across episodes. A new blocker is stamped with its `last_seen_tick`. Both new fields are appended last, omitted from the canonical dict while at their default (0, None) and restored by `FIELD_RULES` on an old checkpoint.

The congestion blocker (`blocker_congestion`, inferred from a wait count of 5 or an oscillation count of 3, both reset by every replan) has no resolution rule, so it ends by a **quiet spell** of 200 ticks of observable quiet (`BLOCKER_QUIET_SPELL_TICKS`): it is removed (`blockers_remove`) only when no `resolve_blocker` project naming it is `ACTIVE` or `SUSPENDED`, and `tick >= max(last_seen_tick, suppression_until_tick, `last_project_end_tick`) + 200`, where `last_project_end_tick` is the blocker's own record of the latest end of a resolve_blocker naming it, written by the SAME update that ends the project (the 50-tick timeout, the suspension expiry pass, a supersede, the rejection backoff), so it holds even if the capacity trim drops the ended record that tick. A removal therefore never ends a project (none naming it is live) and never resets the backoff of a blocker whose project is still running or ended less than 200 ticks ago. `ProjectState.ended_tick` is written by `end_record` from the tick every caller passes (appended last, omitted from the canonical dict while None). The removal's reason (`BlockerRemoval.QUIET_SPELL`) travels on `StrategicUpdate.blockers_removed_for` and is emitted as the typed observability event `blocker_removed`; nothing about a removed record stays in state. A congestion blocker with no last-seen tick (an old checkpoint) is stamped on first sight. Out of scope: the material (`resource`) and social (`suitable_partner`) blockers, whose subjects no rule can match. Divergence 2.214.

### A Service That Keeps Being Refused For Payment Files A Blocker For That Way (TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER, STRAT-191-194, divergence 2.227)
Two parts, built in this order.
**A. One bed-refusal predicate.** A fatigue project that reaches its inn used to test only whether a bed was free (`finds_no_bed`, F3 / divergence 2.155) and then issue REST, so a subject that had spent its coin since the project was made rested rough at the inn tile and was re-dispatched every strategic cadence. The refusal is now ONE predicate, `service_admission.no_bed_for` = no free bed OR (the same scope and the subject cannot pay the bed, `payment_covers(entity, "REST")`). The scope is `finds_no_bed`'s own, by trait: a subject with the coin trait (`keeps_coin`) at a functional building that declares beds; a body without the trait, a building without beds and a building that is not functional rest as on main. The fatigue arrival (`building_arrival`) and the first execution of a REST (`building_services.no_bed_in_reach`) both ask it; on it the arrival ends the project with the existing typed `ProjectEnd.WAY_CLOSED` and the subject re-decides. The first-execution refusal keeps its reason `NO_BED_FREE` (a limit: for the purse half the reason names the bed, not the payment).
**B. N refusals file a blocker.** A building service (EAT, REST) refused for PAYMENT is a typed finding about the way: the writer stamps a `ServiceRefusal` (action, building, tick, `ReasonCode` name) on the subject's navigation (`NavigationComponent.service_refusals`, omitted from the canonical dict while none is held; at most 8 kept) and clears the way's records when that (action, building) is delivered. The strategic pass reads them in `infer_blockers`: `service_refusal_limit` consecutive records of one way, each within `service_refusal_window` ticks of the previous and each with a counted reason (`service_refusal_reasons`; only `INSUFFICIENT_GOLD` today, a transient reason such as `NO_BED_FREE` is not counted), file ONE access blocker `blocker_service_<action>_<building>` whose subject is the building id and whose severity is `service_refusal_severity`. All four values are data (`data/content/strategy/blocker_settings.yaml`: 4, 20, [INSUFFICIENT_GOLD], 0.5), read through the catalog. The blocker closes the way only SOFTLY, by the existing suppression (a score whose target is the building is multiplied by 0.1, and a hunger or fatigue score is floored at 0.2 of its raw value); `ways_in_reach` does not read it. A streak whose newest refusal is older than the window is not re-inferred, so the blocker leaves by the existing quiet spell (`BLOCKER_QUIET_SPELL_TICKS`, 200). Counting a refusal sets no failure reason and does not end the REST. Limits: untyped refusals (a diet that cannot eat the meal, a body without the coin trait, no serving building in reach) are not counted; REST, SELL and REPAIR refusals other than REST-for-payment are not typed here; two branches of `infer_blockers` compare uppercase strings with lowercase `ReasonCode` values (separate ticket).

### A Way-Round Give-Up Is Remembered As A Navigation Experience, And The Destination Is Forbidden For That Purpose Until It Is Due (TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON, TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, divergence 2.220)
A subject that gives up a way-round (divergence 2.213) has made a tactical finding: it cannot get there from here now. The destination belongs to strategy, so the finding reaches the layer that owns it as a typed record: the give-up appends a `GiveUpRecord(anchor, tick)` to the subject's navigation (`NavigationComponent.giveup_records`, newest last, at most 4; movement appends, the strategic pass clears). The record carries the TARGET PURPOSE of the failed pursuit (the project kind and movement mode stored with the target), the cause (an oscillation, or a ring of tiles all refused), the evidence of a ring block (bodies, static obstruction, other), the tile the subject gave up from, and the needs (eat, rest) the place serves, read at the give-up. The subject's next strategic pass **files** it as a navigation experience in the subject's own memory (`MemoryModel.navigation`), one live record per place and purpose; a repeat give-up is a fresh cycle with every field derived afresh from that give-up, never a doubled window. No ACCESS blocker is filed and nothing is kept on a blocker; the records are cleared in the same pass, with or without a current project; a give-up whose stored target has no purpose (a target restored from an old save) files no experience; a body that has ARRIVED at the walk's own target (within one tile, Manhattan, `src/core/arrival.py`) now, or at any tick since that target last took its value (`NavigationComponent.arrived_this_attempt`), never gives up when its way-round count runs out: the walk simply ends, no give-up code and no record are written, and its way-round counters end (arrived never fails); a body that has not arrived and finds another body on the target tile or within one tile of it is WAITING, not failing: the target is dropped and an OCCUPIED experience is filed with bodies evidence, due after the short occupied delay (about one try's worth), and it is not counted toward giving up the plan (`access_giveup_limit` counts only real failures: an oscillation, or a ring of refused tiles with nobody at the place). The experience is due again by the REASON it was filed: occupied, after the occupied delay (data, 10 ticks, never growing); an oscillation, or a ring block with neither bodies nor only static evidence, after the oscillation delay, a ring block with bodies after the (shorter) bodies delay, a ring block of static obstruction only never by time; any of them when the subject has moved more than the approach-change radius from where it gave up, or when it is starving or exhausted and the place serves that need (the delays and the radius are data, `data/content/strategy/navigation_experience_settings.yaml`). A reviewed record refuses nothing. While a record is still pending, and while an ACTIVE experience of the SAME purpose is not yet due, no writer proposes a tile within Chebyshev 1 of its anchor for that purpose (a different purpose is open): both tactical target writers (the objective step returns the typed outcome `OBJECTIVE_DESTINATION_SUPPRESSED`, an idle step with no navigation update) and the strategic bridge ask `destination_suppressed` (`src/strategy/destination_suppression.py`), a pure read of the subject's own state. A target the subject accepted through the gate at the anchor while the record was due stays accepted (the latch). When the give-ups of one place for one purpose within one project reach `access_giveup_limit` (4, `data/content/strategy/blocker_settings.yaml`; `project_giveups` on the experience), the project current at that give-up ends `ABANDONED` with `ProjectEnd.DESTINATION_GIVEN_UP` (through `end_record`); a later project restarts the count; `BLOCKER_TIMEOUT` keeps its meaning. A target already held at a consumed anchor is counted (observability only), never cleared: only a writer that skips the helper can hold one.

**Every place-target writer asks the same question (v2.2a, divergence 2.220).** The forbidden tiles are enforced at ONE proposal point, `propose_target`, which every decision site uses before it writes a place target: tactical positioning, flight, stalemate-break, the objective step and the MOVE_TO intent, the strategic bridge, and the executor's re-emission of a held move. The decision order itself does not change; what a refusal means depends on the site. A flight tries its next candidate (the retreat point, half the distance, home) and otherwise holds on its own tile. A combat positioning branch does not fire, so the existing order goes on to the next branch (the final pursuit, with nothing after it, stands). Stalemate-break holds. An objective returns the typed idle OBJECTIVE_DESTINATION_SUPPRESSED. The strategic bridge writes no target for that alternative and tries the next, and clears a stored target that is itself suppressed. The executor ends a held move with the typed `DestinationSuppressedEnd` so tactics re-decides. In the strategic pass that learns of a give-up, the staged give-up record is visible to the bridge (movement stages the record before the pass); an experience filed in that pass refuses from the next read, and a review staged in it lifts the refusal of the record it reviews. A give-up files the subject's experience even with no current project (the project end applies only when one exists). Main's ACCESS blockers (`infer_blockers`, the resolve_blocker timeout) are unchanged and refuse no destination.

**The give-up's clear beats a target set near its own anchor (v2.2a A'', divergence 2.220).** Writers that run before the movement phase cannot see a give-up filed in the same tick. When one merged navigation update carries a give-up record and a `target_set` within one tile (Chebyshev, `GIVEUP_NEAR_RADIUS`) of that record's anchor, the give-up's clear wins and the set and its path are dropped; a set farther away stands, so a flight keeps its retreat tile. The same rule holds for the strategic pass's own suppression clear: when the pass refuses a stored target at a suppressed anchor it clears it typed and the clear carries that anchor (`target_clear_anchors`, a transient tuple update field, never stored), so a walk set earlier in the same tick within one tile of that anchor loses too; a set farther away stands. A pass that files or renews an experience carries its anchor, without a clear, when the subject's stored target moves for the SAME purpose (a target moving for another purpose stays): a same-tick set within one tile of it is dropped, a stored target within one tile of it is cleared, and every other target stands. A subject with a pending record is served by the strategic pass (not the fast path) and has its own work-queue tier, so the record is consumed within 10 + the strategic cadence ticks.

### Project Switching Compares Live Scores (TCK-20261007-PROJECT-SWITCH-COMPARES-A-LIVE-CANDIDATE-SCORE-TO-THE-CURRENT-PROJECTS-CREATION-TIME-SCORE)
`evaluate_project_switch()` sets the winning candidate's live utility against the current project's score plus the retention margin. A current project whose kind is a `GoalKind` is compared at its goal's live modified utility (`with_live_current_score` in `src/core/strategic.py`), and every strategic pass that scores the goals stores that utility as the project's `score` (`StrategicUpdate.project_scores_set`), whatever else the pass decides. A pass that returns before scoring leaves the last value, so a stored score can be more than one pass old. A `ProjectKind` project (an adventure route, a contract: a raw score on the 2.9 scale, `_score_scale_max`) and a project whose goal has no live score this evaluation keep their stored score. A quest takes only the score that names it (divergence 2.315): when its goal was scored but none names it (reward pending, quarry out of sight, gated), its live score is 0. A project that ended in the same pass is not rewritten.

### Committed Intentions
`CommittedIntention` (`src/core/strategic.py`) is a durable, frozen record.
`StrategicComponent.committed_intentions` holds a `Tuple[CommittedIntention, ...]`, capped at
`CognitionProfile.max_committed_intentions` (default **3**) by `CapacityEnforcementPhase`, which
drops the highest `sequence_index` first. The record exists; nothing writes it and nothing reads it
for a choice (divergence 2.315).

**A town draws only the bodies it has a use for.** The guild visit goes only to a town hall that serves the body: the body keeps coin and trades,
and the faction holding the hall's region is not hostile to it. A nearer hostile hall is passed over for a serving one. The return to town is scored
only for a body that keeps coin, and only while the town is not held against it; where its home lies says nothing (TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT, divergence 2.378). Limits: the holder is
known only by the old faction bucket, a region nobody holds serves any coin keeper, and the hall and the town centre are still read from the true map. The same holds for a guild quest: the body knows from afar whether the hall's holder can pay it, as it knows an employer's purse when it starts a shift.

**Objective kind of a generic winner.** The kind of the single objective a generic (non-bespoke) tier-5
winner materializes is decided by its scorer, not by the consumer. A scorer may publish
`metadata["obj_kind"]`; `evaluate_strategic_intent()`'s generic branch reads it and falls back to
`ObjectiveKind.REACH_LOCATION` when none is published, `None` included. The fallback is correct for every
scorer whose target is a node, building or fixed place (harvesting, hunger, fatigue, social, town return,
retreat, recover, resolve-blocker, guild), which therefore need no change. `CombatEngageScorer` is the case
that needs it: its `target_id` is an entity id, so it publishes `ObjectiveKind.DEFEAT_ENEMY` and selects its
targets between peoples by content-catalog hostility
(`content_semantics.faction.are_entities_hostile`, real distance and the pair's real engagement, `is_engaged`; with a wild creature on either side, by the reasons below),
never the raw four-value `Faction` enum. The materialized `ProjectState.kind` stays the `GoalKind` and `score` stays the
100-scale utility (see `_score_scale_max()`); only the objective's kind changes. Parity: `STRAT-274`.

**Whom a body goes to fight, and what it only watches** (divergence 2.293, `STRAT-381`). A contextual hostility row
means "an enemy in a fight, or within 5 tiles". Choosing a fight reads the row that way, as tactics and the
engagement phase do (`COMB-367`): nobody walks over to start a fight with a contextual enemy. "In a fight" is `is_engaged`:
the body already targets the other, either hit the other lately, or the other is coming for it (a step closer, within 4 tiles). Two peoples that
should seek each other out are declared hostile. **A wild creature near a body is no reason to fight it** (divergence 2.341), the same for every kind: a wild creature
(an animal with a body diet) gets no faction verdict, so the fight goal offers it only for one of three reasons: it attacked the body's side, seen or
reported (and the body is strong enough to stand); either hit the other lately; or it hunts the body. Prey is not one of them: hunger finds, chases and strikes it. A body with no diet, a slime or a spirit, is not a wild creature
here and keeps the faction verdict. Noticing the danger, keeping away, fleeing and warning are unchanged. A site that only notices a danger asks as if a fight were on, so it
counts a contextual **threat** as far as the site looks: a danger is noticed before it strikes. An **intruder** label speaks of ground, not danger,
so those sites count it only in a real fight: one with the body itself (`is_engaged`), or, as far as the body knows, with its own side (a live danger report, seen or heard, that names the intruder as the attacker of a body on its own side; it ends with the report, and permits no strike). The six sites share one context (`noticing_context`), so they give one answer:
*   **Present and acting threats** (`perceived_hostiles`), so a retreat can start in time.
*   **Saliency** (`filter_saliency`): a possible enemy must not be crowded out of the few bodies a decision sees.
*   **Danger concern** (`evaluate_salience`): it looks 3 tiles far, where a contextual threat counts anyway.
*   **End of a survival lock** (`_threat_resolved`): what started the retreat is what must be gone to end it.
*   **The danger reading** (flight, retreat, and what wakes a worker off a shift): one reading of threats, so flight and retreat agree. A worker is woken only by a threat that is engaged or closing.
*   **Outnumbered panic** (`evaluate_emotional_state`): the count of enemies around.

Other readers still ask as if fighting for every contextual row, the intruder label included:
*   **Lead confirmation** (the arrival check): seeing a possible enemy does confirm a rumour of danger.
*   **Partner choice** (`get_candidates`): a possible enemy is no partner.
*   **Report answering** (`danger_reports`): a reported attacker the body is hostile to may be answered.
*   **Splash damage, flanking and melee engagement** (combat and legality): an intruder standing by counts.

**Limits.** A perspective that calls another people an intruder has no 5-tile rule: an intruder counts only in a fight or
when trespass is known, and nothing detects trespass. So such a body leaves the other alone at any distance, and does not count it as a danger, until one of them attacks, the other comes for it, or it learns that the other attacked its own side (a first shot from afar comes unannounced): the swamp tribe toward the town, even though its row says `high`, and the beast pack toward the peoples it
only lives beside (TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS). A hungry animal's hunt does not depend on this: it comes from predation. A held flight keeps a pursuer engaged while it keeps coming; a pursuer that is attacking the runner (its swing at it is under way, though it takes no step for it, or it hit it within 10 ticks) counts as still coming, at any distance it is perceived at, like one that took a recent step closer. Once it stops the flight can lapse while the hunter
is near, and the body may then rest or walk back toward it (TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS).

### Asking for Help (TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH)
A body that finds nobody to ask stores nothing: no blocker and no property. The other goals decide what it does, and it looks
again on its next cooperation pass.

- **Ask memory**: a body remembers whom it asked and the tick from which it may ask that body again. It is written with the offer,
  in the same update, and only when an offer is made. The wait is one day of game time (world data).
- **Partner choice**: a body not yet due is left out before the candidate cap, so the next body in range is considered. A newcomer
  may be asked at once.
- **Bound**: expired entries are dropped whenever the memory is written. A safety cap (world data) drops the oldest live entry,
  and the drop is counted.
- **While an offer of its own is open** the body waits: it makes no second offer, and waiting is not recorded as finding nobody.
  An offer whose expiry tick has been reached no longer counts, the same boundary the reaper uses.
- **One helper for one task**: an offer names the task, the asker's active objective and its target. While the asker's live
  agreements for that task (offered and not due, or active, with a living helper) have reached the limit (world data, one), no
  further offer is made for it. A body with no objective asks nobody. A node and a building can share one bare id under a
  generic goal, so one ask may be missed while that agreement lives.

---

### One comparison: what a body does about danger, food at hand and its current project (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA)

Before this, the tactical turn ran a fixed order of rules and the first that fired set the action. Now the legality guard, collapse at sleep debt 98 and, with no danger, the walk back inside a leash range come first, and then one comparison weighs bids. The highest bid wins. It runs when the danger is above zero or a body the subject chose to fight is in view; with neither, the body carries on.

**Danger** is one number from 0 to 200, read from the threats the body perceives. A threat is a living perceived body that the faction law calls hostile, or that the subject regards as hostile, prey, threatening or one to be wary of, or that hit it within the engagement hold (21 ticks) and is still within 4 tiles (or within its own longer range), or that a held flight is running from, or that the subject is keeping away from and that still follows it. Each threat is one of:
*   **engaged**: it hit the subject and is in that reach;
*   **closing**: its last step came closer;
*   **near**: adjacent, coming for the subject, stronger and within 4 tiles, or in view of a subject below 70% of its health;
*   **in view**: none of these; it adds no danger.

A body the subject is keeping away from is read as at least near while that body's own last step came closer and is recent, at any distance it is perceived at, so arriving at the spot aimed for does not make the subject forget a follower. The subject's own step does not count. This does not turn keeping away into flight; once the other stops coming or is no longer perceived, the list above applies at once.

The harm of a threat is set by its power band against the subject's own (weaker 0.15, equal 0.75, one stronger 0.9, two or more stronger 1.0), plus half the share of health the subject has lost, at most 1. An engaged threat adds 200 x harm and never less than 180; a closing one adds 200 x harm; of the near threats only the worst counts, at 50 x harm. The total is the larger of the engaged-and-closing sum and the near figure, capped at 200.

**Flight** (called keeping away when nothing is engaged or closing) and **strike** answer the same danger. Each has a weight; the larger weight bids the whole danger and the other its share of it.
*   Flight weight = caution x chance to get away. Caution is 0.8, plus 0.4 x the safety pressure (the average of the need and drive profile's safety), plus at most 0.1 from regional dread. The chance to get away is set out below.
*   **Chance to get away** = health left / (health left + blows expected x one blow). It is weighed for each engaged or closing body the flight is from, and the one that would cost most counts; a body that is only near is not after the subject. With no blow expected it is 1. It is zero only with no tile to flee to or with no way out.
    *   **Paces** are ticks a plain tile, so the smaller is the faster. `own` is the body's pace now, with its load and its held states. `foe` is the ordinary pace of the foe's kind: its load, wounds and states are not read.
    *   **The way** is `flight_way_tiles` (20) x `own` ticks. **The gap** is 0 while the foe is on the body ("Who can be struck"), else the tiles the foe is short of its own reach.
    *   **Blows expected**, one bar (11 ticks) apart, counted only once the foe has caught up. A faster foe: floor((way - gap x own x foe / (own - foe)) / 11), at least 0. A foe as fast: floor(way / 11) with no gap, else none. A slower foe: with no gap, floor(min(way, (1 + inside) x own x foe / (foe - own)) / 11), where `inside` is the tiles the body stands inside the foe's reach; else none.
    *   **One blow** = `flight_blow_share` (0.2) x the harm of the foe's band (below) x the body's largest health. It is this guess by band even when a blow has been felt.
*   Strike weight = resolve x chance to win. Resolve is (0.6 + 0.8 x bravery) x (0.7 + 0.3 x stamina share). The chance to win is 2.2 against a weaker body, 0.55 against an equal one, 0.3 one band stronger, 0.15 two bands stronger, and the last of these when the body is one blow from death.
*   A strike on the body it chose to fight also adds its motive (40 + 40 x bravery + 20 x stamina share; for a hunt, the hunger project's score) times the chance to win, at most 1. A strike on an engaged or closing body adds a grudge from before this fight, at most 40.
*   The motive is then multiplied by a factor for the body's life stage: 0.2 for a child, 1 for an adult, 0.5 for an elder (`engage_motive_life_stage_factor`). The engage goal's score is the same number, so a child and an elder start fewer fights. A fight whose only reason is an attack on the body's side takes the smaller of this and the scaled motive ("Defending one's own side"). The factor also applies to a fight the body chose and is already in, so a child or an elder breaks off such a fight earlier. The danger a threat bids and fleeing are not multiplied: a body hit by one it did not choose weighs flight and strike as before, and a walled-in body still strikes. A hunt bids the hunger project's score, which the factor does not touch. Limits: a child still strikes a clearly weaker chosen enemy close by, because its share of that enemy's danger (about 7.5) and the motive (16 at bravery 0.5 and full stamina) can pass the floor of 20. A very brave child also still starts a fight with an equal (from about bravery 0.9 at safety 0.5, about 0.6 at safety 0).

So a cornered body turns on the attacker that is hitting it, and goes to it if it stands off, and a rested body stronger than its attacker strikes. A weaker body with a way out mostly flees, and always from a slower pursuer whose reach it is not inside. A body that cannot outrun its foe weighs what the way out would cost it: a slowed or badly hurt one turns to fight a foe it can match sooner than the same body unhurt. Between equals bravery, health and a chosen fight decide. A body that has turned to fight may still leave when the picture changes.

**Running in a flight and a chase (divergence 2.337, ch02 section 8).** A won flight is worth its bid, and so is a strike that won while the quarry chased moved lately and is not closing in. That worth goes with the walk, and each tile is run or walked by it and by the breath left. Keeping away walks. The chance to get away above counts walking paces: it does not yet count a run.

Limits of the chance to get away:
*   A body does not see that a limping foe cannot catch it: it reckons with the pace of the foe's kind.
*   A grudge may hold a brave body against a foe one band stronger, because flight looks bad.
*   Near death a body turns even on a foe it cannot beat, when that foe is on it and at least as fast. This follows from the weighing (running would cost it its life anyway) and is no rule of its own. With a gap to an equally fast foe, or from a slower foe it can leave, a body near death still runs. How near depends on its bravery and caution.
*   Before a blow has landed, a foe as fast costs the way's blows while it is beside the body and none one tile short of its reach, so a brave healthy body may hold flight at two tiles and strike when the foe is beside it.
*   A foe that has just struck counts as on the body while it still can reach it soon, though it may be standing still.
*   Several pursuers count as the worst one. A blow the foe has already made ready is not counted, so a slower pursuer beside the body costs little or nothing on the way though it may strike once at the start; one with a longer reach costs the blows it lands until the body is out of it.

A way out is a place where the attacker could no longer reach it; a run into a dead end is none. When the straight way is a dead end, the body does not look for another way: neither sideways along the edge nor toward its home, even if that lies clear. This is asked while the body can strike an attacker that is on it ("Who can be struck"): the point fled to must be out of the reach of every one that is on it. A body that can strike nobody still runs the few tiles. A cornered child may strike: nothing keeps a child from striking, and this was already so before. The cautious and the much weaker are not excepted either; a child is weak by its numbers, not by a ban.

**Who can be struck.** A strike answering danger is aimed at one body: an engaged one first, else a closing one, and a merely near one only if it is the body the subject chose to fight. **No body is struck on sight.** A body that could eat the subject, has not hurt it in this fight and cannot be overcome is not started on, unless it struck the subject's own side and is only its equal ("Defending one's own side"). A body with no way to get away turns only on an engaged threat that is **on it**: it stands in the body's swing reach, or it struck the body within the hold and the body is still within its reach (the engaged distance, or its own range when longer), at whatever distance from the body's own swing. A pursuer that a held flight keeps engaged but that never landed a blow counts only within swing reach, for this and for the way out. One in swing reach comes first, then one that is on the body, then the body it chose to fight: an attacker that has hit is gone for ahead of a weaker or nearer pursuer that never did.

A won flight or strike suspends the current project (never a retreat project, not for a strike on the body the project chose, and not a project whose objective is finished, which the goal pass ends). Keeping away does not suspend it.

**The other bids.** Eating food at hand (carried, or a carcass beside the body, from hunger 40; or the meal the hunger project has arrived at) bids the hunger pull. No meal begins under blows (TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME): while a hostile that can strike the body from where it stands acts on it (a swing at it is under way, its last step closed the distance lately, or it hit the body within the window; `tactical_threat.under_blows`), no such meal is offered at all (`tactical_rest.meal_to_begin`; a skill's longer range and a wall between are not read). A hostile that only closed counts, so a starving body with no way out no longer eats beside it. A meal of carried food, like gear put on, is not begun in a door: a body standing in one first walks off it (`tactical_objective.walk_off_the_door`). That walk is a held move (`STEP_OFF_DOOR`): it replaces the act in hand or the request for one, no plan re-points it, and its arrival wakes the brain; a meal at a carcass or at an inn is eaten where it is. Carrying on bids the current project's score on the goal scale, at most 160, and is not offered beside a chosen fight in view or, for a retreat project, under danger.

**Holding and choosing.** The action the body already holds gets 15 more while its own bid is at least 20; an action bidding under 20 starts nothing, though carrying on may. A tie keeps the held action. What won is held as a typed intent (flee, keep away, strike, eat here) with what it is about, and the action router refuses an attack the held intent does not permit. A held skill is chosen again after each swing. The goal layer asks the same comparison: the retreat goal bids what flight bids, a new fight is scored only if striking that body would win, a running engagement ends when it no longer would, and an engagement is not started against a body that has already landed a blow on the subject unless it was chosen before. A body chosen to fight, or one the goal layer asks about, is read as near whenever it is in view, for the danger and the strike alike, so starting a fight and going on with one are the same question and distance alone changes neither answer. A body neither chosen nor asked about is read as it is: only seen, it is no danger, unless it is kept away from and still follows. The defence strike is not aimed at a body the attack law refuses for want of line of sight.

**When the brain is asked.** Besides its ordinary turn and the need and pursuit wakes: on the tick after a hit that took health (unless it already holds a strike on the attacker), when a swing has resolved, on the tick after a fight was chosen, on its turns during a walk that won the comparison, and when it holds a strike it can act on.

**Where the numbers live.** The bid numbers are the `decision_settings` record of the strategy content; the 21-tick hold is in `engagement_settings`; the power bands are in `power_settings`. They are balance values, not law.

**Limits.**
*   Guards do not yet answer reports of equal or weaker foes, and keep away from orcs: the second slice gives the defender of another body its own bid.
*   Until the second slice, a protector moves beside a wounded ally only while it strikes itself.
*   An adventure project bids its score from when it was made, and a goal score can be older than one pass.
*   A first strike on a weaker wild predator that is not hunting the subject stays unlawful.
*   A body choosing to rest in place near a threat stands still without resting.
*   A body hit by an attacker it does not see knows it for 10 ticks, though the danger lasts 21 (TCK-20261224-A-BODY-HIT-BY-AN-UNSEEN-ATTACKER-FORGETS-IT-BETWEEN-BLOWS).
*   After danger is out of sight a retreating body walks to town even if the foe was last seen on that side; it remembers no place of danger.
*   A chase at equal speed has no other end than the falling motive.
*   The other rules that set an action without a bid (collapse, leash, rest in place, the contract guard, regrouping, the ways of carrying out a strike) are traced under `OBS_REFLEX_TRACE`, and each comparison writes one record of its own (threats, every proposal with its terms, head start and bid, and the winner).
*   A resumed committed intention injects the engage goal without the start test; it is covered from the next ending test.

---

## 5. Perception & Salience
Entities do not see the entire world.
*   **Perception Radius**: **10.0 units** — all perception and neighbor-view calls use `radius=10.0` consistently (`src/engine/domain_logic.py`, `src/engine/domain/view.py`, `src/systems/strategic_systems/intelligence.py`). A 15.0-unit radius appears only in cooperation candidate search (`src/domains/cooperation/providers.py`) and is not a perception radius.
*   **Salience Filter**: Only entities or events within the perception radius are considered "Salient." Information outside this radius is either ignored or retrieved from Memory (Leads).
*   **Senses by perception** (ch01 §2; divergence 2.350): a body of perception above 5 senses up to a quarter farther (touch excepted).
*   **Catalog hostility between people, declared reasons for monsters** (CONFLICT-05, accepted 2026-11-19; implemented by the code step of TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS, until then monsters are judged by faction): every perception-side "is this an enemy" test goes through the one shared hostility predicate: `content_semantics.faction.are_entities_hostile` (real distance; `combat_engaged=True` where a danger is only noticed, the real engagement where a fight is chosen, see divergence 2.288) decides between two people-kinds, and a non-people kind is judged by its declared reason to fight. "Is this an ally" uses `are_entities_allied` (same resolved catalog faction), never `identity.faction ==/!=` on the four-value legacy `Faction` enum, which collapses content factions. Sites: `ConcernIntakeSystem.evaluate_salience` (`danger` concern only for a catalog-hostile live neighbour within 3 tiles; `trauma_dead_ally` only for a dead member of the entity's own catalog faction -- a dead neutral or catalog-friendly entity of another faction is not grieved), `SensoryFilter.filter_saliency` (+200 hostility term), `AppraisalSystem.evaluate_emotional_state` (outnumbered ratio counts catalog allies vs catalog hostiles; a neutral is neither), `PartnerCandidateProvider.get_candidates` (excludes catalog-hostile, not other-bucket), and the `_threat_resolved` / lead-observation checks in `intelligence.py` (`TCK-20260919-RAW-LEGACY-FACTION-ENUM-HOSTILITY-SWEEP`).
*   **Known places** (M1 item 4 S1, KNOW-05; writer only, no decision reads it yet): each subject remembers the buildings, resource nodes and carcasses it perceived or stood on as typed `KnownPlace(place_id, place_kind, position, last_seen_tick, seen_state)` in `SpatialMemory.known_places` (`src/core/cognition.py`), at most `known_places_per_kind` = 8 per place kind (a building keys on its kind, a node on its kind, a carcass on `carcass:<kind of the dead body>`; oldest `last_seen_tick` evicted, ties by id), replaced on re-sight. Perception reuses the sense gate (`PerceptionGate.can_perceive`, no RNG) on a cadence of `(tick + entity id) % place_perception_every_ticks == 0` (5); arrival is written every tick. A body whose own single-target blow (a plain attack or a skill, at once or at the end of its swing) kills knows where that body fell: the place of the kill enters its known places at that moment as a carcass like any other, whether it saw the carcass or not, showing food only if the dead kind leaves meat. Whether it goes there is for its hunger and diet. Nobody learns of a body that dies later of a wound or of hunger out of sight, and an area attack teaches no place. `seen_state` is the sign at the door only: open, services served, work offered, food visible, and for a building the faction that held it when seen (`holder`); never a purse, pay or remaining yield. A carcass shows food only while it holds a food item with a quantity left (its other items do not count). The sign of a carcass is the seeing body's own: it shows food only when an item there is one that body can eat, by the same test the meal asks (`first_meal`; divergence 2.383). Starting knowledge: a body that starts in a region where its own people have a settlement or a camp knows the food there that it can eat (every building of the region if it keeps coin, and every food node inside the region's bounds whose yield is in its diet). A town is the region that owns the body's tile, of a type declared a settlement (`settlement_region_types`), for a body that keeps coin. A camp is a region whose bounds hold the body's tile, that holds a place of kind CAMP, and whose declared holder (`controlling_faction` in the region's content row) is the body's side; a camp held by `neutral` belongs to nobody. Gap: in a town the test is coin, not the side, so "own people" is not asked there; a typed owner of regions can close it. Limit: a camp's side is the one declared in content, so a camp that changes hands keeps its declared side. A homed creature also knows the food places it can use within `home_food_radius_tiles` (data, 10) of its home (a node whose yield is in its diet; a paid food building only if it keeps coin and eats a prepared meal). A newborn of a kind that keeps a home takes its mother's home (else the birth tile) and inherits her leash. Code: `src/engine/known_places.py`; data: `data/content/perception/perception_settings.yaml`.
*   **A goal is chosen with what the tick has taught** (divergence 2.363): when a body chooses its goal, it reads its knowledge with the knowledge staged for it earlier in the same tick (a failed walk found in that tick is read at the next choice). A body whose swing ends chooses in that tick, so a killer already knows where its victim fell.
*   **Known places, food readers** (M1 item 4 S2a, KNOW-05; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES): the food decisions read the subject's own `known_places`, never the world's map: `known_place_of(state, subject, class)` (`src/engine/known_places.py`) returns the nearest place the subject remembers AND can use (Manhattan from its position, ties by place id). Usability is a filter at the reader, never a key: a node must show food (open and harvestable when last seen) and yield an item the diet takes; a carcass must show food, not be refused by the subject's food taboos (its own species by default; divergence 2.277) or unknown, leave meat and be taken by a `raw_meat` diet; a building must be open, show food, serve EAT, and the body must keep coin and be able to use an inn meal. Gatherers skip only a node last seen not harvestable. Forage, scavenge, the harvest target and its continuation (the held project's "still worth it" is the record's `seen_state.open`), the opportunistic-food concern, the adventure decision's node view, the inn selection (`nearest_inn`, `meal_position_after`: the subject's known inns, in map order) all read it. A remembered place is dropped (`gone_places`, `forget`) when the subject perceives it gone: on arrival, or on a perception tick within the radius where the sight gate admits that distance. With NO known way to meet a need and no earlier opening step (forage, scavenge, hunt, earn-then-buy, ask, seek-work) open, the body takes the last step, SEARCH, reported as `NeedAccess.NO_KNOWN_WAY`: first a known settlement-region place that did not refuse the body a sale, a shift or a meal inside the recheck time and whose shown services can help it as it is now (none helps a body that keeps no coin, any helps one that can already pay for a meal; for the others a sale needs goods to spare, a shift must be one it could finish, and a place whose services were not seen stays; rule 0, divergences 2.357 and 2.375), else home when outside its range, else the nearest UNSWEPT world-anchored cell of its area (`src/engine/search_cells.py`: cells of `search_cell_tiles` 8 (with `search_mark_tiles` 2: the load check refuses a catalog where side + mark exceeds the place-perception bound 10), the centre snapped to the nearest standable tile, a homed body its range, an unhomed body its region, both widened by `search_region_rings_max` ring of regions within `search_ring_gap_tiles` 10 of the area (gap = max(dx, dy) between the regions' bounds, 0 when they touch; a body in no region starts from the nearest region by the same gap; owner #1045 7518315598, Q3) once the first area is swept, a homed body only while its hunger is pressing, the escalation onset 0.6 x the starving line; an unhomed body's area follows the region it currently stands in, so it searches through a moving window). A cell is swept when the known-places phase marks it in `SpatialMemory.swept_cells` (cell -> tick; a body on a hunger project within `search_mark_tiles` of its centre, arrival at the town centre or a known settlement place, or a navigation give-up on a need purpose, which lands two ticks after the give-up); a mark expires after `search_cell_forget_ticks` and the bound is `search_cells_max`. The look steps (SEEK_WORK, rule 0) stay closed while their cell is swept. With every cell swept SEARCH closes with SEARCHED_OUT and the goal says `NeedAccess.NO_WAY_FOUND`. STUCK (no new mark for `search_stuck_ticks`, hard bar 0) and SLOW_SEARCH (`search_stall_ticks`, information) are measured by the observer. No RNG. It stays closed while the body carries food, while an earn step is blocked only by a present threat, and while a need project that serves the need is current; a SEARCH project is re-pointed to any earlier step that opens. Divergence record 2.265. The two harvest-project checks in `intelligence.py` (the worker fast path and the "node gone" completion) read the subject's own record for the chosen node id: a node it does not know, or last saw not harvestable, ends the project. Q1 (designer ruling on the forage trace): a current need project whose active objective is the SEARCH (or SEEK_WORK) target is re-pointed at each decision to the open step's current target position, the same project id and the same objective id through a typed `projects_add_or_update` record (`live_record_route.retarget_search_objective`), so the body follows the next unswept cell instead of standing at the first position the objective was made with. Q2 (designer ruling): rule 0 is range-bound for a homed body: a known settlement place outside its leash range is no target (D57); an unhomed body has every place in range, as before. Honest mark (designer ruling c8261970): a mark means "this body perceived the cell". A cell is a candidate only in a tier whose area holds its CENTRE (the snap is taken inside the cell), and a proximity mark is written only on a tick on which the body's own place perception ran (`perceived_now`); give-up and arrival marks are unchanged. A cell whose centre lies in NO region is a candidate in the lowest tier whose area overlaps it, targeted at the standable tile of cell and area nearest its centre, and is not PARTIAL (designer ruling ade33dda); UNCOVERED (`known_places.uncovered_food_in_area`: a food node inside a tier's area in a cell no tier holds) is a hard bar at 0. A cell that can only be marked at a snap farther than `search_mark_tiles` from its centre is PARTIAL (`is_partial_mark`, an observer information count). MISSED_IN_SWEPT_CELL (`known_places.missed_in_swept_cell`, owner #1045 7526201432): a food node inside a cell the body marked that it does not know one perception cadence later, split by reason (`no_sense`, `night`, `partial`: information; `unexplained`: a defect, hard bar 0, the STUCK tier). A SEARCH proximity mark is written only when the body would perceive each SEARCHABLE food place class of its own diet (a class the gate perceives at `search_cell_tiles + search_mark_tiles` by day; for the search of a meat eater, living game too: "Hunting") at that distance under the current night flag (the perception probe; owner #1045 7539283229, 7539420806): a body that cannot see that far at night marks no cell and its SEARCH is closed as TOO_DARK; a body with no searchable class has it closed as NO_SEARCHABLE_FOOD. **Desperation and the night** (TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT; owner 2026-12-11): from `search_widen_hunger_onset` the search takes one more ring of regions, and one more for every `search_widen_hunger_step` of hunger, up to `search_widen_rings_cap`, nearer rings first; a hunger ring with no region within `search_ring_gap_tiles` takes the nearest remaining region(s) by the same gap (a homed body's extra rings follow its range, still only while its hunger is pressing). From `search_night_hunger_line` a body the dark would stop searches on if it perceives every searchable class at `search_night_reach_tiles`: it scores raw hunger + `search_night_utility_factor` x (pull - raw), so sleep beats it at a high sleep debt while a rested body still puts it above ordinary goals; its proximity marks expire after `search_night_mark_forget_ticks`, and a food miss under one is `night` (information). Below the line TOO_DARK stands. All these values are planner defaults in data, not measured. Limits: rings follow region geometry only, with no bias toward forests, roads or towns; a homed body with a leash does not use the extra rings (leash return sends it home); `search_cells_max` 128 bounds the marks, so a very wide search re-searches evicted cells. The probe distance `search_cell_tiles + search_mark_tiles` is the worst-case Manhattan distance from a centre mark to the cell's far corner; a lodged body perceives nothing and writes no proximity mark. A mark is full only when every corner of the cell lies inside that distance, also for a target that had to be taken off the centre; else it is PARTIAL (divergence 2.383). A node whose yield is food gives off a low_medium scent (`place_signals.resource_node.food_scent`, owner #1045 7539452891) so a body with smell finds it close by at night; ore nodes stay scentless. **A place counts only for what it can give this body** (TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST, divergence 2.376): for a body that keeps no coin, which no town can feed, the rings start from every wild region that holds its tile (a homed body: its home's tile; the region that wins the tile only where no wild region holds it), and inside each ring the cells whose centre a settlement region holds come last, also where wild land lies over the town. Last, not never. For a body that keeps coin nothing changes. Look near before far (designer 7ed44ebc, owner #1045 7540188284): a LOOK step's target (SEEK_WORK's town centre, rule 0's known settlement place) is placed in the body's search tiers like a cell, in the lowest tier whose area holds it; it opens only once every cell of the tiers below is swept, a target in no tier waits, and within a tier the look steps still come first. The wait is bounded (designer 2026-12-09, recommendation for the owner bundle Q-near): a look target also opens once the body holds `search_look_wait_cells` (3, data) unexpired marks in the nearer tiers, so a body in a large empty tier is not walked away from the one place it can reach. A world with no region to search in has no tiers and the look steps are open as before. Known limits (TCK-20261212-A-NIGHT-SEARCH-MARK-IS-BACKDATED-SO-THE-STARVATION-WATCH-MISSES-IT-AND-A-FULL-MARK-MAP-EVICTS-IT-FIRST): a night mark is stored with an earlier tick, so on a full mark map the next night write evicts it first (no eviction of an unexpired mark was counted on the three gate worlds, seed 42), and the starvation watch does not count it. Sight itself never changes with hunger (owner, #1093 7651419538). Night gap (worked out from the species, sense and signal data, not run): only `small_plant_eater` passes the night probe at the reduced reach and fails it at the normal one (it smells a food node). Human, orc, elf, dwarf and lizardfolk see a building at that reach but not a food node, so they still close TOO_DARK at night; wolf, goblin, spider and troll have night sight and never need it. The night gap for those humanoid kinds, the stronghold orcs included, stays open. The same taboos apply where a body loots a corpse (ch03 3.2): a carcass it would refuse to eat also yields it no meat.
*   **Known places, work and shop finders; SEEK_WORK closed** (M1 item 4 S2b-i, KNOW-05; TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES; owner Q1(a) #1045 7580116693): the earn step finds its workplace or shop among the subject's own `known_places`, by the SIGN only (`known_work_place`: work offered; `known_sale_place`: serves SELL; nearest by Manhattan, ties by place id; open; not refused for that service within `place_recheck_ticks` = 600, data; its holder, as last seen, not hostile to the body (`sign_serves`, divergence 2.355)), never the world's map; `nearest_work` and `nearest_sale` no longer exist. A sale step also needs goods to spare (the subject knows its own goods). The purse, the pay and whether the faction is served are read at the DOOR: `arrival_refusals` writes one entry of `KnownPlace.refusals` per refused service (selling, working, a meal, a bed, membership; divergence 2.355), so a shop without coin still hires and a refused shift does not bar a sale; the body's own matter and a wait write nothing (an older save's joint trade-or-work entry is read for selling and for working until its time is over, and never written) (a refusal is kept while the same door refuses again inside the window, and a clearing verdict removes it), and a refused place is not chosen again until the window has passed (a refusal dated after the current tick, as in a hand-built or loaded state, locks nothing). SEEK_WORK stays in the step list permanently closed (`SEEK_WORK_CLOSED`; it no longer walks to the true town centre); a body that knows no hiring or buying place runs SEARCH, which carries a typed `purpose` ("earn" when the earn steps are closed and the body keeps coin and cannot already pay for a meal, else "food"); for a body that keeps coin, in either purpose, buildings count in the probe only when its diet leaves nothing searchable, so a hungry body's food search is never weaker. Limits: a subject acts on a possibly STALE sign and walks to a door that then refuses it (the refusal rows of the S2b-i measure count them: report only); `place_recheck_ticks` is an unmeasured planner default; the SEARCH blocker (a known workplace in range blocks SEARCH while a present threat holds) now counts the workplace only if the shift would be survivable apart from the threat (`work_shift.shift_survivable`), a pre-existing gap where a wounded, broke, starving body with a known hall got no food step, fixed in passing; `search_cells.look_open_reason` is read by no step (a dead-path candidate for the cognition pass).
*   **Known places, beds and gone places** (TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES): a fatigue or recover project's arrival at its inn writes the `bed` entry of `KnownPlace.refusals` when no bed is free or the price is not held (`no_bed_for`), and clears it otherwise; a bed refusal keeps the inn out of the sleep and recover selection for `place_recheck_ticks` and leaves its meals and work open. A walk that has ARRIVED at the remembered spot of a place whose id is in neither the buildings nor the resource nodes (nor the carcasses) ends the project as way-closed; a place is never judged gone from afar by this rule.
*   **Known places, guild join** (TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS; divergence 2.313): the `guild_join` goal targets the nearest hall of the declared kind among the subject's own `known_places`, at the remembered position (`known_building_of_kind`): open as last seen, not refused for membership within `place_recheck_ticks`, and served as far as the sign tells (`sign_serves`: the subject keeps coin, and the remembered `holder` is unknown, nobody, or not hostile to it). With no such hall there is no goal, even where a hall stands. `PlaceSign.holder` is the faction that controlled the building's tile when the sign was taken (perception, arrival, start knowledge), is never read from afar, and a changed holder is stored at the next sight; a checkpoint older than the field loads with none. The door decides by the live rule (`serves`): a `guild_join` project that arrives at a hall that does not serve the body writes the `membership` entry of `KnownPlace.refusals` and ends way-closed in that tick; a served arrival clears the entry. Limit: a hall taken over unseen is walked to before it refuses. The guild VISIT still picks its building on the world's map (TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS).
*   **Info Decay**: Strategic leads lose certainty after **50 ticks** without refresh (default `stale_threshold=50` in `BeliefCycleSystem.decay_stale_beliefs`, `src/systems/strategic_systems/belief.py:47`). Leads demote from APPROXIMATE → VAGUE → EXHAUSTED. PRECISE leads (direct observations) do not decay. A lead about a fixed place (`kind == "location"`: a vein, a building) stops at VAGUE: it never ends on age. A search of its region does not end it either: a searched or given-up region pauses the lead for `lead_search_recheck_ticks` and is then searched again. So for such a lead EXHAUSTED means contradicted or a failed test, never a finished search.

---

## 6. Adventure Route Scoring Constants

**Source:** `src/domains/adventure/scoring.py` — `AdventureRouteScorer.score()`

The adventure decision pipeline (enabled via `ENABLE_ADVENTURE_ROUTING`) scores every candidate route and selects the highest. The formula and all constants are documented here.

### 6.1 Scoring Formula

```
score = urgency + benefit + personality_bias + confidence_bonus − risk_penalty − blocker_penalty
score = max(0.0, score)   # clamped to non-negative; rounded to 4 decimal places
```

### 6.2 Formula Term Constants

| Term | Formula | Constants | Max value |
|---|---|---|---|
| `urgency` | `max(need.urgency for matched needs)` | Depends on active need pressures | ~2.0 |
| `benefit` | `route.expected_benefit × depletion_fraction` (GATHER_RESOURCE); `route.expected_benefit` (all others) | World-defined per opportunity; see §6.2.1 | — |
| `personality_bias` | `trait × weight` (family-matched; see §6.4) | **Weight varies by trait** (greed: 0.50, sociability: 0.40, others: 0.25) | 0.50 |
| `confidence_bonus` | `route.confidence × 0.15` (flat); for GATHER_RESOURCE/CRAFT_UPGRADE with a resolvable capability key: `CapabilityEstimate.estimate × 0.15` (see §6.12) | **Weight: 0.15** | 0.15 |
| `risk_penalty` | `route.expected_risk × risk_multiplier × 0.5` | **Risk weight: 0.5**; multiplier below | — |
| `blocker_penalty` | `2.0 if route.blockers else 0.0` | **Fixed: 2.0** (see §6.3) | 2.0 |

#### §6.2.1 Depletion Fraction (GATHER_RESOURCE only)

For `GATHER_RESOURCE` routes, the `benefit` term is scaled by a **depletion fraction** derived from the target resource node's charge state:

```
depletion_fraction = remaining_charges / max_charges
benefit = route.expected_benefit × depletion_fraction
```

| Charge state | `depletion_fraction` | Effect on benefit |
|---|---|---|
| Full (`remaining == max`) | 1.0 | No reduction |
| Half depleted | 0.5 | 50% reduction |
| Empty (`remaining == 0`) | 0.0 | Benefit zeroed |

**Guards:** Scaling is skipped (benefit used as-is) when:
- `resource_nodes` is not available (backward-compatible path)
- `route.target_node_id` is `None` (route not backed by a specific node)
- The target node is not found in `resource_nodes`
- `max_charges == 0` (division-by-zero guard)

**Source:** `src/domains/adventure/scoring.py` — `AdventureRouteScorer.score()` (TCK-20260619-E21C-SCORING-WIRE, 2026-06-20)

### 6.3 Risk Multiplier

```python
risk_multiplier = max(0.1, (1.0 + caution × 0.8) − bravery × 0.6)
```

| Parameter | Coefficient | Effect |
|---|---|---|
| `caution` (= 1.0 − bravery) | 0.8 | Higher caution → higher risk multiplier → more conservative |
| `bravery` | 0.6 | Higher bravery → lower risk multiplier → more risk-tolerant |
| Floor | 0.1 | Prevents multiplier going negative (very high bravery edge case) |

Range: 0.1 (pure bravery) to 1.8 (pure caution). Default personality (bravery=0, caution=1.0) → multiplier = 1.8.

**Related, real-time counterpart:** this Risk Multiplier governs strategic (long-horizon) risk assessment. Whether a body flees or strikes now is
the strike and flight weights of "One comparison" (section 4), where bravery raises the strike weight. The emotional appraisal's panic reading
(`AppraisalSystem.evaluate_emotional_state`: bravery subtracts `bravery * 0.3`, threshold `0.4`) is still computed, and no decision reads it.

**Regional dread: bounded** (world rule `AGENCY-06`, owner decision 17). A region's trauma (Bible 05 section 2: `+1.0` per death, no ceiling,
instability threshold `50.0`) is read as `dread = 0.3 * min(1, max(0, trauma) / 50.0)`. It is linear up to that threshold and does not grow past it. In
the comparison it raises caution by at most `0.1`, in proportion to `dread / 0.3`, so it can tip a choice toward flight and never creates danger: a
region alone makes nobody flee.

**Where `bravery` itself comes from** (`TCK-20260809-COMBAT-PERSONALITY-RACE-CORRELATION`):
`bravery` is a real, per-entity `DeterministicRNG` draw in `[0.0, 1.0)`
(`src/worldbuilding/compiler.py`, `get_bravery_bias()`). Until this ticket it was uncorrelated
with species/faction — a wolf and a citizen drew from the identical distribution. It is now biased
by the entity's real faction `alignment_bucket` (`data/content/social/factions.yaml`, via
`FactionSemanticsService.get_alignment_bucket`): `wild` +0.35, `invader` +0.25, `rival` +0.15,
`defender` +0.05, `neutral` +0.0, additive and clamped to `[0.0, 1.0]` — individual per-entity
variance is preserved within each faction, but the population mean now differs meaningfully by
faction (e.g. a real `wild_beast_pack` population averages bravery ≈0.89 vs. a real
`merchant_league` population's ≈0.49, measured on live compiled worlds).

Both the bias table and the values below are real, external, data-driven tuning data
(`data/content/social/personality_bias.yaml`, read by `WorldCompiler.compile()`), not hardcoded
in `compiler.py` — a designer can retune magnitudes without a code change.

**`ActionStyle` wiring** (`TCK-20260809-COMBAT-ACTIONSTYLE-WIRING`): the entity's own final
(bias-applied) bravery also sets its real `ActionStyle` (`src/core/enums.py`:
`BALANCED`/`AGGRESSIVE`/`EVASIVE`) at generation, via thresholds in the same data file
(`aggressive_at_or_above: 0.65`, `evasive_at_or_below: 0.35`). Until this ticket every entity kept
`ActionStyle`'s own class default (`BALANCED`) regardless of personality or species, leaving 2 real,
already-wired code hooks entirely dormant: kiting distance for `SKIRMISHER`-role entities
(`AGGRESSIVE` kites less, `EVASIVE` kites more) and a second one for leaving a fight, removed with
the free blow (divergence 2.343). Two further sub-branches
of `ActionStyle`'s own consumption in `tactical.py` (an `AGGRESSIVE` effective-range bonus and an
`EVASIVE` "reposition instead of attacking" stub) were traced and found to be genuinely dead code
independent of this fix — a local variable computed but never read by the function's own
downstream branches — disclosed, not fixed here (out of this ticket's own scope).

### 6.4 Personality Bias by Route Family

| RouteFamily | Trait | Weight |
|---|---|---|
| `RECOVER` | `caution` | 0.25 |
| `GATHER_RESOURCE`, `SELL_LOOT_FOR_GOLD`, `TAKE_EASY_QUEST` | `greed` | **0.50** |
| `ASK_INFORMATION`, `SCOUT_LOCATION` | `curiosity` | 0.25 |
| `CRAFT_UPGRADE`, `GATHER_RESOURCE` | `industry` | 0.25 |
| `FORM_PARTY` | `sociability` | **0.40** |
| `QUEST_OPPORTUNITY` | `greed` | **0.50** |
| `BUY_UPGRADE`, `COMBAT_ENGAGE`, `DEFER_WITH_REASON` | (none) | 0.0 |

Only one family match applies per route. Maximum personality_bias = 0.50 (greed routes) from the
trait-based table above.

**Calibration history:** Weights were raised from a uniform 0.25 (E11C, 2026-06-28) after the
E11B 1k-tick personality audit showed greed and sociability had Δ<0.05 effect on route
selection. Bravery already exerts strong influence via risk_multiplier (multiplicative path)
and was not changed.

**Culture Drift branch (TCK-20260907-ROUTE-BIAS-SCORING-INFRASTRUCTURE, 2026-09-07):** an
independent, additive second contribution to `personality_bias`, layered on top of the
trait-based table above (both can apply to the same route at once — this branch is not part of
the "only one family match" rule). When `AdventureRouteScorer.score()` receives a `culture_state`
(the entity's current region's `CultureState`, bridged once per episode from
`CampaignState.region_cultures` via `AuthoritativeState.region_culture_states`), and the route's
family has a real Culture Drift tag mapping, `personality_bias` also receives
`CulturalBiasApplicator.compute_culture_delta()`'s additive delta (E62C, bounded to
`[-0.5, 1.0]`, reused unchanged from the already-shipped Culture Drift subsystem):

| RouteFamily | Culture tags |
|---|---|
| `RECOVER` | `recovery`, `caution` |
| `HUNT_WEAK_ENEMY` | `combat` |
| `OWN_SURVIVAL` | `survival`, `flee` |
| `FORM_PARTY` | `party` |
| `PROTECT_TARGET` | `loyalty` |

Every other `RouteFamily` value has no Culture Drift mapping and contributes 0.0 from this
branch. This bypasses the pre-existing `MotivationBiasService`/`DoctrineResolver`/
`IdentityDoctrine`/`ValuePreferenceProfile` chain, which was confirmed dead in production (see
`docs/guidelines/intentional_divergences.md` §2.53 for the full disclosure).

**Living Legend branch (TCK-20260907-LEGEND-FACT-ROUTE-BIAS-WIRING, 2026-09-07):** a third
independent, additive contribution to `personality_bias`, layered on top of both the trait-based
table and the Culture Drift branch above (all three can apply to the same route at once). When
`AdventureRouteScorer.score()` receives a `legend_fact` (this entity's own `LegendFact`, bridged
once per episode from `CampaignState.entity_fame` via `AuthoritativeState.entity_legend_facts`,
gated by `LegendFactService.for_entity()`'s own `FAME_THRESHOLD = 0.5` check) and
`route.family == RouteFamily.QUEST_OPPORTUNITY`, `personality_bias` also receives
`legend_fact.fame * 0.30` — idea 57's "Living Legend Feedback Loop": a subject whose own
Chronicle-derived fame has crossed the threshold is further biased toward the very kind of
heroic deed (`QUEST_OPPORTUNITY`) that produces more fame. At `fame = 1.0` (the maximum), this
contributes up to `0.30`, on top of `QUEST_OPPORTUNITY`'s existing `greed * 0.50` trait term (see
§6.7 for the family's separate `expected_benefit` capability-matching multiplier, which this term
does not affect). No other `RouteFamily` has a Living Legend mapping and contributes 0.0 from
this branch. See `docs/world/fame_legend_contract.md` for the full `LegendFact`/`FameCarryForward`
model this reads.

### 6.5 blocker_penalty = 2.0 — Justification

`blocker_penalty` is a **fixed constant**, not graduated by severity.

**Rationale (E12A, 2026-06-20):** In 100-tick measurements with `ENABLE_ADVENTURE_ROUTING=ON` (urban_political, seed=42), `blocker_frequency = 0.0` — no blocked routes were scored because resource nodes are absent in the test world. The constant cannot be empirically refined until world content provides non-DEFER route candidates.

**Design intent:** A route with _any_ blocker (missing item, inaccessible location) should be strongly deprioritized. The 2.0 magnitude exceeds the maximum personality_bias+confidence_bonus contribution (0.65 post-E11C), ensuring blocked routes are overridden by the highest-urgency unblocked routes.

**Revisit trigger:** If `blocker_frequency > 0.05` is observed in E12C regression tests, reconsider whether 2.0 is too blunt for minor blockers (e.g., gold deficit < 5).

### 6.7 QUEST_OPPORTUNITY — Capability Matching for adventurers

A body is **adventuring** when its declared occupation is a content role whose `role_family` is `adventurer` (hero, hunter). The role number plays no part.

**Who is routed at all.** A body is routed to adventuring through the cognition profile written on it, or, when none is written, through the default cognition profile of its adventuring occupation. No other value of the body decides it.

`QUEST_OPPORTUNITY` routes use a capability-match multiplier on `benefit` based on the occupation and trait alignment.

#### Benefit multiplier

| Occupation | `capability_match` | `benefit` formula |
|---|---|---|
| Adventuring (full match) | 1.0 | `expected_benefit × 2.0` |
| Adventuring (partial match) | 0.5 | `expected_benefit × 1.5` |
| Adventuring (no match / no registry) | 0.0 | `expected_benefit × 1.0` |
| Any other | N/A | `expected_benefit × 1.0` |

The x0.5 that every other body used to take was a privilege of the label and is gone (divergence 2.285).

#### Capability match algorithm

```
entity_traits  = { token.split(":")[0].lower() for token in entity.identity.traits }
required_verbs = { token.split(":")[0].lower() for token in quest.objective_chain }
ratio          = len(entity_traits ∩ required_verbs) / len(required_verbs)

capability_match = 1.0  if ratio >= 1.0
                 = 0.5  if 0 < ratio < 1.0
                 = 0.0  otherwise (no match, missing registry entry, or null quest_id)
```

Traits are compared by verb prefix only (first token before `:`). Token format: `"verb:target:count"`.

**Guards (graceful fallback to 0.0):**
- `quest_registry` is `None`
- `route.quest_id` is `None`
- `route.quest_id` not found in `quest_registry`
- `objective_chain` is empty

### 6.6 Score Range Summary (Estimated, No Blockers)

| Component | Min | Max |
|---|---|---|
| urgency | 0.0 | see the per-need-key ceiling table below for the live tier-5-competition path |
| benefit | 0.0 | ~0.5 (typical opportunity) |
| personality_bias | 0.0 | 0.50 (greed/GATHER_RESOURCE-family, QUEST_OPPORTUNITY); 0.40 (sociability/FORM_PARTY); 0.25 (caution/RECOVER, curiosity/ASK_INFORMATION-family, industry/CRAFT_UPGRADE) — not a flat 0.25; see §6.4 |
| confidence_bonus | 0.0 | 0.15 |
| risk_penalty | 0.0 | ~0.9 (max_risk=1.0 × 1.8 × 0.5) |
| **Total non-blocked** | 0.0 | ~2.9 (old theoretical estimate, which counted faction-directive boosts that no longer exist — see the live ceiling below) |
| blocker_penalty | 0.0 | 2.0 (fixed) |
| **Total blocked** | clamped to 0 | ~0.9 |

This `~2.9` "Total non-blocked" ceiling is also the normalization anchor
(`_ADVENTURE_ROUTE_SCORE_MAX = 2.9`, `src/systems/strategic_systems/intelligence.py:29-31`) that
System A candidate scores are divided by when evaluated against §2's Generalized Bypass gate.

**Live tier-5-competition ceiling is lower, and now uses its own dedicated denominator
(`TCK-20260813-ADVENTURE-ROUTE-UTILITY-SCALE-NEVER-WINS-TIER5`).** The `~2.9` figure above
counted the faction-directive urgency boosts of §6.10, which never reached a live tick and are deleted.
`AdventureGoalScorer.score()`'s `utility` computation was originally
reusing `_ADVENTURE_ROUTE_SCORE_MAX=2.9` for its own tier-5-competition normalization even though
its own real, live-reachable `raw_score` ceiling never approaches it — this silently compressed
`AdventureGoalScorer.utility` into a narrow low band (empirically measured: max `raw_score=0.7439`
across a 6-run_key corpus spanning `simq_routing_test`/`hero_guild_routing` × seeds {42,123,456}
`_500t`, i.e. `utility ≈ 25.6` at the observed maximum), which `COMBAT_ENGAGE`
(floor `utility=40.0`) and `ResolveBlockerScorer` (flat `utility=80.0`) structurally dominated on
effectively every tier-5-competitive tick. The fix: `AdventureGoalScorer.score()`
(`src/ai/goals/adventure_scorer.py`) now normalizes against its own dedicated
`_ADVENTURE_ROUTE_TIER5_COMPETITION_MAX = 2.4` module-level constant — decoupled from
`_ADVENTURE_ROUTE_SCORE_MAX`, which stays exactly `2.9` and continues to serve only the
Generalized Bypass gate above. `2.4` is `max(empirical raw_score corpus maximum = 0.7439,
theoretical safety floor = 2.4)` rounded up to 1 decimal place — the theoretical floor, derived
below, governs. A `min(100.0, utility)` runtime clamp guards against any future change to
opportunity-generation/need-interpretation logic silently pushing `utility` above the implicit
0-100 `GoalScore.utility` contract.

**Per-need-key urgency-tier ceiling (the real, live-reachable basis for the `2.4` theoretical
floor above).** `AdventureRouteScorer.score()`'s `urgency` term is the max urgency among whichever
`InterpretedNeed` keys a `RouteFamily` maps to (`family_needs` dict,
`src/domains/adventure/scoring.py:116-132`). Each need key's own maximum reachable urgency tier is
fixed by `src/cognition/need_interpretation.py`'s own branching — not every need key can reach
`_URGENCY_CRITICAL`:

| Need key | Max urgency tier reachable | Source |
|---|---|---|
| `healing` | `_URGENCY_CRITICAL` (0.95), when `health < 0.20` | `need_interpretation.py:70-77` |
| `food` | `_URGENCY_CRITICAL` (0.95), when `hunger > 85.0` | `need_interpretation.py:80-90` |
| `rest` | `_URGENCY_HIGH` (0.75) only, never CRITICAL | `need_interpretation.py:92-101` |
| `stamina_recovery` | `_URGENCY_MEDIUM` (0.50) flat | `need_interpretation.py:103-112` |
| `equipment_repair` | `_URGENCY_HIGH` (0.75) only, never CRITICAL | `need_interpretation.py:114-123` |
| `equipment_improvement` | `_URGENCY_MEDIUM` (0.50) only — never HIGH/CRITICAL | `need_interpretation.py:125-137` |
| `inventory_space` | `_URGENCY_HIGH` (0.75) only, never CRITICAL | `need_interpretation.py:139-148` |
| `gold` | `_URGENCY_HIGH` (0.75) only, never CRITICAL | `need_interpretation.py:150-159` |
| `information` | `_URGENCY_LOW` (0.25) flat | `need_interpretation.py:161-169` |
| `social` | never populated anywhere in the codebase — urgency term contributes `0.0` | full-repo grep, zero hits |

Of the live-reachable `RouteFamily` values (`AdventureRouteGenerator.generate()` only ever
produces `GATHER_RESOURCE`, `BUY_UPGRADE`, `CRAFT_UPGRADE`, `RECOVER`, `ASK_INFORMATION`,
`FORM_PARTY`), `RECOVER` is the dominant family at a `2.35` ceiling, rounding up to the `2.4`
theoretical floor used above — not `CRAFT_UPGRADE`, whose matched need key
(`equipment_improvement`) is hardcoded to `_URGENCY_MEDIUM` and can never reach HIGH/CRITICAL.
`RouteFamily.RECOVER` itself maps to **two** distinct opportunity kinds sharing the same
urgency-lookup key set (`generator.py:38-45`'s `kind_map`): `repair_gear` (fixed
`estimated_reward=80.0`, capping `expected_benefit=0.8`) and `rest_inn`
(`estimated_reward=sleep_debt`, a per-entity state value reaching `expected_benefit=1.0` at
`sleep_debt=100`). Because the urgency term is keyed by `route.family`, not by which opportunity
kind backs the candidate, a `rest_inn`-backed RECOVER candidate can still inherit an
independently-critical `healing` urgency (a low-health, sleep-deprived entity is a realistic
combined state). RECOVER's corrected ceiling: `urgency(0.95, healing CRITICAL) +
benefit(1.0, rest_inn at sleep_debt=100) + personality_bias(0.25, caution) +
confidence_bonus(0.15, rest_inn's confidence=1.0 fixed) − risk_penalty(0) = 2.35`.

The same constant has a second consumer as of TCK-20260811-ADVENTURE-GOAL-SCORER: `AdventureGoalScorer`
(§2, "New tier-5 candidate") normalized a raw route score onto the `GoalScore.utility` 0-100 scale via
`utility = (raw_score / _ADVENTURE_ROUTE_SCORE_MAX) * _GOAL_UTILITY_SCORE_MAX` for tier-5 goal
competition — a different purpose than the Generalized Bypass gate above, but originally the same
anchor value. As of `TCK-20260813-ADVENTURE-ROUTE-UTILITY-SCALE-NEVER-WINS-TIER5`, this consumer no
longer reads `_ADVENTURE_ROUTE_SCORE_MAX` at all — it uses its own dedicated
`_ADVENTURE_ROUTE_TIER5_COMPETITION_MAX` (see the live-ceiling correction above). `SocialContract
GoalScorer` (the third consumer below) still reads
`_ADVENTURE_ROUTE_SCORE_MAX = 2.9` directly, unaffected by this decoupling. This
normalized `utility` is used only for tier-5 arbitration; the materialization branch that commits a
winning `ADVENTURE_ROUTE` candidate to a real `ProjectState` uses the raw route score instead, since
the resulting `ProjectState.kind` is a `ProjectKind` classified back onto the `_ADVENTURE_ROUTE_SCORE_
MAX`-anchored 2.9-ceiling scale, not the 100.0 one.

The same constant has a third consumer as of TCK-20260811-SOCIAL-CONTRACT-GOAL-SCORER:
`SocialContractGoalScorer` (`src/ai/goals/social_contract_scorer.py`) normalizes its own raw contract
score (`clamp(trust*1.0 + urgency*1.0 + value*0.9, 0.0, 2.9)`, for a `LOAN` only, independently
calibrated to the same 0-2.9 ceiling) onto the same `GoalScore.utility` 0-100 scale via the same
`utility = (raw_score / _ADVENTURE_ROUTE_SCORE_MAX) * _GOAL_UTILITY_SCORE_MAX` formula. This constant
is therefore now shared by two structurally unrelated raw-score domains (adventure routing, social
contracts) purely because `_score_scale_max()` classifies by Python enum class (`isinstance(kind,
ProjectKind)`), not by provenance — a deliberate, disclosed design choice (not an oversight), recorded
in `docs/parity_ledger/strategic_cognition.yaml` (`STRAT-254`). As with `ADVENTURE_ROUTE`, the
materialization branch for a winning `SOCIAL_CONTRACT` candidate (`intelligence.py`'s
`elif best_candidate.kind == GoalKind.SOCIAL_CONTRACT:` branch) commits `ProjectState.score` from
`metadata["raw_score"]`, never from `best_candidate.utility`.

Only a `LOAN` bids as a `SOCIAL_CONTRACT` candidate. A recruitment does not: the helper works on the task it was told (SOC-05, section 17), and no one is sent to the other party's position. A winning candidate is held to two further rules (`TCK-20261005-SOCIAL-CONTRACT-OBJECTIVE-TARGETS-A-MOVING-COUNTERPARTY-AS-A-FIXED-POINT`). **Whose contract it is:** the scorer ignores a contract the holder itself sourced, because the objective targets `contract.source_id` and for such a contract that is the holder's own position. **When it ends:** a project that serves a contract (`proj_contract_<contract id>_t<tick>`) ends when its contract is no longer `ACTIVE`: `FULFILLED` completes it; any other status, or the contract gone from the entity, abandons it (`entity_target_objective.contract_objective_outcome`, applied by `evaluate_strategic_intent` and scheduled by the strategic work queue through the shared `objective_outcome`).

---

### 6.8 Class-Synergy Multipliers (SOC-229)

Applied in `AdventureRouteScorer.score()` block §8 when a `GroupRecord` context is passed. Read-only; no mutation.

| Condition | Route | Effect |
|---|---|---|
| WARRIOR + MAGE both in `group.roles` | `HUNT_WEAK_ENEMY` | `final_score × 1.15` |
| Entity's occupation is an adventuring one | `QUEST_OPPORTUNITY` | `final_score × 1.10` |

**Source:** `src/domains/adventure/scoring.py` (TCK-20260619-E41C-REWARD-DIST, 2026-06-20)

---

### 6.9 Escort Route Scoring (SOC-230)

Applied in `AdventureRouteScorer.score()` block §9 when a group has `escort_target_id` set and the scored entity is **not** the escort target.

| Route family | Adjustment | Rationale |
|---|---|---|
| `PROTECT_TARGET` | `+3.0` (additive) | High-urgency — protecting the target overrides most other goals |
| `OWN_SURVIVAL` | `−1.0` (floored at 0.0) | Deprioritise self-preservation when escort duty is active |

The escort target entity itself receives no adjustment (it cannot protect itself via this route).

**New RouteFamily members:**
- `PROTECT_TARGET = "protect_target"` — guarding or covering the escort target.
- `OWN_SURVIVAL = "own_survival"` — self-preservation actions (retreat, heal, flee).

**Source:** `src/domains/adventure/schema.py` (RouteFamily), `src/domains/adventure/scoring.py` §9 (TCK-20260619-E41D-DEFECTION-ESCORT, 2026-06-21)

---

### 6.10 Faction Directive Urgency Scoring (deleted)

Adventure route scoring takes no faction directive. The one boost (`+3.0` on a hero's quest under a commission directive) never reached a live tick and is removed.

---

### 6.12 Capability-Driven Confidence Bonus

Applied in `AdventureRouteScorer.score()` block §5. For `GATHER_RESOURCE` and `CRAFT_UPGRADE` routes
with a resolvable capability key, `confidence_bonus` uses `CapabilityEstimate.estimate × 0.15` instead
of the flat `route.confidence × 0.15` term. All other routes, and mapped routes whose key cannot be
resolved, keep the flat term unchanged. The `0.15` weight itself does not change — only the operand
multiplied by it.

| Route family | Capability key | Key resolution source |
|---|---|---|
| `GATHER_RESOURCE` | `gather.resource.<kind>` | `resource_nodes[route.target_node_id].kind`, only when `route.requirements` carries a `has_item` entry naming a required tool |
| `CRAFT_UPGRADE` | `craft.recipe.<recipe_id>` | `route.requirements`'s `Requirement(kind="recipe_known", subject=recipe_id)` entry |

**Fallback (never raises):** the capability lookup is skipped entirely — keeping `confidence_bonus`
at `route.confidence × 0.15` — when: `resource_nodes` is `None`, `route.target_node_id` is `None`, the
target node is missing from `resource_nodes`, no `has_item` requirement naming a tool exists on a
`GATHER_RESOURCE` route, or no `recipe_known` requirement exists on a `CRAFT_UPGRADE` route. The
tool-requirement guard is necessary: `CapabilityEstimateService.estimate()`'s `has_tool` defaults to
`True` when no tool data is supplied, so an ungated call would silently switch off the flat term for
every resolvable `GATHER_RESOURCE` route, including the common case where no tool is required at all.

This is a scorer-local, ad-hoc `CapabilityEstimateService.estimate()` call — `entity.self_model.
capabilities.estimates` itself remains empty in every real tick, because `SelfModelUpdatePhase.
apply()` never passes a `capability_context` to `run()` (confirmed `src/cognition/
self_model_phase.py:57-62`). This term is fully live and observable via a real `generate() →
score()` chain today because both `GATHER_RESOURCE` and
`CRAFT_UPGRADE` are live-generated route families.

**Source:** `src/domains/adventure/scoring.py` §5, `src/cognition/capability_estimate.py`
(`CapabilityEstimateService.estimate()`, unchanged) (TCK-20260811-CAPABILITY-CONFIDENCE-ADVENTURE-SCORING,
2026-08-11)

---

### 6.13 Personal Dependents Route Bias (SOC-262)

Applied in `AdventureRouteScorer.score()` block §9b, immediately after §9's escort scoring, when
the scored entity's own durable state (`entity.lifecycle.dependent_entity_ids`) is non-empty.
This term reads directly off the `entity` argument that is unconditionally passed at every real
call site — it is live-wired by construction.

| Route family | Adjustment | Rationale |
|---|---|---|
| `HUNT_WEAK_ENEMY` | `−2.0` (floored at 0.0) | An entity responsible for a dependent avoids unnecessary combat risk |
| `RECOVER` | `+1.0` | Recovering favors an entity that needs to remain able to care for its dependent |
| `RETURN_TOWN` | `+1.0` | Returning to town favors an entity with a dependent to attend to |

Both adjustments are flat, additive, and independently `round()`-and-floored at 0.0, matching §6.9's
own shape. The bias fires on mere **presence** of at least one id in `dependent_entity_ids` — not on
whether that id refers to a currently-alive entity — because `AdventureRouteScorer.score()` has no
world-state parameter to check liveness against (see §6.10's own precedent for why a new parameter
is deliberately not added here). This is a disclosed simplification, not an oversight.

**Durable field and write path:** `LifecycleComponent.dependent_entity_ids: list[int]`
(`src/core/state.py`), written only via `LifecycleUpdate.dependent_entity_ids_add` applied through
`LifecyclePatch.apply()` (`src/engine/patches.py`) — never a direct mutation. See
`docs/mechanics/05_world_evolution.md`'s "Personal Dependents (Non-Parental)" subsection for the
full write-path description.

**Deferred follow-up — not implemented by this mechanic:** birth-triggered parental dependent
auto-registration (a newborn automatically becoming a parent's dependent via
`parent_a_entity_id`/`parent_b_entity_id`) is explicitly **not** built here. It is deferred to
`TCK-20260902-EPIC-RPG-M3-REPRODUCTION`, pending that epic's birth-record schema maturing further.
As of this ticket, `dependent_entity_ids` is populated only via `V2EntityBuilder.lifecycle(
dependent_entity_ids=...)` or `V2EntityBuilder.replace_lifecycle()`, for tests/demo construction —
no production trigger establishes a dependent relationship automatically.

**Source:** `src/domains/adventure/scoring.py` §9b, `src/domains/adventure/schema.py`
(`AdventureRouteOption.dependent_bias`), `src/core/state.py` (`LifecycleComponent.
dependent_entity_ids`), `src/core/updates.py` (`LifecycleUpdate.dependent_entity_ids_add`),
`src/engine/patches.py` (`LifecyclePatch.apply()`) (TCK-20260902-PERSONAL-DEPENDENTS-ROUTE-BIAS,
2026-09-02)

---

## 7. Party Composition & Formation Scoring

### 7.1 PartyCompositionScorer.score() — Role Diversity & OCEAN Compatibility

`src/systems/social_systems/party_composition.py`. Pre-existing behavior (TCK-20260628-E41F-PARTY-SCORER,
first documented here as of TCK-20260811-RELATIONSHIP-AWARE-FORM-PARTY — was previously undocumented
in the Mechanics Bible):

score = ROLE_DIVERSITY_WEIGHT(0.6) × score_role_diversity(entities) + OCEAN_COMPAT_WEIGHT(0.4) × score_ocean_compatibility(entities)

- `score_role_diversity`: fraction of the 4 `PartyRole` values (TANK/HEALER/DPS/SUPPORT) represented
  in the candidate pool (0.0–1.0).
- `score_ocean_compatibility`: normalized bravery + sociability variance across the pool (0.0–1.0);
  `0.5` neutral for a single-candidate pool.

### 7.2 Trust/Bonds-Aware Adjustment (TCK-20260811-RELATIONSHIP-AWARE-FORM-PARTY)

When `PartyCompositionScorer.score(entities, actor=acting_entity)` is called with `actor` supplied:

score = clamp(base_score + TRUST_BONUS_WEIGHT(0.15) × score_trust_bonds(actor, entities), 0.0, 1.0)

`score_trust_bonds` is the mean, across the candidate pool, of each candidate's directed trust value
on `actor`'s card about that candidate (07 §2): the feeling if there is one,
else the stored trust, 0 for a stranger (`src/core/trust.py`) — the feeling takes priority (same rule as
`SocialAppraisalSystem.appraise_contract()`, §Social Systems Contract). Range −1.0 to 1.0; `0.0` for
an unknown/never-met candidate. Omitting `actor` reproduces §7.1's base score exactly.

`AdventureRouteGenerator.generate()`'s FORM_PARTY branch (`src/domains/adventure/generator.py`) uses
this to compute both `expected_benefit` (via `PartyCompositionScorer.score(candidates[:8],
actor=entity)`) and, separately, `confidence`:

confidence = clamp(sociability + 0.3 + TRUST_BONUS_WEIGHT(0.15) × score_trust_bonds(entity, candidates), 0.0, 1.0)

This is entirely generation-time (`AdventureRouteGenerator`), not scoring-time — `scoring.py`'s
`AdventureRouteScorer.score()` and its `FORM_PARTY | sociability | 0.40` `personality_bias` term
(§6.4) are **unmodified** by this section; the trust/bonds term never reaches `scoring.py`.

**Source:** `src/systems/social_systems/party_composition.py`, `src/domains/adventure/generator.py`
(TCK-20260811-RELATIONSHIP-AWARE-FORM-PARTY, 2026-08-11)

### 7.3 Role-Affinity Adjustment (TCK-20260824-RELATIONSHIP-ROLE-FIELD)

A creature card (07 §2) holds a `role: RelationshipRole` (`NEUTRAL` default / `FRIEND` /
`RIVAL`), settable only through the authoritative `SocialBondUpdate.role_set` →
`RelationshipService.process_update()` path (`src/systems/social_systems/relationships.py`). When
`PartyCompositionScorer.score(entities, actor=acting_entity)` is called with `actor` supplied, this
role tag contributes a second additive term alongside §7.2's trust/bonds term:

score = clamp(base_score + TRUST_BONUS_WEIGHT(0.15) × score_trust_bonds(actor, entities) + ROLE_AFFINITY_WEIGHT(0.10) × score_role_affinity(actor, entities), 0.0, 1.0)

`score_role_affinity` is the mean, across the candidate pool, of each candidate's directed
`RelationshipRole` value on `actor`'s cards: `FRIEND` → `+1.0`, `RIVAL` →
`−1.0`, `NEUTRAL` or a stranger → `0.0`. Range −1.0 to 1.0; `0.0` for an unknown/never-met candidate or
when `actor` is omitted. `RelationshipRole.RIVAL` is fully independent of the sworn enemy mark and the
grudge (07 §3) — it never reads or writes either.

This term is purely additive: §7.1's `ROLE_DIVERSITY_WEIGHT`/`OCEAN_COMPAT_WEIGHT` base-score weights
and §7.2's `TRUST_BONUS_WEIGHT` term stay bit-identical. Omitting `actor` reproduces §7.1's base score
exactly, same as before this change.

**Source:** `src/systems/social_systems/party_composition.py`, `src/core/models/social.py`,
`src/systems/social_systems/relationships.py` (SOC-247, TCK-20260824-RELATIONSHIP-ROLE-FIELD,
2026-08-27)

---

## 8. Marriage Proposal Law (idea 33, SOC-261)

Marriage is a propose/accept relationship contract following the same `ContractKind`/
`SocialAppraisalSystem` pattern §Social Systems Contract already documents for `TEACH` and
`TEAM_UP` -- it is not a scoring function and does not add a new tier-5 project kind.

> **Current play.** Nothing in play issues PROPOSE_MARRIAGE, so this law does not run in play and no `MarriageState` is written (see 07, Contract Kinds, Current play). An ACCEPTED `MarriageState` is one arm of the reproduction mate gate (05, Births Law, Mate gate); that arm is unreached until something issues PROPOSE_MARRIAGE.

**Gate.** `ContractKind.MARRIAGE` routes through `SocialAppraisalSystem.appraise_contract()`'s
shared trust prelude exactly like every other contract kind, with no marriage-specific
threshold: hard-cancel to `CANCELLED`/`TOTAL_DISTRUST` when `trust_score < 0.2` or
`feeling < -0.8`; hard-cancel to `CANCELLED`/`BETRAYAL_HISTORY` when
`betrayal_count > 0 and trust_score < 0.4`. Once the prelude passes, `_appraise_marriage()`
always accepts (`ACCEPTED`, `ReasonCode.MARRIAGE_ACCEPTED`) -- the prelude alone is the entire
gate, with no additional utility/risk model and no `eligibility_gate` field.

**Direction.** `CoreActions.execute_propose_marriage()` (`src/engine/domain/core_actions.py`)
builds a transient (non-persisted) `ContractState(kind=ContractKind.MARRIAGE, source_id=proposer,
target_id=target, status=OFFERED)` and calls `appraise_contract(target, temp_contract, context)`
-- **the target appraises the proposer**, the same direction `execute_recruit`/`execute_team_up`/
`execute_trade`/`execute_train` already use.

**Durable record.** On `ACCEPTED`, a `MarriageState` record (`src/core/strategic.py`) is written
via `StrategicUpdate.marriages_add_or_update` on **both** parties' `EntityUpdate`, through the
same authoritative `Patch.apply()` merge path `StrategicComponent.contracts` already uses:

```python
@dataclass(frozen=True, slots=True)
class MarriageState:
    id: str
    proposer_entity_id: int
    target_entity_id: int
    status: MarriageStatus  # PROPOSED | ACCEPTED | REJECTED
```

`MarriageState.status` is its own three-value `MarriageStatus` enum, distinct from
`ContractStatus` (which has no `REJECTED` member) -- the transient offer's own `ContractState.status`
still resolves through the ordinary `ContractStatus` values; only the durable record uses
`MarriageStatus`. `StrategicComponent.marriages: Dict[str, MarriageState]` is keyed by a synthetic
record id (mirroring `contracts`), not by spouse entity id, so both parties can independently hold
records without collision.

**Out of scope (deliberate).** No bigamy/duplicate-marriage precondition is enforced -- nothing
prevents an entity from accumulating multiple `marriages` entries; this is a documented, deliberate
scope boundary, not an oversight, deferred to a future ticket. No fantasy-year aging or
lifecycle-duration threshold is introduced -- a marriage has no duration or expiry logic, blocked
on the unmigrated `TCK-20260829-TEMPORAL-CALENDAR-AUTHORITY`.
No household/family/dependents state is added to `MarriageState` -- that belongs to a separate
ticket (idea 31, Personal Dependents). `ContractService.get_project_mapping()` returns `None` for
`MARRIAGE` by construction, so a marriage proposal never materializes a tier-5 strategic project.

**Source:** `src/core/strategic.py` (`ContractKind.MARRIAGE`, `MarriageStatus`, `MarriageState`,
`StrategicComponent.marriages`); `src/core/updates.py` (`StrategicUpdate.marriages_add_or_update`/
`marriages_remove`); `src/engine/patches.py` (`Patch.apply()` merge); `src/core/enums.py`
(`ReasonCode.MARRIAGE_ACCEPTED`/`MARRIAGE_DECLINED`); `src/systems/social_systems/appraisal.py`
(`SocialAppraisalSystem._appraise_marriage()`, `appraise_contract()`'s `MARRIAGE` dispatch branch);
`src/engine/domain/core_actions.py` (`CoreActions.execute_propose_marriage()`);
`src/engine/domain/action_router.py` (`"PROPOSE_MARRIAGE"` branch) (TCK-20260902-MARRIAGE-PROPOSAL-CONTRACT,
2026-09-02)

---

## 9. Coming of Age Archetype-Choice Roll (idea 34, STRAT-267)

A genuinely weighted (not fixed-priority) occupation-selection roll fires once when a
child reaches adulthood, filling the same `role_set` slot `OccupationChangeGoalScorer`
(`src/ai/goals/occupation_change_scorer.py`, §Strategic Systems, `STRAT-259`) later reads for
adult occupation changes -- deliberately not that scorer's own fixed-priority-first-fit pattern,
since applying it here would collapse every same-tick, same-region child onto the identical
occupation.

**Gate.** Fires inside `LifecycleSystem.resolve_lifecycle()` (`src/systems/lifecycle_systems/
lifecycle.py`), immediately beside the existing `life_stage_set`/ELDER-branch trigger, when all
three hold simultaneously on the pre-tick frozen entity: `entity.identity.life_stage ==
LifeStage.CHILD`, the age-derived `target_stage == LifeStage.ADULT` (the same CHILD->ADULT
transition idea 20 already drives), and the child may take an open job: its
occupation declares that it may, or, with no occupation yet, its role is `CITIZEN`. The
gate is not optional bookkeeping: without it this branch would also fire for a MONSTER-role
CHILD produced by the flag-gated Natural-Creature reproduction path
(`spawn_natural_creature_offspring()`, `src/systems/world_systems/generator.py`), which is
parentless but still carries a real nonzero `birth_tick` -- the no-birth-record exclusion below
does not catch it, so this gate is the only thing preventing an incoherent
`MONSTER_HORDE`-faction entity from being handed a citizen occupation.

A second gate, `is_excluded_no_birth_record()`, additionally excludes any entity for which
`lifecycle.birth_tick == 0 AND lifecycle.parent_a_entity_id is None AND
lifecycle.parent_b_entity_id is None` all hold at once (a compound check, not `birth_tick == 0`
alone -- `HumanoidReproductionService.process_reproduction()` has no explicit `tick > 0` guard,
so a real Humanoid-path child can be born at tick 0 with non-`None` parent ids; the compound form
correctly treats that case as "has a birth record"). Forward-compatibility caveat: this is not
provably safe against a hypothetical future reproduction path with neither an accumulation gate
nor tracked parent ids -- no such path exists in the live codebase today.

**Direction.** `choose_archetype(entity, state)` (`src/ai/coming_of_age.py`) draws one of the content roles that declare an open job (shopkeeper, worker, guard, in
their declared order) via `DeterministicRNG(state.seed).weighted_choice(Domain.STRATEGIC,
state.tick, entity.id, roles, weights)` -- a genuine seeded weighted-random draw, never Python's
unseeded `random` module and never a deterministic argmax (an argmax over shared regional-need
terms would reproduce `OccupationChangeGoalScorer`'s exact zero-variance convergence bug through
a different mechanism). The weight vector comes from the pure function `compute_role_weights()`:

```
weight(role) = max(WEIGHT_FLOOR,
    BASE_WEIGHT
    + PERSONALITY_COEFF * personality_term(role, entity.identity.personality)
    + PARENTAL_COEFF    * parental_term(role, entity, state)
    + regional_coeff    * regional_need_term(role, entity, state)
)
```

- `personality_term`: the personality trait each open job declares (shopkeeper greed, worker industry, guard bravery) (mirrors
  `PersonalityService.get_goal_modifiers()`'s own trait-to-domain mappings, `src/ai/
  personality.py`).
- `parental_term`: count of the entity's resolvable, active parents (via `state.entities.get()`,
  skipping a `None` id, a removed/dead parent, or `lifecycle.active is False`) whose occupation
  currently fills that job -- 0, 1, or 2. A parentless or fully-inactive-parent entity yields a flat 0.0 for
  every role, never a crash and never a fallback toward a specific occupation.
- `regional_need_term`: `max(0.0, target_count(role) - live_count(role))`, read-only reuse of
  `OccupationChangeGoalScorer`'s own region-lookup and per-role headcount tally as an input
  signal (each job's declared density and the minimum slot count; live count is by the job an occupation fills) --
  not a duplicate of that scorer's own selection behavior. `region is None` yields 0.0 for every
  role.
- `WEIGHT_FLOOR = 0.05` guarantees every role keeps strictly nonzero draw probability regardless
  of how skewed the other three terms get -- the structural guard behind the convergence property
  below.

**Durable record.** The roll produces exactly one identity write: the occupation of the role that
declares `open_job` for the drawn legacy role, and the legacy role it declares
(`IdentityUpdate(role_set=..., occupation_set=...)`; ch01 Identity Fields, divergence 2.282). With no
such role neither field is written and the child still becomes an adult. The write is merged via
`replace()` onto the same `EntityUpdate.identity` that already carries `life_stage_set` for this
tick's CHILD->ADULT transition -- committed only through the authoritative apply pipeline
(`ApplyPath.apply_generation`/`IdentityPatch.apply()`), never a direct-mutation shortcut. The
origin-stage check (`entity.identity.life_stage == LifeStage.CHILD`, read from the pre-tick
frozen entity) is what guarantees the roll fires exactly once: once the durable `life_stage_set`
write lands, the entity's next frozen snapshot has `life_stage == ADULT`, so the branch's origin
check no longer matches on subsequent ticks.

**Convergence-risk metamorphic guard (permanent property, not just a test artifact).** Holding
`personality_coeff`/`parental_coeff` fixed, increasing `regional_coeff` must strictly increase
the entropy of the resulting weight distribution -- it must never collapse variance toward a
single dominant role. This is the direct correction for the convergence bug class
`OccupationChangeGoalScorer`'s fixed-priority-first-fit selection demonstrates: any same-region
batch of children sharing a regional-need term would otherwise deterministically converge on one
role. `WEIGHT_FLOOR` plus the genuine `weighted_choice` draw (rather than argmax) are what keep
this property true empirically for any same-tick, same-region batch, verified by
`tests/unit/strategic/test_coming_of_age_archetype_choice.py`.

**Out of scope (deliberate).** No `GoalKind`/`GoalScorer` registration -- Coming of Age stays a
direct `LifecycleSystem` write, never a goal-hierarchy candidate evaluated by
`StrategicIntelligenceSystem.evaluate_strategic_intent()`. No change to
`OccupationChangeGoalScorer`'s own fixed-priority selection logic -- the job data is a read-only reuse target. No
long-run corpus-tier population-pressure convergence property (idea 38) -- the metamorphic guard
here is a bounded single-tick synthetic batch, not a long-run corpus claim.

**Source:** `src/ai/coming_of_age.py` (`compute_role_weights`, `is_excluded_no_birth_record`,
`choose_archetype`); `src/systems/lifecycle_systems/lifecycle.py`
(`LifecycleSystem.resolve_lifecycle()`'s Coming of Age sibling branch, beside the ELDER branch);
`src/platform/rng.py` (`DeterministicRNG.weighted_choice`); `src/core/enums.py`
(`Domain.STRATEGIC`); `src/core/updates.py` (`IdentityUpdate.role_set`)
(TCK-20260902-COMING-OF-AGE-ARCHETYPE-CHOICE, 2026-09-02)

---

## 10. Clan Lifecycle Law (idea 40/M4, SOC-264)

`ClanState` is wired into the authoritative mutation pipeline for the first time. Clan joining
follows the same propose/accept `ContractKind`/`SocialAppraisalSystem` pattern §8 Marriage
Proposal Law already documents; leaving and succession are unconditional service-level lifecycle
transitions, never scoring functions and never a new tier-5 project kind.

> **Current play.** No clan exists in play (`AuthoritativeState.clans` starts empty; nothing creates one; see Out of scope below) and nothing issues JOIN_CLAN or LEAVE_CLAN, so this law and §10a do not run in play (see 07, Contract Kinds, Current play).

**Gate.** `ContractKind.CLAN` routes through `SocialAppraisalSystem.appraise_contract()`'s shared
trust prelude exactly like every other contract kind, with no Clan-specific threshold: hard-cancel
to `CANCELLED`/`TOTAL_DISTRUST` when `trust_score < 0.2` or `feeling < -0.8`; hard-cancel to
`CANCELLED`/`BETRAYAL_HISTORY` when `betrayal_count > 0 and trust_score < 0.4`. Once the prelude
passes, `_appraise_clan()` always accepts (`ACCEPTED`, `ReasonCode.CLAN_JOIN_ACCEPTED`) -- the
prelude alone is the entire gate, with no additional utility/risk model and no `tension_level`
interaction of any kind.

**Direction.** `CoreActions.execute_join_clan()` (`src/engine/domain/core_actions.py`) builds a
transient (non-persisted) `ContractState(kind=ContractKind.CLAN, source_id=joiner,
target_id=clan.leader_entity_id, status=OFFERED)` and calls
`appraise_contract(leader, temp_contract, context)` -- **the Clan's leader appraises the joining
entity**, the same "target appraises source" direction `execute_propose_marriage` already uses.
Leaving (`execute_leave_clan()`) has no appraisal gate at all -- it is unconditional.

**Durable record.** Unlike Marriage's per-entity `EntityUpdate.strategic` record, joining and
leaving write a `ClanUpdate` into `StateUpdate.clan_updates` (registry-keyed by `clan_id`,
mirroring `FactionUpdate`/`StateUpdate.faction_updates`). Because `ActionRouter.execute_action` is
contractually locked to `Dict[int, EntityUpdate]`, `execute_join_clan`/`execute_leave_clan` cannot
themselves emit a `ClanUpdate` -- they only decide ACCEPTED/CANCELLED and signal the outcome via
the ordinary `task.payload_set` annotation every action already relies on
(`ActionRoutingPhase.route()`). A second, dedicated pipeline phase, `ClanLifecyclePhase`
(`src/engine/pipeline_phases/clan_lifecycle.py`, run immediately after the existing `groups`
phase), reads that SUCCESS/FAILURE outcome and performs the actual `ClanUpdate` write. This
two-phase split -- action handler decides, phase commits -- is a deliberate design, not
incidental.

**Succession.** `ClanLifecycleService.process_succession()` (`src/systems/social_systems/
clan_lifecycle.py`) promotes the highest-sociability surviving member to `leader_entity_id`
immediately whenever the leader is dead/inactive/`None`, with **no 0.2 sociability-margin gate**
-- explicitly contrasted with Group's `PartyLifecycleService.check_leadership()` (SOC-228), which
only re-elects a *living* leader's replacement when the challenger's sociability exceeds the
current leader's by >= 0.2. Clan succession promotes on death alone; there is no "current"
sociability to beat once the leader is gone. Leader liveness uses the same same-tick-effective-
state pattern `GroupSystem.update_groups()`'s `is_alive`/`is_active` helpers use (reading the
current tick's `StateUpdate.entity_updates` before falling back to the frozen start-of-tick
`EntityState`), re-implemented locally in `ClanLifecycleService` rather than imported from
`groups.py`, to avoid coupling Clan lifecycle to Group lifecycle. Tiebreak: lowest entity id,
the same numeric convention `PartyLifecycleService.check_leadership()` uses (reused as a rule, not
via shared code).

**Dissolution.** `ClanLifecycleService.process_dissolution()` sets `dissolved_tick` only when
`member_entity_ids` **and** `asset_ids` are **both** empty simultaneously -- either alone does not
dissolve the Clan. This is a deliberate divergence from Group's `GroupSystem.update_groups()`,
which dissolves unconditionally the moment its leader dies/deactivates (SOC-176/SOC-189); Group's
dissolution path is untouched by this ticket and does not apply to Clan. `process_dissolution`
reads the start-of-tick `state.clans` snapshot, so a Clan whose last member leaves this same tick
dissolves on the *following* tick's pass -- the same one-tick lag `FactionAwarenessService`
already documents ("one-tick lag is inherent (state frozen)"), not a new pattern.

`ClanState.asset_ids: Tuple[int, ...] = ()` is the field this dissolution check reads for the
asset/institutional-footprint half of the gate. **It is currently always empty in every real run
-- no producer or consumer of this field exists anywhere in the codebase.** Nothing in this
ticket's scope grants, spends, or otherwise populates `asset_ids`; it is populated only by direct
`ClanState(...)` construction in tests. Because of this, the "zero assets" half of the AND-gate is
**inert** in practice today: `asset_ids` is always `()`, so `process_dissolution` currently
reduces to a members-only check for every Clan a real simulation run can produce. This is not a
bug and not silently load-bearing -- it is the intentional minimum schema slot the AC requires,
with the real asset-granting mechanic explicitly deferred to a future ticket (see Out of scope
below). A future reader must not mistake `asset_ids` for a currently dual-gated, load-bearing
condition; today it is dead weight the gate carries for forward compatibility only.

**Out of scope (deliberate).** Idea 68 (Inter-Clan Relations) -- `ClanState.tension_level` is
read/written by nothing in this ticket, and no diplomacy/alliance/war-adjacent field or logic is
added. No asset-granting/consuming mechanic -- `asset_ids` is read-only in this ticket's
dissolution check (see above); a future ticket owns whatever mechanic actually grants or spends
Clan assets. No Clan founding/creation logic -- Clans are pre-existing; tests construct
`ClanState` directly for fixtures, the same way `FactionState` tests do. No personal
inheritance/heir assignment -- Clan leadership succession (`leader_entity_id`) is unrelated
durable state from `TCK-20260824-DEFAULT-HEIR-ASSIGNMENT`'s heir field; the two "succession"
concepts must not be conflated.

**Source:** `src/core/state.py` (`ClanState.asset_ids`, `AuthoritativeState.clans`);
`src/core/updates.py` (`ClanUpdate`, `StateUpdate.clan_updates`); `src/engine/apply.py`
(clan-merge block); `src/core/strategic.py` (`ContractKind.CLAN`); `src/core/enums.py`
(`ReasonCode.CLAN_JOIN_ACCEPTED`/`CLAN_JOIN_DECLINED`); `src/systems/social_systems/appraisal.py`
(`SocialAppraisalSystem._appraise_clan()`, `appraise_contract()`'s `CLAN` dispatch branch);
`src/systems/social_systems/clan_lifecycle.py` (`ClanLifecycleService`);
`src/engine/pipeline_phases/clan_lifecycle.py` (`ClanLifecyclePhase`);
`src/engine/domain/core_actions.py` (`execute_join_clan`/`execute_leave_clan`);
`src/engine/domain/action_router.py` (`"JOIN_CLAN"`/`"LEAVE_CLAN"` branches); `src/engine/
pipeline.py` (`clan_lifecycle` phase, run after `groups`); `src/observability/events.py`
(`ClanMemberLeftEvent`, `ClanSuccessionEvent`) (TCK-20260903-CLAN-LIFECYCLE-SUCCESSION, SOC-264,
2026-09-03)

### 10a. Clan Reputation & Guilt-by-Association Law (idea 54/M5, SOC-272)

`ClanState` gains a second scalar, `clan_reputation: float = 1.0` (clamped `[0.0, 2.0]`) --
the Clan's own aggregate standing, structurally distinct from any individual member's
`SocialComponent.public_reputation`/`regional_reputation` (idea 53/idea 60, SOC-267/SOC-266).
`clan_reputation` is never derived by summing/averaging member reputations; it accrues and
decays only through the explicit misconduct deltas below. `ClanState.tension_level` (idea 68,
still out of scope) is untouched by this law.

**Write path.** The sole legal mutation point is `apply.py`'s existing clan-merge block
(`src/engine/apply.py:379-396`, the same block SOC-264 established), extended with one more
additive-delta line: `new_reputation = max(0.0, min(2.0, existing.clan_reputation +
cu.clan_reputation_delta))`, mirroring `FactionState.tension_level`'s clamp pattern at the
adjacent block. The only field carrying a delta into that block is the new
`ClanUpdate.clan_reputation_delta: float = 0.0` (`src/core/updates.py`), folded into
`ClanUpdate.is_noop()`'s existing check. Two producers exist:

- **Party defection (live).** `GroupPhase.resolve()` (`src/engine/pipeline_phases/groups.py:163-170`)
  calls the new `ClanLifecycleService.find_clan_id_for_entity(state, m_id)` reverse lookup
  immediately after `PartyLifecycleService.check_defection()` returns a non-`None` entity
  update, and if the defector belongs to a Clan, appends
  `ClanUpdate(clan_id=clan_id, clan_reputation_delta=CLAN_REPUTATION_MISCONDUCT_DELTA)` to
  `new_clan_updates`. This is the only live-pipeline trigger for `clan_reputation` today.
  Runs as pipeline phase `"groups"` (`src/engine/pipeline.py:402`).
- **Contract betrayal (pure-function only, not live-wired).**
  `ContractService.compute_betrayal_clan_reputation_update(betrayer_id, state, tick)`
  (`src/systems/social_systems/contracts.py:263-291`) performs the same reverse lookup and
  returns a `ClanUpdate` with the same delta. It is deliberately kept separate from
  `resolve_contract_outcome()` because that method's `Tuple[StrategicUpdate,
  List[SocialUpdate]]` return shape is unpacked by every existing caller/test and must not
  change. **Disclosed gap, not fixed by this ticket. Updated 2026-09-13
  (`TCK-20260912-CONTRACT-EXPIRY-DUAL-MECHANISM-DETERMINATION`):** the production caller of
  `resolve_contract_outcome()` used to be `ContractService.process_active_contracts()`, but
  that phase was confirmed unreachable in normal sequential tick progression (a separate,
  earlier-running phase always transitioned the contract away from `ACTIVE` first) and was
  deleted as a duplicate mechanism. The sole production caller today is
  `ContractLifecyclePhase.resolve_expirations()` (`src/engine/pipeline_phases/contracts.py`,
  wired as pipeline phase `"contracts"`, `src/engine/pipeline.py:222`), which always calls it
  with `success=True` and never passes `betrayal=True`/`betrayer_id` -- this pre-existing
  condition means `compute_betrayal_clan_reputation_update()` is reachable only from direct
  unit tests today, not from any live simulation run. A future ticket owns wiring a real
  betrayal-detection trigger into `resolve_expirations()`.

**Shared constant.** `CLAN_REPUTATION_MISCONDUCT_DELTA: float = -0.25`
(`src/systems/social_systems/clan_lifecycle.py`) is used by both producers -- no source
doc distinguishes the relative severity of defection vs. betrayal at the clan level, so one
constant covers both rather than two arbitrarily-differentiated magnitudes.

**Reverse lookup.** `ClanLifecycleService.find_clan_id_for_entity(state, entity_id) ->
Optional[str]` (`src/systems/social_systems/clan_lifecycle.py:40-51`) is a plain O(n_clans)
scan over `sorted(state.clans.items())`, returning the first Clan whose
`member_entity_ids` contains `entity_id`. No entity->clan index exists in durable state; a
scan was chosen over adding an index because no evidence in this repo's fixtures shows
Clan counts large enough to warrant one (unit fixtures build 2-6 clans directly; no world or scenario has a clan, see Current play above). Sorted iteration is mandatory here, consistent with `to_canonical_dict()`
and the apply.py clan-merge block's own sorting convention.

**Read path -- stranger-judgment blend.** `SocialAppraisalSystem.appraise_contract()`'s
no-feeling ("stranger") branch (`src/systems/social_systems/appraisal.py:51-70`) gains
one additive term:

```
clan_id = ClanLifecycleService.find_clan_id_for_entity(state, source_id)
clan_trust = (state.clans[clan_id].clan_reputation / 2.0) if clan_id else 0.5

trust_score = (
    (public_trust * 0.7)
    + (history_trust * 0.3)
    + (clan_trust - 0.5) * CLAN_INFLUENCE_WEIGHT
)
```

`history_trust` is the share of the stored trust, `(trust + 1) / 2`, so a stranger is 0.5 (ch07 §1).

`CLAN_INFLUENCE_WEIGHT = 0.2` (`src/systems/social_systems/appraisal.py`) bounds the clan
term to at most +/-0.1 (a full `clan_trust` swing from its floor 0.0 to its ceiling 1.0
times 0.2). This is a strictly additive delta, not a re-weighting of the two existing
terms: when the source has no Clan (`clan_id is None`), `clan_trust` defaults to `0.5`, the
delta term evaluates to exactly `0.0`, and the formula reduces byte-for-byte to the
pre-existing pinned formula (`public_trust * 0.7 + history_trust * 0.3`) that
**SOC-134** (P0, `docs/parity_ledger/social_narrative.yaml`) certifies. SOC-134's `status`
and `test_path` are unchanged by this law -- only its `v2_evidence` text was extended to
describe the new formula shape, since the no-clan case it tests remains bit-identical.
The private-feeling branch (private-history judgment) is untouched and deliberately stays
clan-blind: a member with direct history is judged on that history, never diluted by their
counterpart's clan standing. `_appraise_clan()` (the `ContractKind.CLAN` join-offer
appraisal) is a separate code path and is not affected by this blend.

**Guard.** `tests/architecture/test_social_write_paths.py`'s existing scan for
`public_reputation=`/`regional_reputation=` writes outside its allowlist provides defense
in depth; `tests/architecture/test_clan_reputation_write_paths.py` additionally asserts (a)
`ClanState.clan_reputation` is written only by `apply.py`'s clan-merge block, and (b) no
`SocialComponent.public_reputation`/`regional_reputation` write occurs anywhere in the
clan-reputation code paths above.

**Out of scope (deliberate).** No `PublicReputationProfile`/`ReputationUpdateService`
wiring (confirmed dead code, zero call sites). No entity->clan index structure. No live
betrayal-detection trigger in `resolve_expirations()` (see above). No change to
`_appraise_clan()`'s CLAN-join gate.

**Source:** `src/core/state.py` (`ClanState.clan_reputation`); `src/core/updates.py`
(`ClanUpdate.clan_reputation_delta`); `src/engine/apply.py` (clan-merge block's reputation
clamp); `src/systems/social_systems/clan_lifecycle.py`
(`ClanLifecycleService.find_clan_id_for_entity`, `CLAN_REPUTATION_MISCONDUCT_DELTA`);
`src/engine/pipeline_phases/groups.py` (`GroupPhase.resolve()`'s defection hook);
`src/systems/social_systems/contracts.py`
(`ContractService.compute_betrayal_clan_reputation_update`);
`src/systems/social_systems/appraisal.py` (`appraise_contract()`'s stranger-judgment blend,
`CLAN_INFLUENCE_WEIGHT`) (TCK-20260904-CLAN-REPUTATION-ASSOCIATION, SOC-272, 2026-09-04)

## 11. Information Hub Knowledge Accumulation & Propagation Law (idea 41, M4)

`InformationProviderState` gains a real knowledge-accumulation mechanism, and a second,
independent mechanism propagates "critical" `WorldEvent`s City-to-City and City-to-Country using
`FactionState`'s existing `territory`/`diplomatic_relations` topology. Both are gated behind one
new flag, `ENABLE_INFORMATION_HUB_ACCUMULATION` (default OFF, DEV-002).

**Apply-path fix (prerequisite).** `ApplyPath.apply_generation`'s `AuthoritativeState(...)`
constructor call never carried `information_providers` forward -- unlike the adjacent
`factions=new_factions`/`clans=new_clans` pattern, no `information_providers=` keyword was passed
at all. Because `AuthoritativeState.information_providers` defaults to an empty dict, this silently
reset the durable provider registry to `{}` on every single tick apply, discarding both
`prior_state.information_providers` and any `StateUpdate.information_providers_update` regardless
of writer. This broke the already-shipped `STRAT-230` `LeadContradictionSystem` reliability
decrement too -- that mechanism's own `enforce()` logic was always correct, but its output never
survived a tick boundary in any real run; it was only ever observed by tests calling `enforce()`
directly. `src/engine/apply.py` now carries `information_providers` forward via the same
carry-forward-and-merge pattern as `factions`/`clans`. This is a wiring fix, not a change to
`LeadContradictionSystem`'s own decrement logic, `_RELIABILITY_PENALTY`, or `_RELIABILITY_FLOOR`.

**Accumulation.** `InformationProviderState` gains `knowledge_accumulated: int = 0` -- a
monotonically non-decreasing counter, distinct from `reliability_score` (trustworthiness) and
`knowledge_age` (freshness). `InformationAccumulationService.record_quest_reported_back()`
(`src/domains/information/accumulation.py`) is decision-only: given a provider, it returns a
replacement with `knowledge_accumulated + 1` and `knowledge_age` reset to `0`. The trigger is
hooked into `QuestResolutionSystem.enforce()`'s existing `is_newly_completed` branch
(`src/engine/quests.py`), directly beside the pre-existing ESCORT-kind reputation side effect --
when `ENABLE_INFORMATION_HUB_ACCUMULATION` is `"ON"` and the completed quest's
`QuestState.source_entity_id` resolves to a registered provider, that provider's counter
increments via `StateUpdate.information_providers_update`. Gated on `is_newly_completed` only (not
`is_retry_pending`), so a reward-delivery retry across ticks cannot double-increment.

`QuestState.source_entity_id` is an existing field this mechanism *reads*, not one this ticket
*populates* -- `GuildAction.visit()` (`src/town/guild.py`) never sets it (`source_entity_id=None`
on the Guild path), so the accumulation trigger is structurally inert in every real corpus run
today even with the flag ON. It is proven correct via direct unit-level construction of a
`QuestState`+`InformationProviderState` pair driven through the full `apply_generation` path, not
via corpus reachability. Building the Guild-to-provider attribution/seeding pipeline that would
make this live is explicitly out of this ticket's scope (a disclosed gap, not a silent narrowing).

**Propagation.** `InformationPropagationService` (`src/engine/faction_decision.py`, beside
`FactionAwarenessService`) reads `state.recent_world_events` -- the same bounded, one-tick-lagged
window `FactionAwarenessService.compute_tension_updates()` reads -- and, for every event with
`severity >= 0.8` (`_CRITICAL_SEVERITY_THRESHOLD`, this ticket's own reasoned "critical" anchor,
chosen over the disjoint `SimulationEvent.severity` vocabulary because propagation walks
`WorldEvent`s specifically) whose `region_id` sits inside a faction's `territory`:

- **City-to-City:** emits a new `WorldEvent(category=CRITICAL_INFORMATION_PROPAGATED)` at every
  *other* region in that same faction's `territory`.
- **City-to-Country:** emits the same event at every region in another faction's `territory`, but
  **only** when `diplomatic_relations.get(other_id, DiplomaticState.NEUTRAL) == ALLIED`. NEUTRAL is
  deliberately excluded -- `diplomatic_relations.get(...)` defaults an *absent* relation entry to
  `NEUTRAL`, so an unrelated faction with no explicit relation to the source would incorrectly
  receive the propagation if NEUTRAL were also a propagate-gate.

`InformationPropagationService` never mutates `FactionState` -- it emits only new `WorldEvent`s via
`StateUpdate.world_events_add` (an append-only list field with multiple existing same-tick
writers), never a `FactionUpdate`. No new `FactionState` field was added; an architecture-guard
test (`tests/architecture/test_information_hub_accumulation_guards.py`) pins `FactionState`'s field
set to prove this. The phase runs in `AuthoritativeApplyPipeline.refine()` immediately after
`faction_awareness`, gated by `ENABLE_INFORMATION_HUB_ACCUMULATION` via the standard
`run_phase(..., feature_flag=...)` form.

**Guide-to-Guide / hub-to-hub exchange (AC #5) -- scoped out entirely.** No
`Conversation`/entity-dialogue class exists anywhere in `src/`, and this ticket does not introduce
one, nor a state-level stand-in for one. An architecture-guard test enforces the zero-count
directly. Any future direct-exchange-between-providers mechanic is unbuilt and unscoped by this
ticket.

**Source:** `src/engine/apply.py` (`information_providers` carry-forward-and-merge block);
`src/domains/information/providers.py` (`InformationProviderState.knowledge_accumulated`);
`src/domains/information/accumulation.py` (`InformationAccumulationService`); `src/engine/
quests.py` (`QuestResolutionSystem.enforce()`'s accumulation branch); `src/domains/world_emergence/
schema.py` (`WorldEventCategory.CRITICAL_INFORMATION_PROPAGATED`); `src/engine/faction_decision.py`
(`InformationPropagationService`); `src/engine/pipeline.py` (`information_propagation` phase, run
after `faction_awareness`); `src/domains/optimization/feature_flags.py`
(`ENABLE_INFORMATION_HUB_ACCUMULATION`) (TCK-20260903-INFORMATION-HUB-ACCUMULATION, idea 41,
2026-09-03)

## 12. On-Death Lineage Dispatch: Inherited Feuds & Dying Wishes (ideas 55+58, M5)

Design ideas 55 (Feuds Outlive the Feuders) and 58 (A Dying Wish) both fire at the identical
trigger moment -- death, once `heir_entity_id` resolves -- so they are implemented as one dispatch
point with two thin handlers inside `LifecycleSystem.resolve_lifecycle` (`src/systems/
lifecycle_systems/lifecycle.py`), called once heir resolution completes and before the existing
heirloom-transfer block.

**Dispatch point.** `resolve_lifecycle` already resolves `heir_entity_id` deterministically (either
the deceased's manually-set heir, or the default heir selected by `_select_default_heir`) before
transferring heirlooms. `_transfer_inherited_feud()` and `_seed_dying_wish()` are called back to
back, right after heir resolution, both writing into the same `EntityUpdate` accumulated for the
heir -- there is exactly one call site, not two independently-hooked triggers.

**Idea 55 -- Inherited Feud.** `_transfer_inherited_feud()` reads the deceased's active
Campaign-mode Nemesis blockers (`entity.strategic.blockers["nemesis_*"]`, populated only by
`NemesisRelationImporter` from `CampaignState.nemesis_relations` -- see Section 3's "Grief Urgency
& Nemesis Relations" for that importer). For each, it transfers a weakened copy to the heir via a
typed `StrategicUpdate.blockers_add_or_update`: `severity * INHERITED_NEMESIS_SEVERITY_MULTIPLIER`
(0.5), with a distinct `inherited_nemesis_{antagonist}` id so it never silently overwrites a heir's
own, independently-formed nemesis blocker against the same antagonist. This is explicitly scoped to
the Campaign-mode blocker representation only -- it does not touch the always-live legacy
sworn enemy mark and grudge of the creature cards (07 §3; tracked separately by
`TCK-20260824-NEMESIS-MEMORY-UNIT-TESTS`). Most default single-episode Kernel runs never populate
the Campaign-mode signal, so this handler is frequently a no-op -- a disclosed scope limit, not a
bug.

**Idea 58 -- A Dying Wish.** `_seed_dying_wish()` seeds a new `NamedIntentionBundle`
(`src/core/cognition.py`) onto the heir's `MotivationModel.named_intention`, source-attributed to
the deceased (`source_entity_id`), with a deterministic `text` (names the same antagonist as an
inherited feud when one exists, otherwise a generic remembrance wish -- no narrative-generation
subsystem is introduced) and `status="PENDING"`. Deliberately named distinctly from
`CommittedIntention` (`src/core/strategic.py`, Section 4's self-generated multi-step-planning
model) to avoid a naming collision. Honorable, ignorable, or rejectable: nothing in this codebase
reads `NamedIntentionBundle.status` to force an action, so seeding this bundle never
auto-executes anything.

**Same-tick cognition-write safety.** `EntityUpdate.cognition_bundle_set` is a whole-object-replace
field (`CognitionPatch.apply()`), not a per-field merge -- so `_seed_dying_wish()` follows this
codebase's established read-through-then-replace convention (mirrors `src/engine/quests.py`'s reputation
write): it reads whatever `cognition_bundle_set` an earlier same-tick phase already staged on the
heir's `EntityUpdate` (falling back to `heir.cognition` if none), and replaces only the
`motivation.named_intention` sub-field on top of that base, before writing back. A same-tick
collision with another `cognition_bundle_set` writer therefore never silently clobbers either
write.

**Source:** `src/systems/lifecycle_systems/lifecycle.py`
(`LifecycleSystem._transfer_inherited_feud`, `LifecycleSystem._seed_dying_wish`,
`INHERITED_NEMESIS_SEVERITY_MULTIPLIER`); `src/core/cognition.py` (`NamedIntentionBundle`,
`MotivationModel.named_intention`) (TCK-20260904-LINEAGE-DEATH-DISPATCH, ideas 55+58, M5,
2026-09-04)

---

## 13. Perceived Power Assessment (Completing and Enabling Combat Engagement)

**Status: built, except part of §13.7.** `TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER` (#190) built §13.2, §13.3,
§13.6 and the witness scan of §13.7 and turned `ENABLE_COMBAT_ENGAGEMENT` on (STRAT-273, re-assessed by `TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING`).
The witness does not yet learn more than passive observation (STRAT-373). This section was written as the law before the remaining code
that implements it existed — the Authoritative Mechanics Rule's own precedence order, applied in
the direction it names: the Bible first, code second. See `TCK-20260913-NO-MECHANISM-RECORDS-PER-
ENEMY-KIND-DANGER` for the finding that started this: no mechanism anywhere let an entity learn
that one kind of creature is more dangerous than another, so every combat capability estimate fell
back to the same hardcoded per-kind table (§6.12's own `_ENEMY_DANGER`, since removed by KNOW-04: the estimate now starts from declared common knowledge, `TCK-20260912-CAPABILITY-CONTEXT-REGION-ENEMY-DATA-ALWAYS-EMPTY`) regardless of what that
specific entity had actually seen or fought.

**This is not a new mechanism. Most of it already exists, unreachable.** `src/domains/
combat_engagement/` (`docs/simulation/domains/combat_engagement_contract.md`) already implements
a subjective pre-combat assessment pipeline — `OpponentPerceptionService` builds a power estimate
from observable signals, `CombatLearning` refines it from real combat outcomes,
`EngagementRiskEvaluator` weighs that estimate against the observer's own bravery/personality
before committing to a `CombatPosture`. When this section was written it was gated behind `ENABLE_COMBAT_ENGAGEMENT`, default
`OFF`, and had never run in a real corpus profile — the same shape as `ENABLE_GUILD_QUEST_
GENERATION` before this batch. The flag has been `ON` by default since 2026-09-14. The design specified below was worked out independently, in detail,
before this domain was found — and the separation it specifies (an entity's *estimate* of a threat
vs. how much it *heeds* that estimate) turned out to already exist in `EngagementRiskEvaluator`'s
own `bravery`-driven `personality_bias`/`risk_score`, written before either was described. **The
design was not invented here — it was rediscovered. It looked absent only because nothing has ever
run it.** This section declares the law for the completed, corrected version of that domain; it
does not authorize a second, parallel implementation.

### 13.1 The mechanism is perception, not combat

An entity forms an impression of another entity's power simply by **seeing** it within its own
perception radius (§5, 10.0 units, `SimulationDomainLogic.get_neighbor_view()`) — not by fighting
it. This is deliberate: perception happens passively and often, so the mechanism is reachable by
construction rather than gated behind combat occurring, which this arc has repeatedly found is the
harder property to guarantee. `OpponentPerceptionService.estimate()` (`src/domains/
combat_engagement/perception.py`) already does this — the passive tier exists; §13.3 corrects its
formula. Combat is a second, better information source (§13.4); witnessing combat is a third
(§13.7) — observation is not the only tier, but it is the default, always-on one.

### 13.2 True power, apparent power, and the estimate

**The decision law (M1 item 2, `TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM`; the one place this rule is written).** Every "can I win?" decision, whether a posture, an outmatched check, a hunt or the order of targets, reads one judgement, `judge_power(observer, other, state)`, and nothing else. It returns the other's perceived power band and the observer's own band on one scale (the cuts, `band_step`, `avoid_ratio` and the confidences are data in the power settings), the basis of the read, and its confidence:
- **Basis.** FOUGHT: the observer's wits are at least medium and its opponent memory holds a recorded outcome against this individual. OBSERVED: its wits are at least medium, its opponent memory holds an entry for this individual, and it perceives the other now or the other hit it within the last 10 ticks: a body that runs with its back turned does not forget the strength of a foe it has met and that strikes it (its wounds and company stay unread while out of sight). Both read the other's true band. KIND_BELIEF in every other case (low wits, no species, no memory entry, or an entry with no outcome while neither perceived nor freshly hit): the observer goes by the other's apparent size and what it believes about that species (`believed_danger_rank`: what it learned from its own fights, else the common belief; §13.6).
- **One scale.** Opponent power is the observer's own power, as the unit, scaled by `band_step` to the power of (perceived band minus own band). The own band counts the observer's own wounds (a body under half hp counts itself one band lower) and its own company (below); its `own_power` stays unscaled as the unit. The visible weapon is a signal that a body can read, never a power term, and the observation noise and the memory blend no longer reach the decision.
- **Company.** Each side counts one band higher when `company_min_bodies` (2) or more bodies keep it company. A body of a side is near enough when it stands within `company_radius_tiles` (4) of the body whose company it is, **or** within `company_enemy_radius_tiles` (6) of the body that side is judged against (both Manhattan); one test decides this for both sides. A shared enemy alone never makes a companion: a third side standing beside the enemy counts for neither. Both sides are counted only when the observer perceives the other, from the bodies the observer perceives, and every count comes before the one clamp of the band. The same rule holds for every kind.
  - **The other's company** stands near the other or near the observer, shares its faction or species, and reads to the observer as the other does (the same `can_eat` answer and faction verdict).
  - **The observer's own company** stands near the observer or near the other, is of the same faction as the observer, whatever its species (two bodies without a people both read `neutral` and count for each other, as on the other's side), has the observer's `can_eat` answer about the other, and did not just step away from the other. A companion need not see the other body itself. The other's company above still counts faction **or** species, so the two sides are not counted alike. It need not be fighting, hold a report or answer anything.
  - **Limit:** a party of mixed factions is not company: group and contract membership are not read, so a member of another faction adds nothing to the observer's own company.
- **Memory** changes the confidence and the uncertainty only, never the power or the band.
- **Posture.** The observer avoids when `band_step` to the power of (perceived band minus own band) is strictly above `avoid_ratio`; an equal band is not avoided.
- **Target order.** A subject ranks the hostiles it sees by perceived band against its own band (the own band is read per hostile and can differ between them, because which bodies count as the observer's company depends on who just stepped away from that hostile and who can eat it), then by the visible hp fraction and distance.
- **No second path.** Outside the seam no decision module reads `true_power`, `apparent_power`, a raw combat stat of another body or a believed-danger number; a source test pins this with an empty allow-list.

The staged pipeline below is how the seam builds its read of another body and what the observer's uncertainty is made of; where it says an estimate or a noise term drives a decision, the law above supersedes it.

The pipeline has three distinct stages, kept distinct on purpose:

```
true power  →  apparent power  →  observation error (power-gap driven)  →  observer's estimate
```

- **True power**: an entity's own real, static combat strength —

  ```
  true_power(entity) = entity.combat.atk + entity.combat.def_stat * 0.5
                        + entity.combat.max_hp * 0.1
  ```

  computed identically for both sides of a comparison. In the judgement, the attack term is that of the
  body's normal attack (the attack of its sort, times its strength, over its pace), and the defence term
  is the one against the sort the other strikes with; an unperceived other is not read for it, and the
  physical defence stands. Skills do not enter. **Evidence, not preference, decided this
  shape**: `OpponentPerceptionService.estimate()`'s current target-power term
  (`target_lvl * 20.0`, from `evolution_level`) was checked against a real sample of 214 entities
  compiled across 5 corpus worlds (`frontier_marches`, `frontier_living_world`,
  `frontier_extended`, `crowded_frontier`, `quest_dense_frontier`; seed 42) — **every entity in
  every world compiles at `evolution_level == 1`.** Levelling happens during simulation via XP, not
  at world authoring, so a level-only term does not discriminate poorly — for a freshly compiled
  world it does not discriminate *at all*: `gap` (§13.3) would be exactly zero for every pair, in
  every world, at the moment this mechanism could first matter. §13.3's core promise — high
  uncertainty exactly at even matches — would instead report maximum uncertainty for every
  observation unconditionally, which is not the mechanism failing loudly, it is the mechanism
  never actually running at all while every test asserting "similar power reads as uncertain"
  passes regardless.
  - **`evolution_level` is deliberately excluded, not merely unweighted.** Levelling grants
    attribute points (`docs/mechanics/01_entity_anatomy.md` § "Level Up Rewards", attribute growth), and
    those points feed the same `Attack`/`Defense`/`Max_HP` derived-stat formulas this term already
    reads (§`01_entity_anatomy.md` § "Derived Combat Stats": `Attack = base_atk + strength *
    0.5 + gear_atk`, similarly for `Defense`/`Max_HP`). A leveled-up entity's greater strength is
    therefore already fully present in `atk`/`def_stat`/`max_hp` — adding `evolution_level` again
    would credit the same progression twice. This is a correctness exclusion, not a tuning choice.
  - **`atk + def_stat * 0.5` reuses `CapabilityEstimateService`'s own existing sub-expression**
    (§6.12's `base_power` numerator) rather than inventing a new stat term — the same 214-entity
    sample shows this alone already spans 4.5–28.0, a real 6.22x range at identical (level-1)
    entities, confirming it discriminates where level does not.
  - **`max_hp` is a real, separate strength axis this term would otherwise drop.** The same sample
    shows `max_hp` spanning 35–150 (4.3x) independent of the `atk`/`def_stat` spread — an entity
    that takes four times as long to kill is not equally dangerous at equal attack/defense. This is
    distinct from apparent power's own `hp_ratio` condition adjustment (§13.2, below): that
    captures *how hurt an entity is right now*; `max_hp` here captures *how much killing a healthy
    version of it takes*. Both are real and belong. Scaled by `0.1` here so its raw 35–150 range
    does not swamp the 4.5–28 stat term — a first-pass coefficient, not a tuned one; see the
    deferred-tuning register entry below.
  - `CapabilityEstimateService`'s own `base_power` (§6.12) itself remains a different, non-
    symmetric *ratio* against a specific enemy's danger/level, not a standalone power value — it is
    not reusable wholesale for a symmetric gap, only its `atk + defense * 0.5` sub-term is.
  - **The relative weights above (`0.5`, `0.1`) are a first pass, evidence-backed on which axes
    matter and awaiting real-run calibration on how much — recorded in
    `docs/plans/deferred_tuning_decisions_register.md` (D-11) rather than left as undiscoverable
    magic constants.**
- **Apparent power**: `apparent_power(entity) = true_power(entity)` adjusted for the entity's
  *current condition* — `OpponentPerceptionService.estimate()` already folds in `hp_ratio` (a
  wounded target reads as weaker: `base_power *= 0.6` below 0.3 HP) and equipment signals; this
  section names that adjusted value *apparent power* explicitly, as its own concept, separate from
  the static true-power number. A badly wounded entity genuinely looks weaker, and genuinely is
  weaker right now — apparent power reflects that live condition, not just base stats.
  **Deception is a declared future extension of this same seam, not built here.** Today,
  `apparent_power()` is condition-adjusted true power, evaluated on the live path every
  observation makes — not a dormant branch behind a flag, no unused parameter, no strategy
  interface. A future mechanism (an entity presenting as weaker or stronger than its condition-
  adjusted stats would suggest) changes only what `apparent_power()` returns; nothing downstream
  of it moves. Traits/personality are the likely future driver of who deceives, per this arc's own
  precedent for entity-specific behavioral variance — named here as a pointer, not wired.
- **The observer's estimate** is `apparent_power(observed)` distorted by observation error (§13.3),
  never `true_power(observed)` read directly. This is the one invariant that makes the future
  deception hook possible at all — if any consumer ever reads `true_power` directly instead of
  going through this pipeline, that consumer is a second, incompatible path the day deception
  ships.
- **An entity's own strength enters the gap (§13.3) as `true_power`, never as an estimate.** This
  is a stated law, not an accident of which term the formula happened to reach for: an entity
  knows its own strength exactly, and only judges *others* poorly. This is defensible on its own
  terms (an entity has far better information about itself than about a stranger) and it is a
  structural requirement, not just a simplification — if the observer's own side of the gap were
  also noisy, error would compound on both sides of the comparison and the estimate would carry no
  reliable signal at all. **Fallible self-assessment — an entity over- or under-estimating its own
  strength — is a real, declared future extension, not built here.**
  `SelfCombatEstimateService` (`src/domains/combat_engagement/self_estimate.py`) is its natural
  home when it is: overconfidence (an entity overestimating itself) is one of the most realistic
  failure modes there is, and this seam is what would let it exist without touching the gap
  formula itself — the gap would simply read a self-estimate instead of `true_power` on that side,
  the same substitution `apparent_power` already makes for the observed side.

### 13.3 Observation error is driven by the power *gap*, not the observer alone

An entity can reliably tell that something is far stronger or far weaker than itself. It genuinely
cannot tell with a comparable opponent — that uncertainty is real and must show up as uncertainty
in the data, not as a slightly-off number. Error is therefore a function of the *gap*:

```
gap = |true_power(observer) - apparent_power(observed)|
```

**This replaced `OpponentPerceptionService.estimate()`'s former flat threshold**
(`if perception < 4: uncertainty += 0.15`; gone since #190, now `power.py::gap_uncertainty`), which cannot express "confident about extremes,
doubtful about equals" — a fixed threshold produces the same uncertainty bump regardless of how
mismatched the pair actually is. A large gap must produce a confident, roughly accurate estimate; a
small gap must produce high uncertainty — the estimate itself becomes unreliable, and the
observer's own `Perception (PER)` attribute (`docs/mechanics/01_entity_anatomy.md` §1,
`AttributeComponent.perception`, an existing core attribute, scale 1–99 — "critical hit chance and
world discovery"; extended here, not duplicated — already read by `OpponentPerceptionService`
today, just not gap-weighted) modulates how quickly that uncertainty resolves as the gap widens: a
higher-`PER` observer needs a smaller gap before its estimate sharpens.

**This is the point of the design, not a side effect to smooth away: uncertainty is highest exactly
where the decision matters most.** Judging a rat or a dragon is easy and low-stakes — the gap is
huge either way. Judging an even match is hard, and an even match is precisely the situation where
being wrong costs the most. The mechanism must not flatten that relationship in the name of making
estimates more useful; a uniformly-confident estimate would be a worse, less honest mechanism than
one that is loudly unsure exactly when it should be.

**Fixed in the same change (#190)**: `OpponentPerceptionService.estimate()` used to read
`attrs.intelligence` into a local `intel` variable that was never used anywhere in the
function. #190 removed it (`test_dead_intel_variable_is_gone`).

### 13.4 Estimation and consideration are separate — this already exists

**Knowing a threat and heeding it are different things, and conflating them models behavior
wrongly.** A wolf is not bad at sensing that a human is dangerous — it may sense this exactly as
well as a cautious human does. It charges anyway. That is low *consideration*, not poor
*estimation*. Folding the two into one number produces the wrong conclusion ("wolves have bad
eyesight") and the wrong behavior everywhere the estimate is read.

**`EngagementRiskEvaluator` (`src/domains/combat_engagement/risk_evaluator.py`) already keeps these
separate, in real code, today:** `caution = 1.0 - bravery`, `personality_bias = (bravery * 0.3) -
(caution * 0.3) + (greed * 0.1)`, `risk_score = death_risk + uncertainty_penalty - (bravery * 0.2)`.
The estimate's own accuracy (§13.3) is untouched by bravery — a brave wolf and a cautious wolf form
the *same* estimate of a threat's power; bravery only changes `risk_score`, which changes whether
the resulting `CombatPosture` is `ENGAGE` or `AVOID`. This is the wolf-vs-human distinction,
already implemented, before either was named. The posture is still recorded, but it no longer refuses a blow and no step is driven by it (divergence 2.296). This section does not add a new consideration
mechanism — it declares that the existing one is correct and names why, so nobody builds a second.

**Intelligence (`docs/core/attributes_and_classes.md`'s `INT`) is the declared future driver of how
strongly consideration is weighed** — a lower-`INT` entity (or one from a species/archetype
disposed to disregard risk, matching the wolf example) should weigh a given `risk_score` less
heavily before committing than a higher-`INT` one. `INT` is an existing attribute (today: XP gain,
magic attack, cooldown reduction) — extending its role rather than adding a new stat. This is named
as the mechanism's own future refinement point, not built in this pass; `bravery`'s existing
weighting stands as the real, live consideration signal until it is.

### 13.5 Two information tiers: observation and combat — already exists

Passive observation (§13.1–13.3) is the default, always-on tier. **Engaging in combat with an
entity is a second, better — not perfect — information source, and `CombatLearning.learn()`
(`src/domains/combat_engagement/learning.py`) already implements exactly this**: a real outcome
(`WON_EASY`/`LOST`/`NEAR_DEATH`) narrows `uncertainty` and corrects `estimated_power` toward
reality, further than observation alone does. This section declares that formula the accuracy
tier this feature relies on — no new refinement mechanism is introduced here.

**This settles what does *not* improve an estimate.** Looking harder does not sharpen it — repeated
passive observation of the same entity is not a refinement mechanism, and `CombatLearning` does not
implement one (it is keyed to combat outcomes only). A future ticket that adds observation-count-
based confidence growth would be building a mechanism this section explicitly does not specify.

**Design rationale worth recording even though the deception half of it is unbuilt**: this two-tier
structure produces a real, coherent counter to the future deception seam (§13.2), falling out of
rules already specified here rather than added for that purpose. If combat yields a better estimate
than observation, then engaging something is the natural way to see through a bluff — a strong
entity can pass as weak right up until someone actually fights it. Whoever eventually builds
deception should know this counter already exists by construction, not invent a separate one.

**§13.5a — What each real combat outcome teaches, and about whom (TCK-20260914-COMBAT-ENGAGEMENT-
PERCEIVED-POWER).** `CombatLearning.learn()`'s own vocabulary (`WON_EASY`/`LOST`/`NEAR_DEATH`/
`FLED`) answers "what did I learn about that opponent's strength" — a different question from
`CombatUpdate.outcome_kind`'s own real values (`SURVIVE`/`KILL`/`DEFEAT`/`REJECTED`, plus
`HAZARD` from world dynamics; `REBIRTH`/`PERMADEATH` were retired, `src/engine/combat.py`), which only answer "what happened to this entity." The mapping
between them is a real semantic decision, declared here as law before being built, not left
implicit in the resolver:

- **The classification is per-participant, keyed off *that participant's own* post-exchange HP
  ratio and role — never a single shared outcome for both sides.** The user's own worked scenario
  (§13.6) is decisive: an entity engages, is nearly killed, *survives*, and remembers the target as
  far stronger than it estimated — a costly win, not a loss. If a `KILL` always mapped to
  `WON_EASY` for the winner regardless of the winner's own cost, this scenario could never occur,
  and the feature would have no way to produce the exact behavior it exists for.
  - **`KILL`/`DEFEAT` where this participant is the survivor**: `own_hp_ratio_after >=
    NEAR_DEATH_HP_RATIO` → `"WON_EASY"` (the opponent was weaker than estimated; correct downward).
    `own_hp_ratio_after < NEAR_DEATH_HP_RATIO` → `"NEAR_DEATH"` (the opponent was far stronger than
    estimated; correct upward, hard). `NEAR_DEATH_HP_RATIO` (`src/core/combat_constants.py`) reuses
    the same `0.2` threshold this repo already uses elsewhere for near-death classification
    (`src/observability/event_extractor.py`/`event_shapers.py`, both re-exporting the same shared
    constant now, rather than each independently defining/re-deriving it) — recorded as D-12 in
    `docs/plans/deferred_tuning_decisions_register.md` alongside D-11.
  - **`KILL`/`DEFEAT` where this participant is the one who died**: `"LOST"` (the opponent was
    stronger than expected) — regardless of the lifecycle phase's own downstream death
    classification, which is orthogonal to what was *learned*. A dead entity still writing this
    memory is harmless (nothing reads it again). (This clause once also covered `PERMADEATH` and
    `REBIRTH`, retired with hero rebirth, `TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION`;
    the `REBIRTH` rationale "remembering what killed it in a prior life" no longer applies.)
  - **`SURVIVE`**: inconclusive for both participants — neither side's estimate should move.
    Manufacturing confidence from a fight that resolved nothing yet (both still standing, still
    fighting) would corrupt the estimate with a non-event.
  - **`REJECTED`**: no learning for either participant — nothing happened.
  - **`FLED`** (a flight that ended well, ch02 §7, not a `CombatUpdate.outcome_kind` value: the
    brain writes it, with the `combat_escape` record (the tick and the fled ids), when a choice no longer
    names a fled body that is not on it or coming for it): a weak signal, a small
    correction only. Disengaging tells an observer something (the target chose to leave rather than
    finish the fight) but far less than a resolved outcome does. **Signed deliberately: magnitude
    (`estimated_power`) is left untouched; only `confidence` rises and `uncertainty` falls, both by
    a small, fixed amount.** An entity flees because its *existing* estimate already reads the
    target as dangerous — if `FLED` pushed the estimate further up, the correction would confirm
    the very belief that caused the flight (high estimate → flee → estimate rises → flee more
    readily → estimate rises again), letting an entity become progressively more afraid of
    something it has never actually fought, purely from its own avoidance. Holding magnitude fixed
    while only firming up confidence captures "I got a closer look and survived" without that
    self-confirming loop — the combat-resolution branches above remain the only thing that moves
    magnitude meaningfully. **Wired one-sided, deliberately**:
    the fleeing entity learns a `"FLED"` correction about each body it got away from
    (`apply_fled_learning()`), but the reciprocal (each of those learning about the fleeing
    entity) is not written. Unlike the attacker/defender case below, getting away produces no
    `CombatUpdate` at all — there is no outcome for the other's HP ratio to classify, so a write on
    that side would have no real signal backing it.
- **Both participants learn from the same real exchange — never survivor-only, never attacker-only —
  for every outcome that has a real, resolved `CombatUpdate` backing both sides (`FLED`'s own
  one-sided exception above is the one case with no such event to read from).** Combat is mutual
  observation: both sides just received the highest-quality information tier available about each
  other (§13.5's own "combat is a second, better source" law), so both update. This is also required
  by the same worked scenario: the entity that flees a fight it is losing is precisely the one that
  must remember why it fled.
- **Both writes must be deterministic and order-independent.** Evaluating "attacker learns about
  defender" before or after "defender learns about attacker" must produce identical results either
  way — each participant's own `CombatLearning.learn()` call reads only that participant's own
  existing `OpponentModel` and the real, already-resolved `CombatUpdate` fields; neither call reads
  the other's in-progress result.
- **The mapping lives in one place**, tested directly, with the translation explicit — scattering
  this logic across the resolver call sites is how a second, divergent mapping appears later.
  Implemented as `src/domains/combat_engagement/learning_outcome.py`. **A plain attack and a skill
  blow run the same learning, `with_fight_learning`, not `src/engine/combat.py` itself**: that module's resolver returns a single
  `CombatUpdate` for the defender only and never has both real `EntityState` objects in scope together, so it structurally cannot write
  both sides' `OpponentModel` at once; the two action handlers build both `EntityUpdate`s from that same `CombatUpdate`. Limit:
  area blows teach nothing.
- **Gated on `ENABLE_COMBAT_ENGAGEMENT`, same as the passive-observation writes in
  `CombatEngagementPhase.apply()`** — deliberate, not an oversight: the flag stays the single real
  on/off switch for the whole feature. Without this gate, opponent memory would start accumulating
  on every real attack in every corpus profile the moment this mapping merges, before the flag
  itself ever flips — durable state growth (bounded, but nonzero) for a mechanism nothing reads
  yet, and it would mean the feature is already partially live in production on merge rather than
  at the deliberate flag-flip point this arc's own discipline calls for.

### 13.6 Memory: a third declared type, its own home, and a load-bearing eviction policy

**`OpponentModel` (`src/domains/combat_engagement/schema.py`) is the durable record — "this thing
is strong" — and it is not a `KnowledgeFact`.**
The cognition-layer knowledge model holds what an entity knows about facts — a continuously-graded
power estimate learned from passive observation does not fit it.
`OpponentModel` already exists as its own purpose-built type for exactly this — forcing it
into that layer to satisfy a doc's taxonomy would misattribute where this state lives
worse than declaring it its own kind. This is the answer, recorded with its reasoning so the next
reader sees why, not just what.

**The critical architectural point, from the mechanism's own worked scenario: store the estimate,
never the decision.** A human observes an average-looking monster, fights it, discovers it is far
stronger, remembers *that* — never "avoid this thing." The engage/withdraw choice (§13.4) is
recomputed every time against the entity's *current* power. This is what makes "…until they're
strong enough" fall out for free: the entity stops avoiding the monster not because a memory
expired, but because the gap (§13.3) closed as it grew. Storing a decision instead of an estimate
would freeze behavior at the moment it was frightened and need a second mechanism to un-freeze it.
This also makes the scenario a clean acceptance test: same entity, same monster, three phases —
engage, withdraw, engage again — with nothing changing but the observer's own power.

**No durable storage field for `OpponentModel` exists anywhere on `EntityState` today.**
`OpponentPerceptionService`/`CombatLearning` both take `memory: Optional[OpponentModel]` as a
plain function parameter; nothing persists it between ticks. Enabling `ENABLE_COMBAT_ENGAGEMENT`
alone would not produce memory — every tick would pass `memory=None` again. A bounded,
per-observer collection keyed by `subject_key` must be added to `EntityState`'s cognition state as
part of this work; this is new, not a gap in an otherwise-complete mechanism.

**Keyed per individual, not per kind, for now.** `subject_key` already supports both forms
(`"entity.42"` or `"enemy_type.wolf"`) — the schema does not need to change either way. The entity
uses the per-individual form (`entity.<id>`) today; generalizing an individual's estimate to its
whole kind is a declared future refinement, not built in this pass, and requires no rework of the
schema when it lands — only a new write rule for which `subject_key` a given observation updates.

**Eviction must be by salience, not age — an oldest-first policy here would be wrong
and would break the mechanism's own acceptance scenario.** Under such a policy, and
especially per-individual, an observer that meets a dozen other creatures after its one
frightening encounter would forget the frightening one before it ever grew strong enough to
matter — the three-phase acceptance scenario above would fail, not because the estimation logic is
wrong, but because the memory holding it was gone. **Salience must instead rise with the magnitude
of surprise** (how wrong the prior estimate turned out to be, once corrected — already computed at
the moment an estimate updates, so this is a stored score, not a new calculation) **and with the
severity of the outcome** (a near-death encounter is more salient than a routine win). A bounded
collection evicting the *lowest-salience* entry when full is the forgetting mechanism this feature
needs — and it is load-bearing for the feature's own acceptance criteria, not a performance detail,
which is why it is stated here rather than left to be "optimized" into a ring buffer later. The
bound itself is also the answer to the real cost concern: an unbounded per-individual-per-observer
collection is `O(n²)` durable state and does not scale; a small bound with salience eviction is both
the realistic behavior (an entity remembers a handful of things it has met recently or been hurt
by, and genuinely forgets the rest) and the reason the feature is affordable at all.

**A real, disclosed limitation, not fixed here**: per-individual memory requires the observed
entity's own id to remain stable across the span the memory covers. Within a single run this
holds. Across campaign episodes, survivor carry-forward (`docs/simulation/domains/
campaigns_contract.md` / `EntityCarryForward`) preserves a survivor's progression across episodes,
but monsters are regenerated fresh at each episode's own world compilation with a fresh id
sequence — a rebuilt monster is a stranger to an entity that fled from it in a prior episode. This
is a real gap in per-individual memory's own reach, not addressed by this section, and worth
knowing before anyone is surprised that cross-episode dread doesn't carry over.

**Learned danger about a species (M1 item 2, `TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER`).** The second durable record of this section is `LearnedRating` (`KnowledgeModelComponent.learned`, key `danger.<species>`): the aspect, the species, the outcome (`killed` or `hurt_by`), the tick and the believed level. It outweighs the KNOW-04 common-knowledge fact, which is left in place; with neither the belief is medium. One entry per species, the latest; it is not decayed, it dies with the body, and a campaign survivor keeps it.
- **Decisive encounter.** A loss: the damage taken from all opponents of one species in one fight is above `decisive_hp_fraction` (0.5, power settings) of the learner's max hp. A kill: an opponent dies of combat and the learner's own damage against it in that fight is above the same fraction of its max hp; the finishing blow does not matter, and damage beyond the hp it had left does not count (blows of one tick take the hp in the order they apply).
- **Direction.** Own band is the band of the learner's own `true_power`, without the wound term. A kill moves the level one down only while it is at or above the own band (floor low). A loss moves it one up only while it is at or below the own band (cap extreme). A decisive encounter that moves nothing still writes the record.
- **One move per species per fight.** A loss replaces a kill's move, applied to the level held before that fight.
- **Writer.** `FightRecordPhase` through `src/engine/pipeline_phases/kind_experience.py`; applied only by `LearnedRatingPatch`. A body with no declared species teaches nothing, and a body that dies this tick learns nothing.

### 13.7 A third tier: witnessing combat

**Seeing a wolf kill an armored guard teaches an observer the wolf is dangerous without the
observer ever fighting it.** This is a real, buildable third tier, better than passive observation
and worse than personal combat, and it does not require a new event field: combat-resolution
`SimulationEvent`s already carry participant `entity_id`/`target_id` and a `tick`; a witness is any
other entity within perception radius (§13.1) of a participant's own `state.entities[...].
navigation.position` at that tick — the same neighbor-view scan §13.1 already uses, applied to
combat events instead of to the observer's own idle scanning. No speculative field is added; the
positions and the participant ids already exist on the state the phase processing these events
already has.

**Limit (STRAT-373, `TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING`):** the witness scan is built (`phase.py::_apply_witnessed_combat`), but the
witness gets a plain passive estimate (with the §13.9 noise) and nothing from the fight's outcome; only
the memory's salience is raised. So witnessing is not yet better than passive observation.

### 13.8 Declared future seams — named, not built

- **Hearsay**: entities telling each other what is dangerous, now that the guild-lead/information
  layer is genuinely reachable (`TCK-20260912-KNOWLEDGE-INVESTIGATION-LAYER-INERT-NO-FACTS-NO-
  LEADS`, done this arc). Named as a future source in the same accuracy hierarchy — hearsay <
  observation < witnessed combat < personal combat — so the tiering has an obvious slot when it is
  built. No code.
- **Group power**: judging a pack rather than a single entity. Nothing in this section's model
  should assume a target is always one entity, but group assessment is not designed or built here
  — an open extension, named so a future design doesn't have to discover the gap first.
- **Fallible self-assessment** (§13.2): an entity's own strength enters the gap exactly today, not
  through an estimate. `SelfCombatEstimateService` is the declared future home for over- or
  under-confident self-judgment, alongside deception and hearsay in the same "named seam, not
  built" category.

### 13.9 Determinism

Observation error **must** be a pure function of stable inputs — same world seed, same tick, same
observer, same observed entity → same estimate, always, matching this repo's existing determinism
law. No unseeded RNG call is permitted anywhere in this pipeline — none exists in
`OpponentPerceptionService.estimate()` (it is pure arithmetic on stable inputs), and
the power-gap-driven noise stays that way: `power.py` derives it from a `hashlib.sha256` key (STRAT-372). The precedent is
`hash_point_in_bounds()` (`src/worldassembly/spawn_position.py`): a deterministic point derived from
`hashlib.sha256(key.encode()).digest()`, no RNG object involved at all. This mechanism's own error
term should be derived the same way — a stable key built from `(seed, tick, observer_id,
observed_id)` hashed and mapped into the error range, never a call to `DeterministicRNG` or any
other seeded-but-stateful generator.

**Where the noise applies**: nowhere in a decision or a stored impression. The decision reads the band through the seam (§13.2), and memory changes only its confidence and uncertainty, so a witness's impression of a fight is repeatable: the same fight gives the same stored estimate and uncertainty. The noise function is a kept seam with no caller since `TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM`; this is not a law in force, and the cognition rework decides what noise a read carries.

### 13.10 What this does not yet do

No deception mechanism exists — `apparent_power()` is condition-adjusted true power today, per
§13.2, and stays an identity-with-respect-to-deception until a future ticket names a real driver.
No observation-count-based refinement exists, per §13.5 — only combat improves an estimate beyond
observation. No hearsay or group-power tier exists, per §13.8. `OpponentModel` storage now exists (`cognition.memory.combat.opponent_stats`, §13.6, salience eviction),
and `ENABLE_COMBAT_ENGAGEMENT` is `ON`. Witnessing does not yet beat passive observation (§13.7, STRAT-373).
No test yet covers §13.6's engage, withdraw, engage-again sequence.

**Source (built by `TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER`; §13.7's learning half not built):**
`src/domains/combat_engagement/power.py` (`true_power`, `apparent_power`, `gap_uncertainty`), `memory_store.py`
(`store_opponent_model`, `compute_salience`), `phase.py` (`_apply_witnessed_combat`),
`src/domains/combat_engagement/` (`perception.py` — `OpponentPerceptionService.estimate()`,
`learning.py` — `CombatLearning.learn()`, `risk_evaluator.py` — `EngagementRiskEvaluator`,
`schema.py` — `OpponentModel`/`PerceivedOpponentEstimate`/`CombatPosture`, `self_estimate.py` —
`SelfCombatEstimateService`, the declared future home for fallible self-assessment),
`docs/simulation/domains/combat_engagement_contract.md` (the existing technical contract for this
domain), `src/worldassembly/resolver.py:947`
(`hash_point_in_bounds()`, the deterministic-hash precedent), `docs/mechanics/01_entity_anatomy.md`
§1 (`Perception (PER)`), `docs/core/attributes_and_classes.md` (`INT`, the declared future
consideration-weighting driver) (`TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER`,
2026-09-13)

---

## 14. Answering a Reported Attack (step A of the town's answer)

An attack is something bodies can see or hear. They remember it as a typed report, and their own goal scoring decides whether to answer. Nothing forces an answer and no role, kind or name is compared. Numbers: `data/content/perception/danger_settings.yaml`, `defend_weight` on each entity archetype, `cries_out` on each body model.

**Report.** `MemoryModel.dangers` holds `DangerReport` records (kind, victim, place, first and last tick, sense SEEN or HEARD, source when known). `DangerReportPhase` is the one writer and runs after the tick's combat. Only a damaging hit makes a report. The victim and everyone who struck it that tick get none; a sleeping or lodged body gets none.

- **Seen:** a body within 10 of the victim or the attacker that perceives the attacker records it as the source. When several struck the victim that tick, the last hit's attacker is looked for first, then the earlier ones.
- **Heard:** otherwise, when the victim's body cries out, a body within `alarm_hear_radius_tiles` whose senses hear a `cry_noise_level` noise at that distance records the place with no source. With the shipped numbers a medium-hearing body hears at about 16 tiles. There is no occlusion: a cry carries through walls.
- A report about the same victim and attacker is refreshed; a heard one is upgraded in place when the attacker is seen. A body holds at most `danger_reports_max`; over that the oldest goes, but never the one the body acts on: the report whose place it is walking to, or, while it fights, the newest report that names the body it is fighting (the target of its step, or, when no project is open, of a task that strikes or chases).
- A landed hit either way between the holder and the source a report names sets its `last_tick` to that tick, a sleeping holder included; place, sense, source and first tick stay. So a report is forgotten `danger_report_forget_ticks` after the last known strike. A miss, a hit with another body and a report with no source renew nothing.
- **A report ends** for one named cause, counted as `danger_report_end_<cause>`: the source seen dead, the place reached with no perceived hostile source, not refreshed for `danger_report_forget_ticks`, or evicted.

**Scoring.** A report adds a `COMBAT_ENGAGE` candidate worth the fight wish (the engage motive before its life-stage factor) times `defend_weight` x closeness x relation to the victim x can-win. Every factor is in [0, 1], so for an adult a reported target never outscores a seen one; for a child or an elder, whose seen score is turned down, it may. A tie goes to the seen one. Closeness falls linearly to `defend_far_factor` at the hearing edge. Relation is same faction, trusted (a catalog row with hostility none and trust high), other (a row with hostility none and any lower trust above none), or nothing (0): hostile to the victim, no row, a row that says otherwise, or a victim no longer in the world. A report whose known attacker the body may not fight gets no answer: between people, one it is not hostile to; when either is a wild creature, one that did not attack the body's own side (below). This can only remove one (an unknown attacker is still answered), and a walk already under way ends once its report would no longer be answered. Can-win is 1.0 for an unknown source; a known source the body judges it cannot overcome (`judge_power`, section 13.2) counts `cannot_win_factor`. Limit: an attacker the holder has fought before is judged by its true base band even when the holder does not perceive it now; its hp and company are not read.

**Life stage.** The weight is also multiplied by the hearer's life-stage answer factor: a child does not answer a report. The answer reads only this factor, not the one on the engage motive. Struck itself, or with an enemy coming for it, it weighs flight and fight as before. Limit: an attacker already in view is also a seen target, and that candidate is halved for an elder (one that is side-only takes the smaller of the halved motive and the scaled one, "Defending one's own side" below). The report's answer competes with it, and where the answer scores higher the elder walks to the reported place instead of re-pointing to the attacker.

**Acting.** The step walks to the place. Seeing an attacker that its faction rates hostile re-points the same project to `DEFEAT_ENEMY` with the new score and no switch check; one that its faction is at peace with is fought through ordinary target choice. A new report is weighed on the next tick by the ordinary project switch; only when it wins does a body drop a shift, a harvest or an unrelated walk (the shift pays nothing). In target order, after self-defence, the known attacker of an ally comes first.

**Defending one's own side against a wild creature (CONFLICT-03).** A body that holds a report naming another as the attacker of a body on its own side has a reason to fight that attacker, when either of the two is a wild creature. Fights between people are the factions' matter and get no reason here. The reason is worked out from the held reports each time it is asked; nothing else is stored.

- **Own side** is a body of the same faction, or of a faction the catalogue rates free of hostility and trusted to any degree. A wild creature stands up only for its own kind within its faction, and nobody else counts a wild creature as its own side.
- **Never for this reason:** a body of the holder's own faction; for a wild creature, one of its own kind within the faction. Peace between two factions protects a victim, not an attacker.
- **The relation** is `SIDE_ATTACKER`: the reason holds, the body perceives the attacker and judges itself at least its equal, company counted (divergence 2.328). It is an attack target like a hostile or a prey, and is asked before `THREATENING` and `WARY`.
- **A tie against the reported attacker.** The strike candidates ask the same of a body facing one that could eat it, when a held report names that one as having struck the body's side, wild or not. A body whose `defend_weight` times the life-stage answer factor is 0 gets no tie: it must rank strictly above, in the relation and here. When the report ends, the old test is back. `can_overcome` is unchanged; hunting reads it.
- **Permission** follows the reason and not the relation: it holds both ways as soon as either party has the reason and perceives the other, whether or not it can win (chapter 02, Friendly-Fire Law).
- **Strength (divergence 2.327).** A body stands for its side as strongly as its archetype (guard, worker, wolf) helps. When the reason is the only one it has against the attacker (the attacker has not hit the body itself, and is neither a faction enemy nor prey), the motive of fighting it is the smaller of the engage motive and the fight wish times `defend_weight` times the life-stage answer factor (what a report's score starts from), in both the goal that picks the body and the motive of the strike bid. The rule only turns the wish down: a child has none, an elder of an archetype at 0.8 keeps its halved engage motive, an elder of an archetype at 0.1 has 0.1 of the wish. The goal takes the body it may fight with the highest motive, the nearest among equals, and offers none whose motive is 0. So an archetype at 0 (and a child) never sets out for its side at any strength (when the attacker closes in, the danger still lets it strike one it may start on), and a worker or a merchant does not set out to fight a wild creature for a neighbour. The rule concerns every pair this reason exists for, those where either of the two is a wild creature, so a wolf standing for its packmate against a person is scaled too. Self-defence, hunting, faction enemies, relation and permission are unchanged; the strike bid keeps its danger share and grudge.

**Limits of the shipped numbers** (arithmetic, not measured):

- A `defend_weight` of 0.133 or less never reaches the winner floor of 20 (0.1 peaks at 15, the motive running from 40 to 150), so workers, merchants and healers never answer a report. The same weight scales the motive against a seen attacker of their own side (above).
- A middle weight puts the scaled motive near the floor of 20, and it falls under it as stamina drops, so a chase of a side attacker can end midway.
- A wild attacker that is coming for the body itself but has not hit it yet still counts as side-only; its closeness is answered through the danger share of the strike bid.
- When the hit record, the report or the victim is gone while the engagement hold still permits the fight, the body has no side reason left, and the full motive returns until the hold ends.
- A guard answers a merchant only within about 6-7 tiles.
- No relationship row means no answer: `town_council` has none to `arcane_circle`, `dwarven_mine_clan` or `spirit_court`; `hero_guild` has none to any faction. `goblin_warband`, `bandit_company`, `orc_clan`, `moon_cult`, `dragon_cult` and `undead_remnants` have no row with hostility none and any trust toward another people, so they answer for their own faction only.
- Every entity archetype declares a `defend_weight`, and a load without one is refused. `cave_spider`, `swamp_troll` and `wild_small_plant_eater` are at 0.0: they never set out toward a report, and never set out against a seen attacker whose only offence is that it attacked their side (when it closes in, the danger still lets them strike one they may start on); struck themselves, they fight as any body does.
- A body with no `archetype_id` has weight 0 and never answers: the monsters and heroes the entity generator spawns during play (calamity, boss and territory replenishment) and the populations a compile context gives no archetype (TCK-20261119-LAIR-SPAWNED-COPIES-LOSE-THE-PARENTS-CATALOG-FACTION, TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE).

**Limits of the report itself:**

- A hit renews the report's time, not its place. An awake holder within 1 tile of the old place with the attacker out of view still ends it (`place_reached_empty`), and then it cannot bring the holder back to the fight.
- A body chooses its answer after the tick's reports are written, so a report can still be evicted on the tick it is chosen; from the next tick on it is kept while the body walks to it or fights the attacker it names. One report is kept, never two.
- A kind's way of fighting is not read yet (CONFLICT-03, "within its kind's way of fighting"): a timid animal that judges it can win fights an attacker of its own kind like any other, unless its `defend_weight` is 0.
- Fighting and leaving are not weighed against each other yet (AGENCY-07). A body given the attacker as a target fights before it avoids anything, a second animal included (not at a low `defend_weight`, where the scaled motive is under the floor); a weaker body gets no target, and neither does an equal one that never stands for its side (`defend_weight` 0). It acts as it would without the reason: it leaves an attacker that hunts it, and a guard still walks to a place it heard of, where it may stand beside the attacker without a blow.
- A report's factor still counts a tie as "cannot win" (`cannot_win_factor`), so a far defender that is only the attacker's equal may not set out.
- A victim or an attacker that is gone from the world altogether leaves its report with no relation to weigh, so the report is worth nothing until it ends. Nothing removes a body from the world today: the dead stay.

**Not in step A:** nobody flees because of a cry, no guard duty or patrol, no occlusion, no reports passed on by talking.

**Source:** `src/engine/danger_reports.py`, `src/engine/side_defence.py`, `src/engine/hostility.py`, `src/core/cognition.py` (`DangerReport`), `src/ai/goals/scorers.py` (`CombatEngageScorer`), `src/ai/goals/live_record_route.py` (`repoint_report_to_seen`).

## 15. A Territorial Body's Own Land

A body with a home, a territory drive above zero and a species size word has a land around that home. No kind or role is named: all three are data. Numbers: `data/content/living/own_land.yaml` (radius by size word, rounds, bid, leave-after time).

- **Rounds.** The goal `OWN_LAND` walks to one of the fixed points on a ring around the home, one point per period, worked out from the tick, the body's id and its home; nothing is stored or drawn. A point the body cannot stand on, or has given up on, is skipped. It bids `bid_base + bid_per_territory_drive x drive` while the body has not reached this period's point, and is weighed like any other goal: a need or a danger can outbid it, and it takes the time-of-day factor and the boredom tax. Arriving ends it (`ProjectEnd.ARRIVED`), and that point is done until the next period, on the land or off it: a body that walks off for food is not called back before then, so it may be out for up to one period (`point_period_ticks`) after its last point.
- **Feeding.** An accepted meal eaten on the land records the tick on the body.
- **Moving home.** A meal eaten off the land moves the home to that place once the land has not fed the body for the leave-after time, unless the place is in a settlement. The run records a `HOME_MOVED` event with the old and new place.

**Who has one today.** The profiles with a territory drive are the territorial predator's, the opportunistic raider's (goblins and orc brutes; a human bandit has the drive and no size word, so no land) and the warband leader's (the orc warchief). A goblin or an orc spawned during play gets a home and no drive profile, so it walks no rounds; the live spawn paths are fixed by TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE.

**Limits.** A compiled body with an archetype carries that row's drive and need profile ids, so its drive-based caution reads them; a body with no archetype (the hand-written populations) carries none and reads 0. A night animal's rounds are weak by day. Bodies born or placed with a home count their land as feeding them from that tick; a saved world from before this rule counts from tick 0. Intruders are not noticed and nobody else reads a body's land: these are rounds, not defence.

**Source:** `src/engine/own_land.py`, `src/ai/goals/own_land_scorer.py`, `src/engine/economy.py` (the meal write).

## 16. Setting Out For A Known Place (Errands)

An errand is a walk to a place a body remembers, or to a body in sight, to do one act there. It is an ordinary project with one `REACH_LOCATION` objective that names the place and the act (`errand_act`). Numbers and option rows are data: the step's numbers are the errand settings record, the bid numbers and option rows the curiosity settings record.

- **The option row.** A row names the drive that wants the act, the act, the classes of known place it can be done at, or for a walk over unseen cells looks for (building, resource_node), how long a place stays unvisited before it is worth a walk, how far the body will go, how near counts as nearby, and what a remembered danger near a place costs. The first user is the goal `CURIOSITY`, with three rows: visit a building and look at it (`look`), ask a body in sight of a building (`ask`), and search the unknown for a building (`explore`). Each row bids on its own; the highest bid wins and a tie goes to the earlier row.
- **Which place.** Only the body's known places are read. A place the body stands at is left out. A place is worth the walk when it has not been seen for `stale_ticks`, or when it is known from the start and lies beyond sight. Its cost is the distance, plus `fear_cost` when a held danger report lies within `fear_tiles` of it. The cost must be at most `reach_base + reach_per_drive x drive`. A place the body may not now take as a destination (a given-up or remembered failed approach for this purpose) is left out until that record's own review. The cheapest place wins; a tie falls to the lower place id. The errand under way keeps its place.
- **The bid.** `min(bid_cap, bid_base + bid_per_pull x drive x dullness + bid_per_bravery x (bravery - neutral_bravery))`, where `bid_per_bravery` is 0 on the visit row and dullness is the share of nearby known places of the row's classes that are not worth a walk (1.0 with none nearby). No drive, no bid. It is weighed like any other goal.
- **The act.** `look` is done once the body has stood `look_ticks` without stepping. Arriving starts no interaction with the place: the look itself harvests nothing and no door is used. During a visit to a resource node, a goal that outbids the errand may still harvest it.
- **Searching the unknown.** The errand's target is the ground, not a known place. It walks the cells of the food search (the same area, sizes and marks; the hunger step is unchanged). In the nearest search tier with an unswept cell, it takes the cell whose compass direction from the body holds the fewest unexpired marks and known places, then the nearest; a cell whose way is refused is passed over. The leg is held until its cell is swept or its way refused. While it walks, the body marks the cells it passes, so a later food search skips them. A mark, and the bid, need sight of the body's searchable food and of the classes it looks for: at night without it there is neither.
- **The ends.** Done (`ARRIVED`; for a search, a place of the row's classes that the body did not know when it set out is now known), the place no longer remembered or, for a search, no cell left or no sight to search by, as at dusk for a body that cannot see at night (`PLACE_GONE`), the search's `give_up_ticks` used up (`TIME_SPENT`, suspended ticks included), or, for a visit only, no way to walk there (`WAY_CLOSED`). `REFUSED` is defined for later acts that can be turned away. The rejection backoff ends any project, an errand too, as `REJECTED_OUT`.
- **Asking.** The errand's target is a body (`body:<id>`), at the position it was last perceived. A body can be asked while it is perceived, awake, not lodged, in no fight, the asker does not hold it as an enemy and the two understand each other (SOC-06: both have language, or both are of one kind declared to cooperate; read from the body's own cognition profile, else its species'; a body with no species or no named profile understands no one, and a named profile that does not exist is a content error). What the other holds against the asker is its own memory, so it does not steer the choice or the walk: at talking distance a body that holds the asker as an enemy tells nothing, and the ask ends refused, as when it has nothing to tell. The asker must itself be awake, not lodged and in no fight to hear an answer. The scorer asks the nearest such body whose way is not refused (a tie goes to the lower id) and reads nothing of its memory. Within `talk_tiles` the asker is told ONE place of the row's classes that the other saw itself or knew from the start, that the asker does not know and would keep under its bound: the newest sighting first, then the id. Never a place the asker knew when it set out, nor one its own errand ended as gone, while that ended record is held. Only places are told. The other body decides nothing and pays nothing. Limit: only one `ask` option row can exist and the talking distance is read from it, so asking about something else needs its own row lookup, brief and distance.
- **A told place** carries who told it and when (`KnownPlace.told`), with the teller's position, sign and sighting tick. It never overwrites a remembered place, it is worth a walk whatever its tick, and the body's own sight of the place replaces it with a seen record.
- **How an ask ends.** `ARRIVED` once a place the body did not know when it set out is known; `TIME_SPENT` after `give_up_ticks`; `REFUSED` when it stands within `talk_tiles` and the other has no place for it; `PLACE_GONE` when the other can no longer be asked. A refusal rests asking altogether for `rest_ticks`, whoever is in sight; every other resting end rests only that body. The limit: the refusal rests every ask, whatever was asked for (it could be keyed on the brief's classes when a second use asks).
- **Leaving it be.** A place (for a search: the unknown as a whole) whose errand ended done, turned away, forgotten, spent, rejected out, or in a given-up walk is not chosen again for that act for `rest_ticks`. A closed way (`WAY_CLOSED`) does not rest the place: the navigation record that closed it is its memory and has its own review time. A superseded or expired errand does not rest the place. The ended project record is the memory; an errand trimmed for capacity while still live leaves none.

**Limits.** A homed body searches only inside its leash, so it may soon be searched out. An ask gets one place, buildings only; a place only heard of is not told on, and it can be out of date. The ask row is listed before the search row, so where both can be bid a body of bravery no higher than the neutral value asks first and a braver one searches first. A body with no curiosity drive never sets out; no drive profile is given one by this rule. A visit changes nothing but what the body sees on the way.

**Events.** `search_started` when a walk over unseen cells becomes live, and `search_ended` when it stops being live, with the reason `found` (`ARRIVED`), `exhausted` (`TIME_SPENT`, `PLACE_GONE`) or `given_up` (every other end) and the typed end if it has one. Changes only; observability, no pillar scores them. When a body first remembers a place it was told of, `fact_told` (on the teller) and `fact_taken` (on the hearer) are emitted, each naming both bodies and the place.

## 17. Walking To An Agreed Task

A body that agreed to help holds the task it was told (chapter 07 section 12). The goal `agreed_task` is the walk to that task's told place: an ordinary project with one `REACH_LOCATION` objective that names the agreement and no body.

- **The bid.** `help_bid_base + help_bid_per_trust x trust`, where trust in the asker is the feeling on the card about it mapped to 0..1, else the stored trust mapped the same way; a stranger is one half. Both numbers are data: the ask settings record. It is weighed like any other goal and follows the time of day like other social errands.
- **No bid.** With no task held, a task whose time is up, the body already there, or a walk to that place the body has given up on.
- **The ends.** The project completes when the body no longer holds the task. A new told place moves the same project.

**Limits.** A need wins over the walk only when the body has a way to meet it; a hungry body with no way to any meal walks on. A meal carried in the bag is eaten without taking up a goal.

## 18. Getting Better Gear

The goal `GEAR` ("better_gear") is an errand (section 16) to a known place where one of its ways can get the body a better piece. The ways are option rows of the gear settings record; each names its act, the building kinds it goes to, the action the place's sign must show, and its bid numbers. There are two ways: **buy**, at a shop, and **mend**, at a blacksmith or with a carried repair kit (below).

- **Mending** (divergence 2.368). The way is offered when a worn piece is at durability 50 or less and what the body can pay, or a carried kit, would lift it above 50. With a kit the body mends where it stands; else it keeps coin, has coin above the kept-back reserve and knows a smith, by the same conditions as a shop. The gain is the piece's worth times its missing share, the largest among the lifted pieces; the bid is `min(40, 20 + gain)`. The errand ends `ARRIVED` when no worn piece is at 50 or less, and `REFUSED` where nothing can be paid or done; either way the place rests. A hit ends the repair, not the errand. The limits below are those of buying.

- **What counts as better.** A weapon or armour of a kind the body wears, scoring more than its `wear_min_gain` above the better of what it wears and what it carries for that slot (ch01 §2, the same score with the same reach loss).
- **Whether to set out.** The body wears things, keeps coin, has coin above the kept-back reserve, knows a shop whose holder, as last seen, serves it, that is not resting and has not refused it, and SOME catalog item both beats what it holds and costs at most that coin at its list price. This is common knowledge of prices and never of stock.
- **The bid.** `min(bid_cap, bid_base + bid_per_gain x best gain)`.
- **At the shop.** The body reads the stock: the largest gain it can carry and pay for at the price asked now (ties: price, then item id). It issues one `BUY`, which becomes one conserving `SHOP_BUY` transfer. With no pick the errand is `REFUSED`.
- **Done.** `ARRIVED` once the errand's own transaction id is among the processed ones; a task's outcome is not proof. One item per errand. Every ended errand's shop rests for `rest_ticks`.
- **Limits.** The reserve is the quests' one (`engine.coin_reserve`): a body with no more coin than that bids nothing. An item no shop stocks can draw a walk that ends refused. No memory of stock: a sold-out shop is visited again after its rest. Shops restock only by what bodies sell them.

**Events.** `gear_errand_started` when the errand becomes live and `gear_errand_ended` when it stops, with `arrived`, `died` (`DEATH`) or `given_up`, the errand's act and the typed end; on changes only. A buy's `shop_transaction` names the item and the coin paid, from the accepted purchase; `item_equipped` names what it replaced. A finished repair is one `gear_mended` event with its pieces, the coin paid and whether a kit paid.

## 19. Getting Stronger: A Lesson

The goal `STRENGTH` ("strength") is an errand (section 16) toward a way of becoming stronger. The ways are option rows of the strength settings record. The one way now is **lesson**: take a lesson from a stronger body.

- **The teacher.** A body the student perceives now that can be asked (section 16: awake, not lodged, in no fight, not hostile, the two understand each other) and stands at least one level above. No trainer role and no memory of teachers; willing means not hostile and the price paid. A level is known through speech: it is read only for these bodies. The nearest is chosen (ties: the higher level, then the id).
- **The bid.** `min(bid_cap, pull x (bid_base + bid_per_gain x (levels above - 1)))`, the pull being the largest of the drives the way's row names (now duty and aggression). It is weighed like any other goal, under the same winner floor.
- **The amount.** At most the lesson's `xp`, and so that after the rested multiplier (chapter 01 section 5) the student stays at least one point short of the teacher's level. Fixed when the lesson is planned; 0 means no lesson, no walk and no coin. A level reached through a fight's experience in the same tick is accepted.
- **The transfer.** Within `talk_tiles` the student issues one `LESSON`: one conserving transfer of `price` coin from the student to the teacher with the experience, or nothing. The student pays only from coin above the kept-back reserve. The teacher decides nothing and spends no time; any number of students may pay it.
- **One a day.** The transfer's id is `lesson:{student}:{tick // TICKS_PER_DAY}`; an id in `processed_transaction_ids` refuses a second.
- **The ends.** `ARRIVED` once a lesson id of any day from set-out to now is processed (a lesson taken since set-out, or earlier that day); `REFUSED` only within `talk_tiles` of a teacher with no lesson to take (one that holds the student as enemy refuses there); a teacher that has moved on is followed, and a student in an open fight is not refused; `PLACE_GONE` when the teacher can no longer be asked; `TIME_SPENT` after `give_up_ticks`. `ARRIVED` and `REFUSED` rest every lesson for `rest_ticks`.
- **Events.** `strength_errand_started` when the errand becomes live and `strength_errand_ended` when it stops, with `arrived` (the lesson was taken), `died` or `given_up`, the errand's act and the typed end; on changes only, unscored.
- **Limits.** No lesson until fights raise someone a level; teachers only in sight; no skills. First values, unmeasured: against the winner floor (20), a one-level teacher bids 36 for a high drive, 24 for a middling one, and a weak drive stays out.
