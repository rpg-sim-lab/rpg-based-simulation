# kind=species, step 4: rulings on lane A's inventory (rpg-designer, 2026-11-17, v1)

- Ticket: TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD.
- Rulings this builds on: 67cc6f6d (the plan), 665b9718 (step 1), 39dcca3d (step 2 review).
- Evidence: lane A, branch rpg-m1-kind-step4-inventory 12e3ef990, evidence/step4_inventory.md (sha256 prefix a3cca32382239d4c), read in full.
- Where a ruling below differs from 665b9718, this note wins. Each such point is named.

## Corrections to my own earlier rulings
1. **B7 was wrong.** The quest victim is built `.kind("GOBLIN")` (certification/scenarios.py:317), so `"GOBLIN" == "GOBLIN"` matches today, and tests/arena/test_arena_quests.py relies on it.
   - New ruling: at step 4, move all three literals together in one edit:
     - the victim's kind becomes "goblin" (a species id), and its occupation stays "GOBLIN";
     - target_kind (:309) becomes "goblin";
     - the same for :372/:373.
   - The quest still completes, so NO test assertion changes, and it's not an owner question.
2. **K6b stays as a count, but the apply-path refusal is DROPPED.**
   - No entity `kind_set` writer exists in src (lane A; world_dynamics.py:317 is a region).
   - A guard on a path with no writer is code with nothing to guard.
   - K6b (kind never changes in a run, = 0) still measures the law.
   - Fix the stale comment at event_shapers.py:1065.

## Writers at step 4: every one writes kind = a species id, occupation = its label
- **Classic compile WITH a context:** kind = the population's species_id; occupation = `pop_spec.role.lower()`.
  - The refusal for a species-less population is already live there (`require_declared_diet`, compiler.py:762).
  - Every src caller passes a context (6 of 6).
- **Classic compile WITHOUT a context:** this is 149 test calls in 43 files, plus 3 tools, and no src caller.
  - **STAGE 4b, not in this step.** The context-less compile keeps today's behaviour (kind = the role label, with occupation equal to it), named as the legacy path in a docstring and pinned by a test.
  - It is owned by the open TCK-20261020-TESTS-THAT-COMPILE-A-WORLD-WITHOUT-THE-CONTENT-CONTEXT-TRIAGE, which gives those calls a context. Add a line to that ticket saying so.
  - **This M1 item does not close until 4b is done**, and the ticket says that as an AC.
  - Simpler option: make step 4 refuse context-less compiles now. Cost: 149 test calls, 43 files and 3 tools in one step, mixed into the behaviour step's measurement.
- **WorldEntitySpawner** (entity_spawner.py:129/:144):
  - The `or "human"` default goes. A profile with no species_id is a typed refusal.
  - The swallowed archetype-resolve errors (entity_spawner.py:106-108, resolver.py:1040-1047) RAISE a typed error, and are no longer swallowed.
  - occupation = `profile.role_id`.
  - Fixtures: the 4 test profiles without a species get `species_id="human"`, with no assertion change.
  - test_occupation_field.py:121 (`no_species`) was written for the step-2 placeholder. It becomes the refusal test. That's our own step-2 test changing with the step's meaning, not a weakening.
- **Archetype path:** occupation = role_id or profession_id. Note the archetype YAML key is `species` (resolver.py:515); rule (2) reads that key.
- **spawn_hero** (generator.py:139): species from the named archetype `adventurer_hero` (key `species`: human); occupation "hero". No code-chosen species.
- **spawn_monster / spawn_natural_creature_offspring:**
  - The `kind="monster"` default goes. `species` and `occupation` become required, separate parameters.
  - build_team_battle (certification:74) passes goblin / "monster".
  - The 4 test callers pass both, with no assertion change.
- **Camp spawns** (camp.py:72, :98):
  - kind = the camp's creature species (camp.kind).
  - occupation = the camp's spawn label (goblin_warrior / orc_warrior from `camp_spawn_kind`), or None where there is none.
  - So no label→species mapping is needed: the camp already knows its species.
  - Rule (3), "a content mapping", is not used anywhere in this step.
- **Newborns** (generator.py:207, :241, :287): kind = the parents' species (humanoid) or the camp species; occupation = **None**. This replaces the step-2 placeholder.
- **creature_territory respawn** (:60): passes the parent's species AND occupation.
- **Boss spawns** (calamity.py:82, boss.py:146/:153):
  - kind = "world_boss" on the **named non-living allowlist**.
  - occupation = "world_boss", or "ancient_sentinel" for the sentinel. Write the final label at spawn; don't spawn as ancient_sentinel and then replace it.
  - Owning ticket, to be filed (P3, under the calamity backlog): "a world boss body declares a species".
  - The feature is OFF by default (ENABLE_WORLD_BOSS_SPAWN), so no gate run reaches it.
- **boss.py:258, the dragonkin lair occupant:** kind = "dragonkin" (a species); occupation = "dragonkin".
- **Orchestrator survivor rebuild** (:821): the `or "entity"` fallback becomes a typed refusal, since an empty carried kind means a pre-field record.
  - The 17 EntityCarryForward test constructions that reach reconstruction get `kind=`. That's a fixture change.
- **testing/scenario_runner.py:53:** the `"HERO"` default goes. The spec declares a species (typed refusal otherwise), and its test spec gets one.
- **V2EntityBuilder's default kind "hero"** (builder.py:95):
  - The 3 src builders that rely on it name kind explicitly:
    - perf/scenarios.py:339: human;
    - perf/scenarios.py:390 copies the SOURCE entity's kind and occupation, which fixes the latent mislabel lane A found;
    - readiness/harness.py:100: human.
  - A static test: no src builder chain without `.kind(`.
  - The default itself stays for tests in this step. Test fixtures (1003 literals, 610 files: TEST, actor, npc…) need a fixture policy, not allowlist rows.
  - File a P3 ticket: "test fixtures declare a species through a helper; the builder default goes".
- **Labels with no writer:** bandit, bear, harpy, golem (B4 keys) and goblin_raider: nothing to do. B4 keeps its keys, read with the occupation argument.

## Certification / perf / testing fixtures (Table 2)
- kind: **human** for HERO / hero / actor / ACTOR / PRESSURE_TARGET, **goblin** for MONSTER / monster / GOBLIN. occupation = the old literal.
- No allowlist entries for fixtures.
- Species brings species-keyed behaviour (diet, needs, body). If any certification, arena or perf assertion then fails, STOP and send it to me, before any assertion change.
- tests/unit/core/test_occupation_fixture_writers.py is re-keyed to the step-4 rule: kind is a species id, and occupation is the label.

## stronghold
- No writer since D71, so it is **not** allowlisted.
- The step-3 reader (environment.py:86, now on occupation) and the test_aura fixture stay as they are, as a dead branch.
- Add a line to TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES to remove it there. Removing it here would be scope creep.

## Stale comments to fix in step 4
- event_shapers.py:1065 (kind_set);
- state.py:111 (EntityCarryForward, kind="entity");
- the generator and spawner step-2 placeholder comments.

## The allowlist, final for step 4
- **world_boss**: owning ticket to be filed as above. Spawned only with the flag ON.
- Nothing else. K6 counts against this list only.

## Counts: unchanged from 67cc6f6d and 665b9718, except as noted
- K6b: the count stays; the apply-path guard is dropped (correction 2).
- **K6c (static, new):** src builder chains without `.kind(`: **0**.
- **K6d (test):** each typed refusal fires:
  - a species-less profile;
  - an empty carried kind;
  - a scenario spec with no species;
  - an archetype-resolve failure.
- **K10 (reported):** add the arena quest credit (COMBAT_ARENA_QUESTS still REWARDED).
