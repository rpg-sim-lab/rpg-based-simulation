---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
date: 2026-12-25
tags: []
---

# Plan: recover rests and ends (shape agreed by rpg-planner-ubuntu)

Refreshed 2026-12-27 against pull request 1448 (5b311383b): the section "Refresh" at the end wins over the text above it.

Ruling: the ticket's Implementation Notes. Order: after PR 1394, the partner PR, and the injured-state PR that adds `data/content/combat/body_states.yaml`.

## The act
1. New held task action `REST_AWAKE` (named for the act; the end lines belong to the recover policy, not the action). Not a sleep action: `is_asleep`, sleep debt and sleep measures are untouched. No new stored field.
2. It uses a bed through the existing `REST` service (same price, admission, claim): paid once, 5 HP once. A refused or lost bed ends the project as way closed, as fatigue does.
3. Emitted at the inn on arrival, and on the body's own tile when no present threat is there. A body already holding it keeps its task: no second claim or charge. A walking step ends it.
4. While held: natural healing at the resting rate and stamina at the resting rate. Sleepers' rates are unchanged.

## Waking and ending
5. The scheduler wakes a holder when a need is pressing (need cadence, staggered by id) or a threat is engaged or closing. A landed blow wakes it on the next tick by the existing `hit_wakes`. The rest then ends only if the ordinary goal comparison picks something else.
6. Lines: start below the injured row's `enter` (0.70) or the lower stamina line; end at or above the injured row's `leave` (0.80) and the upper stamina line. Stamina lines proposed 0.50 and 0.90 (rpg-designer).
7. Winner floor: while recover is chosen (current recover project) and the end lines are not reached, the bid is max(deficit bid, the winner floor 20). Without this the bid is 24 at 70% health and 19.2 at 76%, under the floor. A body that starts at 65% ends at 80%, not 75%. Sleep gets the same effect only partly (it proposes itself while chosen), so this is stated for recover, not copied from sleep.
8. The project completes on the tick the end lines are reached, in the action phase as a rested sleep completes fatigue, and the held act ends with it. The strategic pass completes it too.

## Why not HOLD
A successful HOLD ends its task the same tick, the lodger stay rule would put the body out of bed, and HOLD mode (a guard, an ambusher, a collapse) changes how others pass it. "I rest to heal" would have no typed home. REST with an awake flag would be read as sleep by every REST reader.

## Seam list (added or changed, called from outside its module)
- `core/lodging_rules.py`: `REST_AWAKE: str`, `BED_ACTIONS = frozenset({"REST", REST_AWAKE})`, `def is_resting_awake(task: Any) -> bool`. `keeps_lodging` includes `REST_AWAKE`; `SLEEP_ACTIONS` unchanged.
- `engine/recovery.py` (new): `def recovery_starts(entity: EntityState) -> bool`, `def is_recovered(entity: EntityState) -> bool`, `def recovered_rest_ends(update: EntityUpdate, entity: EntityState, action: str, tick: int) -> EntityUpdate`.
- `content/body_states.py` (from the injured-state PR): `def recovered_health_share() -> float`, reading `injured.leave`, beside `wounded_health_share()`.
- `content/recover_settings.py` (new) with its data file: `def recover_settings() -> RecoverSettings` (`stamina_start: float`, `stamina_end: float`).
- `core/lodging_rules.py`: `def active_recover_project(projects: Mapping[str, ProjectState], current_id: Optional[str]) -> Optional[ProjectState]`, `def projects_after(strategic: Any, staged: Any) -> Tuple[Mapping[str, ProjectState], Optional[str]]`.
- `engine/lodging.py`: `def uses_a_bed(project: Any) -> bool` (fatigue or recover).
- No signature changes to `with_service`, `building_arrival_update` or the scorer protocol.

## Readers that must learn the action (checked at e5c4f534a)
`pipeline_phases/actions.py` (ends-on-success, the survival bypass list, NO_BED_FREE ending), `domain/action_router.py`, `domain/core_actions.py`, `building_services.py` (bed lookup, refusal, the once-only guard), `building_arrival.py` (recover branch and its held guard), `tactical_objective.py` (a step ends it), `apply.py` (both rates), `scheduler.py` (wake). Before code: one search for every other comparison with "REST" or "SLEEP".

## Old saves
A running recover project ends by the new lines. No migration.

## PR body
- Today a body recovers up to 90%; after this it stops at 80% and natural healing does the rest (the ruling).
- Watch: wrong if bodies stand at an inn without healing, or hurt bodies starve while they rest.
- The adventure route gets the destination rule only (the goal's rule: an inn within bed reach and payable, else its own tile, none beside a present threat). Its resting is a follow-up ticket filed in the same PR.

## Files (about 16)
scorers, adventure_scorer, building_arrival, building_services, tactical_objective, tactical, scheduler, pipeline_phases/actions, domain/action_router, domain/core_actions, apply, core/lodging_rules, lodging, strategic intelligence, engine/recovery, content/body_states, content/recover_settings and its data file.

## Conditions from the design-fit reply (FIT)
- `recovered_rest_ends` acts only when the current project is recover.
- The winner floor is read from `TIER5_WINNER_UTILITY_FLOOR`, not copied.

## Refresh, 2026-12-27 (read at 5b311383b, nothing run)
The order is met: 1394, the body states data and the known-bed change are on main. Code starts from the main that holds pull request 1448.

Changed:
1. **Where it rests.** The goal already names a bed, `rest_here` or `rest_spot` (`rest_tile_for`). `REST_AWAKE` starts on the body's own tile only where `may_rest_at` is true. No second test, and nothing new in `rest_tile.py` or `resting_in_place.py`.
2. **At the inn.** `_bed_arrival` gives a recover project an idle update today. It becomes the same path as fatigue with the other action: the "served rest stands" guard, the way-closed end and the claim are shared, not copied. The inn service is looked up as "REST" for both actions, through one small mapping from the held action to its service.
3. **The bid once started** (the ticket's condition, stated wrongly as 20 in point 7): while recover is the current project, the bid is at least 24 while health is below `leave`, else at least 20 while stamina is below its end line. 24 is computed from the start line (`1 - enter`, times the health weight), 20 is `TIER5_WINNER_UTILITY_FLOOR`; neither is a copied number. Nothing is stored.
4. **Stamina alone never leads to a bed.** The bed is a way when health is below `enter`, or when the current recover project already goes to or lodges at that bed. Otherwise the body rests on the tile `rest_tile_for` gives.
5. **Start.** With no recover project the goal bids only below `enter` or below the stamina start line (0.50). Today's 0.9 lines go.
6. **Completion** beside the fatigue end in the actions phase (`_rested_sleep_ends_fatigue`) and in `_purpose_is_met` of the strategic pass. Both ask one function, `is_recovered`. The systems layer already reads `is_rested_enough` from content, so `is_recovered` lives in content too and takes the two shares; no upward import.
7. **The adventure recovery route is out.** Pull request 1448 already gave it the destination rule. It stops within one step of its spot and does not rest (a known limit in divergence 2.319): not the same rule, so a follow-up ticket is filed in this PR and no line of the route changes.

Readers of the held action at 5b311383b, each decided:
- Learn `REST_AWAKE`: `core/lodging_rules.keeps_lodging`; `pipeline_phases/actions.py` (survival list, held end reasons, `_survival_action_ends`); `domain/action_router.py`; `domain/core_actions.py`; `building_services.with_service`; `building_arrival._bed_arrival`; `tactical_objective.py` (a walking step ends it); `apply.py` (heal rate, and stamina rate beside HOLD); `scheduler._is_need_woken`.
- Stay as they are, on purpose, because the body is awake: `is_asleep` and all its readers (sleep debt, danger reports, hit and stimulus wakes, sleep ledger), `rest_tile_for`, `stays_where_it_sleeps`, `_collapse_hold_ends`.

Not touched: the level-up refill; `live_record_route.py` (its re-pointing already covers recover). Pull requests 1443 and 1449 do not change the recover goal.

Divergence 2.320, entered after 2.302. Chapter 04 (the goal, its lines, the act) and chapter 01 (awake resting heals at the resting rate) are updated in the same PR.

Added tests: a hurt body with coin gets its bed and heals there; a body on a tile where `may_rest_at` is false never starts the act; health 0.75 with stamina 0.45 beside an inn pays nothing; a level-up is unchanged.

Two worker steps, one PR: (1) the act, its rates, bed, wake and stay rules, with unit tests; (2) the goal's lines and bid, the end, the real-kernel scenes for two kinds with the control, docs, the follow-up ticket, close.

### Added after rpg-planner's read (2026-12-27, no objection)
8. **One stay, one price.** Awake rest builds sleep debt, so a long recovery ends with the sleep goal winning while the body lodges; the reverse happens too. The body keeps its bed and does not pay again. No new stored field: a body whose `navigation.lodged_in` is this building already holds the bed it paid for. Today it would pay again: `lodging._granted` adds the bed service for a holder as well, and the payment test refuses a holder with no coin.
   - The change: one small predicate beside `bed_free` ("already lodges here"), asked by the payment test of a REST and by `_granted`. A holder gets no second charge and no second 5 HP or readiness.
   - Seen by others: a guest that wakes, eats at the inn and sleeps again in the same stay no longer pays twice either. Said in divergence 2.320 and the PR body.
9. **Two helpers know only fatigue** and must know recover: `lodging.way_closed_end` (a refused bed ends the project) and `lodging.resolve_arrival` (a granted bed resolves the walk).
10. **A starving body gets up.** Such a body does not heal, so the bid of 24 stays; hunger must win. One scene or unit row: hunger passes the starving line while the body rests awake, and it gets up to eat.
11. **Watch line, more:** a body at 20% health needs about 2,900 ticks in one bed to reach 80%. Watch: the share of bed time held by awake recoverers, and refused rests per run (6,938 in batch 52007441323). Wrong if: tired bodies with coin are refused while recoverers hold most beds. No limit in code for it.
12. **An interrupted recovery goes on** (rpg-planner 2026-12-27, same rule as the approved end line of a begun plan). Hunger or sleep takes most long recoveries off their goal; between the start and the end line the body then never bid again. While the recover record is live and SUSPENDED it keeps its end line, with the same floor and formula as a current one and no bonus for resuming; the ordinary comparison decides. Once the record expires or ends, the start line holds again; recover has no longer expiry than other goals. Resuming takes the ordinary route: a bed taken meanwhile is a refused way, and a body that left a paid bed pays again (a new stay). Rows: interrupted at 74% bids, never started at 74% does not, expired at 74% does not. Scene with two kinds, with the number of switches between eating and recovering.
13. **A rest whose goal is gone ends on the next tick.** When another goal replaces recover, the scheduler lets the holder decide on the next tick instead of at the next need cadence, so a sleeper-to-be keeps its bed without a second charge. It fires only at that replacement, never while the recover project is current and active.

Added tests: recover to sleep and sleep to recover in one bed, for a body with coin left and for one with none: same bed, one charge; the starving row of point 10.

### No rest on land that harms the body (rpg-planner's ruling, 2026-12-27)
**Found.** `rest_tile_for` offers the body's own tile first and never asks what the land does to it; the search accepts land as bad as the present one. On main (seeds 42 and 43 to t1430) all 11 hazard deaths had recover as goal, 10 of them resting on their own harmful tile. This branch alone does not repair it.

**Counted** on this branch at 8fec89741, `frontier_living_world`, seeds 42 to 47, 3000 ticks, 1,785 scorings of recover for a hurt body:

| what recover got | passes |
|---|---|
| a harmless tile | 727 |
| a bed | 106 |
| a tile on harmful land | 411 (23%) |
| nothing | 541 (30%) |

- The 411 would get: a harmless tile within the 12-tile search 297; a known harmless building that is open to it 71; only its home 32; nothing 11. Whether a way leads there was not tested.
- The 541 with nothing are not answered by this section: in every one of them a present threat was in view, and nobody lies down beside a threat. 188 of them stood on harmful land. They stay as they are; flight and fight are the ways out.

14. **One rule for "this land harms this body".** The rate inside `EnvironmentService.calculate_hazard_drain` (level, calamity, MIASMA, endurance of the faction) becomes one function there, `hazard_rate(region, entity) -> float`, which the drain itself uses. A tile harms the body when the rate of its region is above 0. No kind and no role in the test.
15. **`rest_tile_for`, for recover and sleep:** own tile, walked-to tile and searched tile must each be harmless ("no worse than here" goes). The door clearance is given up as today, the harmless rule never.
16. **Then a place it knows:** the nearest harmless place among the buildings it remembers and its home, open to it (`way_in_range`, `destination_open`). Nothing is read from the true map about places it does not know, and the 12 tiles stay. On the way, the first scoring on harmless land names a tile there. With no such place the goal is not offered.
17. **The act** asks the same: `may_rest_at` is false on a harmful tile, so no rest starts there. A body asleep or lodged keeps its place.
18. **Cost:** asked when the goals are scored, as today; nothing per tick. The harmless test comes before the dearer tests of a tile, once per region of a search.
19. **Bed goal unchanged.** No town has a standing hazard (ENV-08), so `known_bed` asks nothing new.
20. The adventure recovery route asks the same function and gets the same places; it still does not rest there (its own ticket).

Tests: unit rows for own, walked and searched tile, for a known place, for none, for a body that endures the hazard, and for a sleeper that stays. Scene, two kinds hurt on the same land: the one the land harms walks out and heals, the one that endures it rests where it stands; control: the same land with no hazard. Bible chapter 04 and divergence 2.320 get the rule.

**Seen, not repaired here:** 2 of 42 hazard deaths were of sleeping bodies; 1,335 of 154,626 ticks asleep were on harmful land. Bodies that stay on such land with another goal: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT.

### Answers to the design-fit review of points 14 to 20, and rpg-planner's OK (2026-12-27). These win over the points above
Verdict FIT: the new function names the land and the body, not the rest, so a later reader (the ticket for leaving harmful land, the ticket for a tolerance per body) uses it as it is. Its text is in design_fit_review.md. rpg-planner: code may follow; home counts as a known place; `may_rest_at` is false on harmful land; the bodies with a threat in view stay as they are.

21. **Home of the function.** `src/content_semantics/land_hazard.py` (new), below both the engine and the world, so no import rule is loosened and the baseline is not touched. It holds `hazard_rate(region, entity) -> float`, health points per tick, 0.0 for a body that endures the hazard, and `hazard_full_health_ticks`, moved with it. The drain in `src/world/environment.py` calls it with the float order unchanged: one row shows the same drain tick by tick for a harmed body, an enduring one, a calamity and MIASMA.
22. **Known place:** the nearest by distance among home and the remembered buildings, not held by a hostile faction by the sign the body remembers (the reading `serves.py` already has, made public, not copied). Limit, said in 2.320: whether the remembered land harms is read from the region as it is today, because a place record stores no hazard.
23. **Nobody rests on a building tile,** so the walk to a known building must be given a real tile once the body stands on harmless land. A row each for recover and for sleep: target the building, cross the border, target a free harmless tile, rest there. The adventure recovery route keeps its first position; said in the docs.
24. **Cost, corrects point 18.** `may_rest_at` is also asked in the tactical decision, not only when goals are scored. The harm test is one region lookup and comes last, after the set tests; the answer per region is kept for the length of one search. Nothing is stored in state.
25. `test_draining_ground_of_its_own_stops_nothing` states the old rule. It becomes: a harmed body is sent off such ground, an enduring one stays.
26. **Results to report** (six worlds, 3000 ticks, before and after): hazard deaths; collapses; bodies that lose their place for sleep, and how many of them have a range that lies wholly in harmful land. More collapses is disclosed, not tuned. A body that can never sleep is a finding to rpg-planner.
27. **SimQ line:** these deaths are already scored by their cause HAZARD; this section needs no new event.

Order of landing: after 2.322 and after the ticket in which a goal names its record.

## Deviations

- A rest whose goal is gone is let go of at once: when the woken holder's decision starts no act, and no ACTIVE recover project is current after that tick's strategic pass, the body gets an idle task (`lodging.let_go_of_dropped_rests`, run on the strategic pass's update). Point 13 only said it decides on the next tick. A lodger whose current project is now sleep keeps its bed.
- The bid weights are held as data, and awake rests are recorded in their own ledger (`observability/awake_rest_ledger.py`). The file and seam lists above name neither.
- Point 16, narrowed: the known-place fallback is given only to a body whose own tile's land harms it. On harmless land "no tile" stays "no goal", as before this section; without this, two search-bound tests would send a body to the inn tile beside it, where it cannot rest. Accepted by rpg-planner (2026-12-27).
- Point 8, corrected with rpg-planner (2026-12-27): a meal at the inn ends the stay, as on main (2.155: nobody waits awake indoors), and the next bed is paid again. One price holds when the guest goes straight from rest to sleep or back. The texts said otherwise; no code changed.
- Added after the finished-diff review: a holder is woken when its own goal names another place than the one it lies on (`lodging_rules.awake_rest_is_where_its_goal_is`). Point 5 named only needs, threats and blows, so a body whose land turned harmful, or that could pay for a bed by then, lay there with its goal elsewhere.
- Point 26: the six worlds are not run before the merge (rpg-planner, #1093 8024911069); the daily batch reads them.
- The "served rest stands" guard of `building_arrival._bed_arrival` also holds at a building that declares no beds (`lodging.lodges`). Its guest never lodges, so a held rest was served and charged again on each decision. A body put out of a building with beds still makes a new claim.
