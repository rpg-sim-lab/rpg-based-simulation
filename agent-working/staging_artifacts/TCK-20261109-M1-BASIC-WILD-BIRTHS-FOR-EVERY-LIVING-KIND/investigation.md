---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
phase: open
artifact_type: investigation
date: 2026-11-17
tags: []
---

# Investigation: births (read at origin/main 3aafdb383)

- Old paths: `reproduction_humanoid.py` (flag ENABLE_REPRODUCTION_HUMANOID_PATH, cadence 200, radius 10 Euclid via `nearby_entities`, cooldown 400, scarcity gate, role/faction = CITIZEN/TOWN_COUNCIL always); `camp.py` natural-creature (flag ENABLE_REPRODUCTION_NATURAL_CREATURE_PATH, camp maturity >= 80 and tick % 30 == 0, parentless, `short_clock_age`, generic 50-HP tier stats, gold from tier) and nest spread (ENABLE_CAMP_NEST_SPREAD, 500-tick raid cadence). All three default OFF, so removal moves no default-flag run.
- Hunger: `BiologicalComponent.hunger` 0-100, higher hungrier; update field `BiologicalUpdate.hunger_delta`. Rates per biological tick = 0.1 x {none 0, very_low 0.3, low 0.5, medium 1.0, high 1.5}. Stage lines: hungry 70, weakened 85, starving 95 (engine/starvation.py).
- Species: 14; hunger none = undead, dragonkin, slime, spirit (no births, owner B2). Others get a profile.
- Cooldowns: `reproduction_cooldowns` is written only by the old humanoid service (and one lifecycle test), never pruned. No remove field existed on `LifecycleUpdate`.
- Time: 2400 ticks a day; CHILD ends at 3,456,000 ticks (ai/life_stage.py), so an age-0 newborn never reaches ADULT inside a run.
- t0 body provenance: archetype path (`ArchetypeEntityFactory`, stats from stat_profile via contract) versus classic compile (`worldbuilding/compiler.py`, stats from the population's resolved profile, no `archetype_id` property). Which the gate worlds use is the first pre-code check.
- The step-4 own-job runner (run_step4.sh, spy) is not on this host; `tools/rpg_measure/paired.py` and `arm_child.py` exist and are the base for the new runner.
- Not read: creature_territory (gated OFF, untouched), calamity (untouched).

## Step-1 results (2026-11-17, 3aafdb383; compile of paired.WORLDS at seed 42, no ticks run)
- Bodies: frontier_living_world 55 (goblin GUARD 4 / MONSTER 5, human GUARD 9 / SHOPKEEPER 6 / WORKER 9, small_plant_eater 6, spider 5, undead 6, wolf 5; 2 camps), urban_political 30 (human only, 3 HERO), crowded_frontier 38 (goblin 9, human 24, orc 5; 1 camp). All ADULT, age 0, hunger 0.0, none with `archetype_id`.
- Eligible kinds at t0 with >= 2 adults: human, goblin, wolf, spider, small_plant_eater (frontier); human, goblin, orc (crowded); human (urban). Undead present, no births by design.
- Roles: goblins and humans mostly civil roles (GUARD, SHOPKEEPER, WORKER); only MONSTER mothers give MONSTER newborns, others give CITIZEN (the Coming-of-Age roll never runs inside a run, newborns stay CHILD).
- Apply order and id behaviour as in plan G2; spatial query metric as in plan section 2.


## Import contract: why the resources phase imports src.world.risen (A2, owner approval #715 7013039035)

Retiring ticket: TCK-20261119-AN-ENGINE-STEP-REGISTRY-RETIRES-THE-PIPELINE-IMPORT-OF-THE-RISEN-SYSTEM. Evidence at add9f0624 plus A1 (788352598):


1. **The pipeline is static, with no hook, registry or injected step list.** `AuthoritativeApplyPipeline` (src/engine/pipeline.py:35) is a class of `@staticmethod` phases; `refine()` (pipeline.py:42-43) calls them directly and each phase lazily imports its own engine module (`_resolve_resource_transactions`, pipeline.py:545-547, imports `ResourceTransactionPhase` from `src.engine.pipeline_phases.resources`). `Kernel` calls `AuthoritativeApplyPipeline.refine(...)` (kernel.py:627) and takes no step or phase argument. Searches for hook/inject/register/Callable seams in pipeline.py, phase_graph.py and kernel.py found only the cache registry (`register_cache`, kernel.py:123/791) and the executor Protocol: neither is a phase-step seam.
2. **The kernel is built in 30 places in 23 files** (`git grep -nE "\b(Kernel|SimulationKernel)\(" -- src tools`, minus the docstring mention at tools/perf/live_map_ws_payload_measure.py:29): src/api/engine_manager.py:139; src/certification/harness.py:88,172,300; src/cli/entry.py:240; src/domains/campaigns/runner.py:103; src/engine/scenario_checkpoint.py:119; src/engine/scenario_runtime.py:424; src/lab/orchestrator.py:237,251; src/observability/mining/controller.py:250; src/observability/readiness/harness.py:105; src/observability/sweeper.py:213; src/perf/bench_harness.py:94,206; src/perf/long_run_harness.py:204,401,408; src/perf/profile_governance.py:23; tools/balance_measure.py:123; tools/calibrate_simq.py:309; tools/entity_lifecycle_score.py:116; tools/execution_census.py:133; tools/perf/_profiling_common.py:484; tools/perf/profile_engine.py:55; tools/perf/profile_sweep.py:285,353; tools/personality_audit.py:69; tools/release/generate_release_proof.py:76; tools/test_architecture/rpg_gate_run.py:62. By area: src/api 1, certification 3, cli 1, domains 1, engine 2, lab 2, observability 3, perf 6 (18 in src, 12 in tools). A seam wired from a layer above the engine must be wired at every one; a builder that misses it runs without the rise step and no error says so.
3. **Two builders sit inside the engine layer itself**: src/engine/scenario_checkpoint.py:119 (the restore path: `Kernel(profile, state, rng, flags={"no_replay": True}, run_id=...)`) and src/engine/scenario_runtime.py:424. They cannot import a higher layer to wire the seam, so a composition done above the engine cannot reach them.
4. **RisenService cannot move down into src/engine.** src/world/risen.py needs `EntityGenerator`/`NoFreeSpawnTileError` (src.systems.world_systems.generator, risen.py:18; `EntityGenerator.for_state`, `claim_tiles_of`, `free_spawn_position`, `get_next_id`, risen.py:48-65), the simulation-systems layer, above the engine in the Registry layer order; plus src.world.corpse_goods and the world events. A1 already moved the only piece that reads engine/foundation alone (`rise_triggers_phase`).
5. **Existing engine -> world code works only through baseline rows** (for example `src.engine.world_dynamics -> src.world.births`, baseline line 106), not through a seam.
