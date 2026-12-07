---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES
phase: done
date: 2026-12-06
tags: []
---

# TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES

## Title
Subjects remember the places they perceive as typed known places (M1 item 4, slice S1: the writer only)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
A child of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY. Dispatched by rpg-planner (#1045 7460282303) under owner R3 (#1045 7451903965). S1 writes what a subject perceives
and remembers of the buildings, resource nodes and carcasses around it, as typed `KnownPlace` records in `SpatialMemory.known_places`, plus starting knowledge and the newborn's home. No
reader moves: nothing reads known_places in S1 except tests and inspection (the readers are S2a, S2b and S3).

## Scope
- Places are perceivable (spec 1): buildings, nodes and carcasses through the sense gate, on the subject's place-perception cadence, plus arrival every tick; visibility per place kind is data.
- Typed memory (spec 2): `KnownPlace(place_id, place_kind, position, last_seen_tick, seen_state)`, bounded per place_kind to K (data), replaced on re-sight, always on.
- `seen_state` = the sign at the door (spec 6), observable only.
- Starting knowledge (spec 5), as the designer ruled it (below); the newborn's home and leash (designer ruling 5c5f5476 (2)).
- Docs and parity for KNOW-05, the Bible chapter 04 and the strategic_cognition ledger; the checkpoint restore row.

## Out of Scope
- Readers (S2a food, S2b money and town, arrival rechecks, F1/F2), S3 (told leads, the starvation record, the a == b pin), dispersal of young, any optimisation (owner 11-30).

## Acceptance Criteria
1. P1: a twin state hash with known_places masked equals main 27ebb86b8 on the 3 gate worlds x seed 42, except the pre-registered newborn set (home_base of entities born after t0) on the world with births; positions and actions equal tick by tick.
2. P2 (F4): known_places never over K for any kind.
3. P3: starting-knowledge counts per kind at t0 (compiler path only), split by region type; newborn counts separately.
4. P4: the tick cost of the always-on place perception, reported as S2's perf baseline (a number, not a budget).
5. Newborn home: mother homed -> the mother's home with the birth set off-home; mother unhomed -> the birth tile; non-homed kind -> None; the leash is inherited.
6. No RNG draw and no entry into any set another reader walks (a static allowlist test).

## Related Tickets
TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent).

## Related Docs
docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (item 4); docs/world_rules/knowledge-agency/knowledge-information.md (KNOW-05); docs/mechanics/04_strategic_cognition.md; docs/parity_ledger/strategic_cognition.yaml;
.claude/handover/drafts/rpg-designer-item4-slicing-and-newborn-home-ruling.md (sha256 5c5f5476...0814).

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES/ (plan.md, investigation.md, test_plan.md; written at close).

## Related Code Areas
src/core/cognition.py; src/engine/known_places.py; src/engine/pipeline.py; src/engine/access_audit/declarations.py; src/engine/checkpoint_fields.py; src/entities/archetype_factory.py; src/content/home_range.py;
src/world/births.py; src/worldbuilding/compiler.py; src/content/perception_settings.py; src/content/schema.py; data/content/perception/perception_settings.yaml.

## Assumptions / Open Questions
See Implementation Notes (the rulings that bind this slice).

## Durable state, lifecycle and clocks
- **New durable state:** `SpatialMemory.known_places` (Mapping[place_id, KnownPlace]), typed and frozen, on each entity's cognition memory. Lifecycle: written by the always-on known_places phase on the
  subject's place-perception ticks and on arrival; replaced on re-sight; bounded per place_kind to K, the oldest `last_seen_tick` evicted first (ties by place_id); never deleted otherwise (a place that
  is gone stays remembered until evicted: S2's arrival rechecks revise it). Seeded at t0 and at a newborn's birth tick by starting knowledge.
- **Inspection:** it is in `SpatialMemory.to_canonical_dict()` (sorted by place_id), so the state hash covers it.
- **Persistence:** pickled with the state; a checkpoint that predates it is filled by a `FIELD_RULES` row (empty mapping).
- **Clock:** the place-perception cadence `(tick + entity id) % place_perception_every_ticks == 0` (data; deterministic; no RNG), plus arrival every tick.
- **PerceivedPlaces** is a per-call typed result, not durable.

## Implementation Notes
Rulings that bind this slice (rpg-planner, #1045 7460282303 and its replies):
- Designer ruling 5c5f5476...0814: the writer's perceived places go to their own typed output (BLOCKER), no RNG; newborn of a homed kind takes the mother's home else the birth tile; the leash is inherited or
  the kind default from data, never a fixed 0; K, the recheck window and the place visibility values are data.
- **Settlement rule (rpg-designer ruling (c); the designer's reading of owner Q3(a), NOT a new owner ruling):** a `keeps_coin` subject placed in a region whose region TYPE is declared `is_settlement` in
  data (`settlement_region_types`: TOWN true, SETTLEMENT true, WILDERNESS false, ROAD false) knows every building of that region at t0 or at its birth tick, however far. Anywhere else it starts knowing no
  building; its first perception tick fills in what it sees. A type the table does not declare is a loud error. Replaces rpg-planner's first-accepted "the region it stands in, whatever its kind".
- Homed creatures: the food places within `DEFAULT_RADIUS` (10 tiles) of the home tile. That radius is the perception outer bound (`perceived_neighbours.DEFAULT_RADIUS`), an existing hard-coded sim setting
  that this change does not move: it stands in for the home-range radius, which item 6 R1's tiles table will define. Interim; noted for item 6.
- **Homed creature starting food (rpg-designer Q1(i), 2026-12-06, replaces the first reading):** a food place counts only if THIS subject can use it: a node whose yield is in its diet (`can_eat_item`); a paid food
  building only if the subject keeps coin and `can_use_inn_meal`. The reach is the NEW optional data key `home_food_radius_tiles` (default 10, in perception_settings.yaml; not `DEFAULT_RADIUS`, which has other
  readers and does not move; optional so the owner-approved fixtures need no further edit). The perception writer is unchanged (it records everything seen); the same filter at choice time is S2a's.
- `place_kind` granularity (inspected): buildings key on the building kind (`b.kind`, known_places.py :88, :136, :176), nodes on the node kind (`n.kind`, :91, :139, :229), carcasses first on one kind `carcass`; **changed by rpg-designer's ruling (2026-12-07) to `carcass:<kind of the dead body>`** (`carcass_kind`, read from the entity the corpse names;
  `carcass:unknown` if that entity is gone), like a node on its kind. K = 8 applies per key, so the bound is K x the kinds that leave a carcass. Usability stays a reader's filter (S2a).
- **Facts and decisions from the final chain (2026-12-07):**
  - The A.3 pin list missed real pins: the proof-digest contract tests, golden recordings, the FIELD_RULES name set and the mechanism scope count; the chain found them (19 reds, all green on main). The digest tests are not pins in the end: `SpatialMemory.to_canonical_dict` emits `known_places` only when non-empty, following the `_grief_fields` / `next_group_id` precedent in the hasher, so a body that remembers nothing keeps its digest and there is no proof-digest scheme bump. The key depends on the CURRENT map alone, never on its history.
  - `RegionState.kind` defaults to `FOREST` (a fact, not changed). An undeclared region type fails the COMPILE (`check_region_types`, called from `WorldCompiler.compile`, not from WorldSpec validation: the world-budget guardrail test builds specs with type `forest` and never compiles them); at runtime an undeclared type is simply not a settlement, with no raise (a crash inside the birth path is not acceptable). A runtime count of subjects placed in an undeclared type was SKIPPED: there is no cheap channel outside authoritative state, and a state field would move the hash and the twin.
  - **Perf, flagged, not tuned (owner 11-30):** un-profiled +13% to +18% per tick over 5000 ticks (single run per arm, one world each); the writer's own code is about 1% of profiled time (cumulative 11.88 s of a 1047.2 s sum of tottime in the FLW profile); the top functions are replay JSON cleaning and fingerprint walks (`_clean_for_json` 13.83% of the sum of tottime). The first reader divided by the cumulative of `tick_once` (2238.7 s against a profiled wall of 1083.3 s: that entry has 30 unrelated callers, cProfile re-entrancy) and every share it printed was about 2.1x too small; withdrawn and corrected (kit v8). Cause found in the code and by the dirty-set integration test: the phase staged a cognition write for every body that re-saw any place, because `last_seen_tick` moved; fixed by writing only on substance (below). The "top 10 inside the writer" row is not informative (2573 reachable functions, an upper bound with no value).
  - **Write on substance (rpg-designer ruling (i)):** a new place, an eviction, or a changed sign, position or kind writes at once, on perception and on arrival; a re-sight that changes nothing but `last_seen_tick` refreshes it only when the stored one is at least `known_place_refresh_ticks` old (new optional data key, 50). The check "no more than half of S2's recheck window" lands in S2, when the recheck window exists. `PlaceSign` and `KnownPlace` are categorical (open, serves, work_offered, food_visible; id, kind, position, tick): no counts. Eviction ties break by place_id, never by insertion order (tested).
  - **Limits:** P4 is a single run per arm; no homed newborn with a non-zero leash is tested (every leash is 0 today); `carcass:unknown` is unreachable in the sim by a grep for `entities_remove` producers (a dynamically built producer, such as demographic mortality, was not read); the town-subject counts that fell between the first and the final stage 1 (18 to 16 subjects with buildings, inns 19 to 16) are inferred from the counts, not by subject id: two non-coin homed creatures standing in a town lost the single inn they knew through the homed-food rule.
  - Parity row STRAT-363 stays `missing`: the readers move in S2.
- Newborn leash: inherited from the mother when she has a home; else the kind default from data (`default_leash`; none declared today); else the mother's own value. Every mother's leash is 0 today, so the inherited
  value is 0 and no leash reader moves (rpg_depth :190/:200/:211/:222). The held `_COPY_MOTHER_ANCHORS` is retired.
- Data: the new values extend the existing `perception_settings` record (no new content family): `place_perception_every_ticks: 5` (a NEW value; there was no perception cadence), `known_places_per_kind: 8`,
  `place_signals`, `settlement_region_types`. No existing value moves.
- t0 paths: the classic compiler (`WorldCompiler.compile`, the path the gate worlds use) calls `with_starting_knowledge` before the fingerprint; births call `starting_places` at the birth tick. The spawner path
  (`worldassembly/entity_spawner`) is NOT touched in S1.
- `seen_state` is `PlaceSign(open, serves, work_offered, food_visible)`, built from declared state only (SERVICE_KINDS, `offers_work`, the item's food class).

- Parity row STRAT-363 (docs/parity_ledger/strategic_cognition.yaml) is `missing` on purpose: the writer has landed, but the claim "a subject finds a place only from what it perceives or remembers" is not true until the readers move (S2a, S2b, S3).
- Perf inventories regenerated with their own tools (owner #1045 7460797613): phase calls 44 -> 45, distinct names 44 -> 45, flagged 12 -> 12; wall-clock +1 `time.perf_counter_ns` read. `modules_reachable_from_kernel` 506 -> 550 is 43 stale on main (live count at base 27ebb86b8 is 549) plus 1 new module (`src.engine.known_places`, from `src.engine.pipeline`); executed in-process with the tool's own reachability function. No heavy module is newly reachable.
- Perf baseline policy (docs/performance/perf_baseline_policy.md) read: invalidation fires on a blocking baseline-identity field; a new phase is not one. P4 gives the cost number. Flag only (owner 11-30: no engine optimisation).
- Test edits approved by the owner (#1045 7460797613): the held-anchor test deleted, the newborn home test renamed to the new rule, the 4 new required fields added to two fixtures, test_wild_food_node empties known_places before its whole-state compare.

## Test Summary
Executed: chain v6 on dd216ce26 (mypy 0 new, architecture 262 passed, mechanic_scenarios 239 passed); chain v7 on 73216d15e (code-health OK, integration 1148 passed incl. test_force_full_scan_dirty_set_completeness, unit and tools reds were the anomaly flake plus three stale generated-file/atlas-pin tests); chain v8 on 6a03d639d (anomaly 1, mechanism tests 276, generate_registry 71 passed, 0 failed). Equality run: E1-E5 pass, final masked hash identical. Tick cost +6.4% vs main (flag only, accepted #1045 7474528552). The anomaly-worker lifecycle test is a known flake (rpg-planner's ticket TCK-20261207-THE-LIVE-ANOMALY-WORKER-...), green in isolation.

## Files Changed
45 files changed against the base 27ebb86b8 (before the close commit). src and data (12): data/content/perception/perception_settings.yaml, src/content/home_range.py, src/content/perception_settings.py, src/content/schema.py, src/core/cognition.py, src/engine/access_audit/declarations.py, src/engine/checkpoint_fields.py, src/engine/known_places.py, src/engine/pipeline.py, src/entities/archetype_factory.py, src/world/births.py, src/worldbuilding/compiler.py. tests (14): tests/fixtures/event_extractor_characterization/kernel_runs.jsonl, tests/integration/optimization/test_force_full_scan_dirty_set_completeness.py, tests/unit/content/test_species_home_range.py, tests/unit/engine/test_checkpoint_group_fields.py, tests/unit/engine/test_content_hotpath_guard.py, tests/unit/engine/test_known_places_writer.py, tests/unit/engine/test_perceived_places_have_one_reader.py, tests/unit/entities/test_newborn_build.py, tests/unit/entities/test_newborn_home.py, tests/unit/kernel/golden/live_signals_v1.json, tests/unit/tools/test_mechanism_atlas_regenerate.py, tests/unit/tools/test_mechanism_registry_completeness_check.py, tests/unit/world/test_perception_calibration.py, tests/unit/worldbuilding/test_wild_food_node.py. Other (19): docs, parity ledger, registries, codebase baselines, tickets.

## Completion Summary
S1 landed the writer only: typed `KnownPlace` memory, the always-on `KnownPlacesPhase`, starting knowledge, the newborn home, data values, checkpoint row, docs and parity (STRAT-363 stays missing until the readers move in S2). Owner-approved pins, fixtures and required keys: #1045 7468968297, 7471547505, 7474528552. Follow-ups: the lazy-import cycle ticket TCK-20261207-KNOWN-PLACES-IS-IMPORTED-LAZILY-BY-BIRTHS-AND-THE-COMPILER-THROUGH-AN-ENGINE-CYCLE; readers S2a, S2b, S3. Limits are in Implementation Notes. Closed by hand orchestration.
