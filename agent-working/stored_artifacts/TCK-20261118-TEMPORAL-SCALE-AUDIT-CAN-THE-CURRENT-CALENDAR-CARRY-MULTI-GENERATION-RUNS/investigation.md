---
status: active
layer: simulation
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS
date: 2026-12-25
tags: []
---

Scope: values that decide how long a generation takes or that break when it gets shorter. Not covered (named rest): prices, radii and other non-time tuning values. Source read only.

# Tick inventory: what sets the length of a generation (main b94a7cf0b)

Calendar (src/core/calendar.py:10-13): 2,400 ticks = 1 day (100 = 1 h, 36 s per tick); 120 days = 1 year = 288,000 ticks.
Method: source read only; nothing executed. "inferred" = not read directly. R = realism-tuned (follows the fiction), W = window-fitted (chosen so it happens inside a run, or tuned on run data), U = unclear.
Paths are relative to the tree. "tick" = world tick.

## Ageing and life stages
| name | file:line | value (ticks) | meaning | R/W | clock |
|---|---|---|---|---|---|
| max_age_ticks (all species) | src/core/state.py:173 | 20,160,000 | 70 y = 8,400 days | R (TCK-20260904-TEMPORAL-FANTASY-YEAR-AGING-MIGRATION; confirmed by user in ticket) | age_ticks >= max (lifecycle.py:327) |
| age increment | src/engine/apply.py:151,165 | +1 per lifecycle-due tick | 1 tick of age per tick at cadence 1 | n/a | per application, not derived from birth_tick; cadence.lifecycle=1 (cadence.py:20); no policy overrides it (policy.py:85-140) |
| CHILD -> ADULT | src/ai/life_stage.py:53 (literal); cohort.py:19 | 3,456,000 | 12 y = 1,440 days | R (same ticket) | age_ticks, forward-only (lifecycle.py:294) |
| ADULT -> ELDER | src/ai/life_stage.py:55; cohort.py:20 | 17,280,000 | 60 y = 7,200 days | R | age_ticks |
| elder attribute change | cohort.py compute_elder_attribute_update; lifecycle.py:301 | at 60 y | STR/AGI -30%, VIT/END -50%, WIS/CHA +30% | R | once, on the transition |
| "young" exploration boost | src/systems/world_systems/routine.py:104 | age < 0.2 x max = 4,032,000 | 14 y (does not match the 12 y adult line) | U | age_ticks |
| life-stage goal multipliers | src/ai/life_stage.py:16-40; score_modifiers.py:41 | no duration | follows stage | n/a | stage |
| coming-of-age job draw | lifecycle.py:311-319 | at 12 y | first job for a born CHILD | R (follows the 12 y line) | CHILD->ADULT transition |
| species rhythm | data/content/living/species.yaml:12-13; core/activity.py | peak hour, twilight 150 (activity_settings.yaml:13) | time of day only | R | time_of_day(world_time) |

No per-species lifespan, maturity age or stage threshold exists: nothing in data/ sets age_ticks, max_age_ticks or life_stage (grep of data/ returned nothing).

## Pairing, gestation, births (data/content/living/reproduction_profiles.yaml; src/world/births.py)
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| births check | cadence.py:36; content/schema.py:98 | 30 | 18 min; 80 checks/day | U | tick % 30 (world_dynamics.py:315) |
| gestation human/elf/dwarf/orc/troll/lizardfolk (humanoid_births) | yaml:16 | 2,400 | 1 day | **W**: header says "COMPRESSED but the order kept (owner, 2026-11-18)"; real ~672,000 waits for the calendar ticket | pregnancy.due_tick <= tick (births.py:114,180) |
| gestation wolf/spider | yaml:28 | 1,200 | 12 h | W (same) | due_tick |
| gestation goblin | yaml:39 | 900 | 9 h | W | due_tick |
| gestation small_plant_eater | yaml:50 | 600 | 6 h | W | due_tick |
| min birth interval, humanoid & carnivore | yaml:15,27 | 12,000 | 5 days | **W**: "a pair breeds at most once inside a 5000-tick run" | lifecycle.reproduction_cooldowns expiry vs tick (births.py:127,183,225) |
| min birth interval, goblin & plant eater | yaml:38,49 | 7,200 | 3 days | W | same |
| birth chance per check | yaml:14,26,37,48 | 0.005 / 0.004 / 0.008 / 0.008 | mean wait 200 / 250 / 125 / 125 checks = 2.5 / 3.1 / 1.6 / 1.6 days | W/U: "fixed before data", "provisional" | keyed draw per check |
| litter sizes | yaml:17,29,40,51 | counts | 1-2; 4-7; 1-3; 2-4 | U (provisional; not time, but sets replacement rate) | at conception |
| fed_line / birth_hunger_cost | yaml:19-20 | hunger 30 / +25 | ~6 h after a full meal (person) | R | hunger level |
| mate gate (people) | yaml:21-22; world/mate_gate.py | marriage ACCEPTED or both sentiments >= 0.8 | no courtship duration; time = how fast sentiment grows | R | bonds |
| sentiment per contract outcome | systems/social_systems/contracts.py:210-214 | +0.2 / -0.2 / -1.0 | ~4 successes each way to friend (inferred; other bond writers in social_systems/appraisal.py:206,418,499 not read) | U | per event |
| PROPOSE_MARRIAGE | engine/domain/action_router.py:98; core_actions.py:466 | - | no producer of this action found in src/ (grep), so the marriage half of the gate is unused (inferred) | - | - |
| mate age | births.py:105 | ADULT only; no upper age | ELDER cannot conceive or be a mate; CHILD cannot | R | life_stage |
| newborn | entities/archetype_factory.py:234 | CHILD, age 0 | adult after 12 y | R | age_ticks |
| rise (undead, not a birth) | cadence.py:37; risen_profiles.yaml; risen.py:39-67 | 30; p=0.002 | 500-check mean; corpse lasts 100 | U | tick % 30 |
| corpse lifetime | engine/apply_plan.py:111 | 100 | 1 h | U | corpse.decay_tick |

## Hunger and eating
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| base hunger rate | engine/biological_needs.py:32,36 | 0.1/tick x level (none 0, very_low .3, low .5, medium 1, high 1.5) | - | R | cadence.biological=1 (apply.py:156-159) |
| person (low) | need_profiles.yaml (humanoid_survival) | 0.05/tick | 120/day; starving line at 1,900 = 19 h | R ("Decision 33"; three meals a day) | per tick |
| carnivore (very_low) | need_profiles.yaml | 0.03/tick | 72/day; starving at ~3,170 = 1.3 d | R (inferred same ruling) | per tick |
| goblin, plant eater (medium) | need_profiles.yaml | 0.1/tick | 240/day; starving at 950 = 9.5 h | R/U | per tick |
| weakened / starving lines | core/need_lines.py:6-7 | 85 / 95 | levels | R | hunger |
| starvation death | engine/starvation.py:26 | 6,000 | 2.5 days from starving line, full HP | R (SURV-02, decision 36) | 1 HP every round(6000/max_hp) ticks, on tick//lifecycle cadence + id |
| inn meal relief | engine/service_prices.py:9 | 60 hunger | half a person-day | R (decision 73) | per meal |
| night hunger search line, widen onset | perception_settings.yaml:68-71 | 57/10/95 | levels | U (planner defaults) | hunger |
| work shift (earns a meal) | engine/work_shift.py:36 | 200 | 2 h | R (decision 33, docstring) | held task start tick |
| interrupt hunger re-check | interruption_settings.yaml:16 | 10 | 6 min | U | cadence |

## Sleep and rest
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| sleep debt rate (medium) | biological_needs.py:33 | +0.05/tick awake | collapse from 0 at 1,960 = 19.6 h | R | per tick (apply.py:159) |
| sleep recovery | engine/sleep_debt.py:35 | x2 (-0.1/tick) | 98 -> 5 in ~930 = 9.3 h | R (decision 41) | per tick |
| weakened / collapse / wake | sleep_debt.py:33-34; activity_settings.yaml:14 | 80 / 98 / 5 | levels | R | debt |
| night | core/calendar.py:17-18 | 1800-600 | half of each day | R | time_of_day(world_time) |
| REST / SLEEP rest_pressure | engine/domain/core_actions.py:119,133 | -10 / -30 per action | - | U | per action |
| emotion forced recovery | domains/emotion/recovery_service.py:29 | 30 | 18 min | U | recovery_until_tick |
| well-rested XP x1.5 | engine/evolution.py:47-48 | until well_rested_until | no writer of well_rested_until_set found: never active (inferred) | - | tick |

## Healing and harm
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| natural healing awake / resting | engine/natural_healing.py:25-26 | 9,600 / 4,800 | 4 / 2 days to full | R ("named placeholders", decision 42) | (tick//lifecycle + id) % period |
| bed service | engine/lodging.py:159 | +5 HP per hold | per stay | U | per action |
| hazard region | data/content/world/hazard_settings.yaml:5 | 1,200 | 12 h to lose max_hp at level 1.0 | R/U | per tick |

## Population top-up, respawn, regrowth
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| monster/camp top-up and raids | world/camp.py:22; world/raid.py:14-30; mechanics 05 line 432 | removed | only births and risings add bodies | - | - |
| camp maturity | world/camp.py:16-17 | +0.05 (x1.5 trauma, +1 directive) per world_dynamics run | run every 50, so 1 point per 1,000 ticks; spawns nothing | U | tick % world_dynamics |
| creature territory spawn (flag OFF) | world/creature_territory.py:23-28; world_dynamics.py:299 | threshold 100 at 0.03-0.04 per run | ~2,500-3,300 runs x 50 = 52-69 days (inferred) | U | world_dynamics runs |
| world boss / calamity (boss flag OFF) | world/calamity.py:19-22 | maturity +1/1,000; min gap 2,000; forced 5,000 | 10 h / 20 h / 2.1 days | U | tick % N, last_calamity_tick |
| demographic cohort cycle | domains/demographics/cohort.py:51-52,346 | every 200; births .02, deaths .01 per cycle | 12 cycles/day; 24%/12% of a cohort per day; int(count*0.01) = 0 below count 100. No young->adult->elder movement found (inferred) | W/U (spec tuned to 200-tick ecology) | tick % 200 inside world_dynamics |
| cohort migration | cohort.py:281 | 30% per 200 when scarcity > 0.7 | - | U | same |
| ecology regrowth | world/ecology.py:17 | 200 | 2 h | U | tick % 200 |
| grazing bare wait / regen | data/content/world/resources.yaml:152-181 | 4,800/2,400/1,200; 1/2/3 per check | 2 / 1 / 0.5 days | R-ish (decision 33 "moderate bands, not measured") | node.cooldown_remaining countdown |
| other node respawn | core/state.py:1044 | default 100 (compiler overrides for regrow kinds, compiler.py:219-223) | 1 h | U | cooldown countdown (world_dynamics.py:54-68, every tick) |

## Skill, XP, level
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| XP curve | progression_settings.yaml:28-30; progression/leveling.py:29 | int(100 x level^1.5), cap 100 (evolution.py:61) | XP, no time term | U/W | per event |
| fight XP / kill bonus / caps | progression_settings.yaml:31-35 | 40 / 8 / 3 opponents / 1.5 | per fight; levelling rate = fight rate | **W** (tuned on gate worlds, TCK-20261203, TCK-20261204) | per fight |
| fight quiet gap | progression_settings.yaml:32 | 40 | 24 min | **W** (chosen from I0 tabulation) | tick - last_blow_tick |
| skill cooldowns | core/skills.py:34-55; engine/legality.py:363 | 3 / 4 / 5 | minutes | U | identity.cooldowns (comment: ready tick) |
No time-based training/skill-proficiency growth was found (inferred from grep; not an exhaustive read).

## Cadences, windows, cooldowns those systems run near (affect behaviour rates, not age)
| name | file:line | value | meaning | R/W | clock |
|---|---|---|---|---|---|
| strategic/concern/social/faction/detour | engine/cadence.py:26-30; policy.py:85-140 | 10 (20/50/100 under load) | 6 min | U (load) | (tick+id) % N |
| world_dynamics | cadence.py:32; policy.py:85,102,119,136 | 50 (100/250/500 under load) | 30 min; scales camp/demography rates with load | U | tick % N |
| place recheck / lead search / recheck / give up | perception_settings.yaml:77,79-81 | 600/200/600/800 | 2-8 h | U | tick - last tick |
| search cell forget / stuck / night forget / stall | perception_settings.yaml:60,65,74,64 | 2,400/1,200/300/150 | 1 d / 12 h / 3 h / 1.5 h | U (forget = "one day") | tick difference |
| known place refresh | perception_settings.yaml:48 | 50 | 30 min | U | tick difference |
| danger report forget | danger_settings.yaml:19 | 300 | 3 h | U (owner) | tick - last_tick |
| lead staleness demotion | systems/strategic_systems/belief.py:51 | 50 | 30 min | U | tick - discovered_tick |
| blocker backoff / cap / quiet | core/strategic.py:350-352 | 100/800/200 | 1-8 h | U | tick |
| suspension TTL; retreat clear | core/strategic.py:574; combat_constants.py:39 | 200; 200 | 2 h | U | suspended_since / cleared_since |
| contract duration / offer expiry / cooperation cooldown | social_systems/contracts.py:94,119,110,12 | 500/100/10/15 | 5 h / 1 h | U | expiry_tick |
| faction sentiment decay | domains/faction/sentiment.py:38,40 | every 500; stale after 1,000 | 5 h / 10 h | U | tick % 500; last_interaction_tick |
| recent world events window | engine/apply.py:422 | 500 | 5 h | U | tick |
| engagement hold / closing | engagement_settings.yaml:18-19 | 21 / 10 | combat only | W/U | tick difference |

## (1) Calendar helpers vs raw literals
Via src/core/calendar.py: max_age_ticks (state.py:173), 12 y / 60 y in cohort.py:19-20, night/time-of-day (is_night, core/activity.py TICKS_PER_HOUR), observability day bucketing.
Raw literals, everything else: life_stage.py:53,55 (3456000/17280000, hand-copy of 12/60 y); routine.py:104 (0.2 x max); every reproduction_profiles.yaml value; all need rates, starvation, sleep, healing, work, perception, strategy, cohort, ecology, calamity values; api/presenters/state_presenter.py:501 (tick // 2400). fantasy_years_to_ticks() is defined (calendar.py:32) but has no caller in src/. DAYS_PER_SEASON / seasons drive nothing outside the year constant. RaidService.RAID_INTERVAL_DAYS (raid.py:9) is dead.

## (2) Assumptions that would break under faster ageing
1. life_stage.py:53,55 literals do not follow calendar.py or cohort.py; changing year length or thresholds needs both (the docstring says so).
2. Every t0 body, generated monster, boss and risen subject starts at age_ticks=0 while life_stage=ADULT (state.py:167,618; lifecycle.py:291-295; archetype_factory.py:199-203; no builder call passes age_ticks, inferred from grep). Under fast ageing: no initial age spread, so the whole founding cohort turns ELDER at the same age and dies of old age on one tick (the same max_age for all). Newborns would become elder only 60 y after birth, founders 60 y after world start.
3. Forward-only transition (life_stage.py is_forward_transition) exists precisely because founders are "ADULT, age 0". Seeding real start ages would need the stage set consistently.
4. routine.py:104 "young" = age < 20% of max: every founder reads as young until 14 y; scales with max, not with the adult line.
5. One lifespan and one set of thresholds for all species (state.py:173), while gestation and interval differ by species.
6. Ratios would invert or collapse if years shrink: the 5-day birth interval must stay shorter than the adult span, and gestation (1 day) is already much shorter than childhood (12 y = 1,440 days). Today childhood / gestation = 1,440 for a person.
7. Elder attribute change is applied once as a delta at the transition (lifecycle.py:300-305); a skipped or reseeded ELDER never gets it (inferred).
8. Coming-of-age job draw fires only on the CHILD->ADULT transition and only for bodies with a birth record (lifecycle.py:314-319; coming_of_age.py is_excluded_no_birth_record).
9. Children have the same hunger/sleep rates, healing and starvation as adults (biological_needs.py reads species only); no dependency or feeding by parents was found (inferred). A faster childhood does not change this, but survival per generation rests on it.
10. XP and levels are per fight, so a shorter life means proportionally lower levels; blocker/memory windows are fixed in ticks and do not scale.
11. Docs drift: docs/mechanics/05_world_evolution.md:301-305 and 412-417 still give 3000/7000-tick thresholds and a 2970-tick camp maturation seed (the latter path is retired, line 432). Code is 12 y / 60 y.
12. Age is a counter, not birth_tick arithmetic (apply.py:165): raising cadence.lifecycle would slow ageing, and also changes starvation/healing indexing. Faster ageing via an age_delta > 1 would skip no threshold (all comparisons are < or >=).

## (3) Are births, growing up and old-age death wired and on?
- Births: yes, on, no flag. pipeline.py:359 runs world_dynamics (no feature flag; phase_graph.py:55 must_run_every_tick) -> world_dynamics.py:315-318 BirthService.process_births every 30 ticks. Gated only by content (species with a reproduction_profile), fed, interval, ADULT, mate in range, gate.
- Growing up: yes, on, no flag. pipeline.py:429 lifecycle phase -> LifecycleSystem.resolve_lifecycle (lifecycle.py:294-320). Unreachable in practice: 3,456,000 ticks vs runs of thousands of ticks. So no born body ever becomes an adult or breeds in a current run (inferred from the numbers).
- Old-age death: yes, on, no flag. lifecycle.py:327-329 (OLD_AGE). Unreachable at 20,160,000 ticks.
- Ageing: yes, apply.py:151-200 for passive application (normal tick path; inferred that passive=True there; apply.py:634 is the passive=False exception).
- Elder effects: wired, unreachable.
- Cohort demography: on (world_dynamics.py:265), abstract counts only.
- OFF by default: ENABLE_CREATURE_TERRITORY_LIFECYCLE, ENABLE_REPRODUCTION_MAGICAL_DEMONIC_PATH, ENABLE_WORLD_BOSS_SPAWN (domains/optimization/feature_flags.py:18,133,160).

## Not covered
Prices, wages, gold, tax; radii and distances (mate_radius, walk reach); combat damage/multipliers and per-attack timing (readiness, movement, pursuit, wayround); trauma, threat, hazard-growth and territory magnitudes; decision utility weights; campaign-mode social-memory decay (per episode, social_memory.py:397); observability, certification, performance, API and tool timers; quest and guild deadlines and chest cooldowns (not searched in depth).
