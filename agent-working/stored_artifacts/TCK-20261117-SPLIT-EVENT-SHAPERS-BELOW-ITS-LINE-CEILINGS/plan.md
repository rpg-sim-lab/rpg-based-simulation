---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261117-SPLIT-EVENT-SHAPERS-BELOW-ITS-LINE-CEILINGS
phase: open
date: 2026-12-25
tags: []
---

# Plan

One branch, one PR, closing both tickets. No behaviour change. `src/observability/extraction/` is not touched.

## 1. Modules (new package `src/observability/shapers/`, one module per shaper family)

| Module | Holds | About (lines) |
|---|---|---|
| `shapers/__init__.py` | docstring only | 5 |
| `shapers/current_view.py` | `_current_leads`, `_current_projects` | 50 |
| `shapers/combat.py` | `CombatShaper` | 200 |
| `shapers/economy.py` | `_GOLD_SINK_KINDS`, `EconomyShaper` | 135 |
| `shapers/faction.py` | `FactionShaper` | 190 |
| `shapers/strategy.py` | `StrategyShaper` | 270 |
| `shapers/progression.py` | `_only_fight_bookkeeping`, `_level_growth_payload`, `ProgressionShaper` | 230 |
| `shapers/world_dynamics.py` | `WorldDynamicsShaper` | 270 |
| `shapers/social.py` | `SocialShaper` | 265 |
| `shapers/deferred_instrumentation.py` | `DeferredInstrumentationShaper` | 145 |
| `shapers/narrative.py` | `NarrativeShaper` | 95 |
| `shapers/agency.py` | `_health_after_tick`, `AgencyShaper` | 135 |
| `event_shapers.py` (stays) | docstring, `EventShaper`, `_CONSERVATION_ECONOMY_TYPES`, the four registries, `run_shadow_shapers`, re-exports, `__all__` | 240 |

All are far under the 1000-line module and 500-line class limits (S8, S9).

- Re-exports, listed in `__all__`: the ten classes, `EventShaper`, `_combat_entity_snapshot`, `SPAWN_CADENCE_EXCLUDED_OCCUPATIONS`, plus the registries and `run_shadow_shapers` defined here.
- No cycle: the family modules import core, `observability.events`, `config`, `hit_events`, `extraction/*`, the small observability helpers, `domains` and `systems`. None imports `event_shapers`; only `current_view` is shared.
- No new lazy import. The existing `Kernel` import inside building-sabotage code moves unchanged.
- The four names now taken from `event_extractor` come from their public homes with the same local alias: `extraction.combat.real_combat_update`, `extraction.leads.CERTAINTY_FLOAT` and `BELIEF_STALE_TICKS`, `extraction.progression.XP_PLATEAU_TICKS`. Method bodies do not change.
- `source_system="event_shapers"` stays literally as it is in every moved event and in the `tension_events` call. It is output, not a module name.
- Registries, the order of `run_shadow_shapers` and the three flag blocks are not edited.

## 2. Commits
1. `hit_events._combat_entity_snapshot` becomes `combat_entity_snapshot`; importers alias it back (`as _combat_entity_snapshot`). This removes a private-import finding instead of carrying it into a new file.
2. Plain moves, plus everything that names the path: the two patch strings, the label-reader lists, the phase18 file set, import contracts, baselines, the wall-clock inventory (regenerated with its tool, never by hand). Method bodies byte-identical: no added method docstrings (they would grow function-length past the ceiling), `now = time.time()` in `CombatShaper.shape` stays.
3. Split `WorldDynamicsShaper.shape`.
4. Split `ProgressionShaper.shape`.

## 3. The two method splits

Helpers are called in today's emission order and each returns a list that `shape` extends. Every helper must stay at or under cognitive 15, 50 lines and five arguments.

`WorldDynamicsShaper.shape`, by event type, in this order:
1. `_mortality_events(prior_state, update, tick)`: `demographic_mortality`.
2. `_birth_events(update, tick)`: per new entity, `demographic_birth` then boss/milestone or raid party. One loop: keep the interleaving.
3. `_ecology_events(prior_state, tick)`: `ecology_cycle_completed`.
4. `_spawn_cadence_events(update, tick)`: `spawn_cadence_fired`.
5. `_region_events(prior_state, update, tick)`: one loop over `world_updates`; per region `region_trauma_delta`, then `_trauma_threshold_events(prior_state, rid, w_upd, tick)` (`threat_evolved`, holds the existing `try/except`), then `_ownership_and_kind_events(rid, w_upd, tick)`. Do not turn it into one loop per event type: that reorders the stream.
6. `_building_events(prior_state, update, tick)`: `building_sabotaged`.
7. `_calamity_events(prior_state, update, tick)`: `calamity_spawned`.
8. `_chronicle_events(update, tick)`: per world event, `world_emergence_event` then `narrative_milestone`.

`ProgressionShaper.shape` keeps the entity loop; per entity:
- `_eligible_identity(prior_ent, e_upd)`: returns the prior identity or `None`, holding the missing-entity, bookkeeping-only and missing-identity guards (TCK-20261203).
- `_xp_and_level_events(eid, tick, prior_id, id_upd)`, then `_unlock_events(eid, tick, id_upd)` (skills, traits, breakthroughs, conversion), both only when `id_upd` is not `None`.
- `_evolution_events(eid, tick, prior_ent, e_upd)`: `entity_evolved`.
- `_plateau_events(eid, tick, prior_id, id_upd)`: derives `xp_delta` and `new_level` from `id_upd` (0 and `None` when absent, as today) and keeps writing `ProgressionShaper._last_xp_tick` and `_emitted_plateau`.

No other method is split.

## 4. Import contracts

| File | Before | After |
|---|---|---|
| `importlinter.toml`, `c03` | `event_shapers -> src.domains.**`, `-> src.systems.**` (2 wildcard lines) | 3 exact lines: `shapers.world_dynamics -> src.domains.world_emergence.schema`, `shapers.agency -> src.domains.commitment.abandonment`, `shapers.agency -> src.systems.strategic_systems.intelligence`; the two `event_shapers` lines removed |
| `import_layers_baseline.txt`, layers block | `kernel -> event_shapers` | unchanged |
| phase18 `_OBS_DOMAINS_SYSTEMS_ALLOWED_FILES` | `event_shapers.py` (3 files) | replaced by `shapers/world_dynamics.py` and `shapers/agency.py` (4 files) |

Permitted import edges: 3 before, 3 after, and no wildcard. The line count in `c03` and the file count in phase18 each go up by one; the pinned names do not change. The phase18 test routes to rpg and testing: send testing-planner a notice before the push. Also codebase-planner (contracts, baselines) and perf-planner (inventory).

## 5. Code-health rows (31)

| Rows for `event_shapers.py` | Fate |
|---|---|
| module-length 1879 | falls (file under 1000) |
| `WorldDynamicsShaper.shape` complexity 56, length 182 | move in commit 2, fall in commit 3 |
| `WorldDynamicsShaper.shape` e3-silent-except 1 | moves; renamed to `WorldDynamicsShaper._trauma_threshold_events` in commit 3 |
| `ProgressionShaper.shape` complexity 45, length 128 | move in commit 2, fall in commit 4 |
| `CombatShaper`, `DeferredInstrumentationShaper`, `EconomyShaper`, `FactionShaper`, `SocialShaper`, `StrategyShaper`: complexity and length (12); `AgencyShaper`, `NarrativeShaper`: complexity (2) | `move` to the family module, same values |
| `run_shadow_shapers` complexity 33, length 110 | stay |
| I001 1 | falls |
| n3 private import 6 | 4 gone through public imports, 1 through the rename, 1 (`_MAX_CONSECUTIVE_REJECTIONS`) re-keyed to `shapers/agency.py` |
| D102 11 | 1 stays (`EventShaper.shape`), 10 re-keyed, one per shaper module |
| F841 1, PLC0415 1 | re-keyed to `shapers/combat.py`, `shapers/world_dynamics.py` |
| C901 10, PLR0912 7, PLR0915 3 | distributed as the scan measures; per-file split not knowable by reading |
| jscpd duplicate-block 13 (the file with itself) | unknown until scanned: falls, or re-keys to a module pair |

Commands, after one full scan (`scan --out`, reused with `--from`):
- `python3 -m codebase.health move --from <scan> src/observability/event_shapers.py src/observability/shapers/<family>.py`, once per family module.
- Commit 3: `delete` the complexity and length rows of `WorldDynamicsShaper.shape` in the new file first, then `move <file> <file> --symbol WorldDynamicsShaper.shape --as WorldDynamicsShaper._trauma_threshold_events` (with `--symbol`, every row of the symbol must move).
- Remove fallen rows with `delete`, or with `tighten` and then keep only this work's lines in the diff.
- File-level and `<module>` rows: `move` refuses them. Re-key with a script over `registry.load_rows` / `write_rows`, as the intelligence split's `rekey.py` did, with a check that for every (tool, rule) the sum of ceilings across the old and new files is at or below the old ceiling.

No ceiling is raised. See decision A on "no new row".

## 6. Type-checker baselines
- mypy: run `make typecheck-baseline-sync` after the move. The diff must contain only the four old-path rows and their re-keyed lines; if it holds anything else, restore the file and re-path just these lines. Prove with the intelligence split's `rekey_multiset_proof.py` that the multiset of messages only lost entries. The `RegionState` row should disappear in commit 3 and the `EntityRole` row on sync. Then run the gate (`python3 -m codebase.gates.mypy_gate`).
- pyrefly: nothing to move.

## 7. Proof of no behaviour change (rpg-planner-ubuntu's condition)
- The pinned tests pass unchanged in their assertions.
- One same-seed before/after run with a byte-equal shaper event stream, on a world and length where every shaper emits. No 3-world run (#1093 8024911069 (a)). This replaces the 3-gate-world IDENTICAL criterion of TCK-20261117 and the gate-world compare of TCK-20261203: note the replacement in both tickets.
- Details and the per-type list: test_plan.md.

## 8. Before push
- Run `tests/unit/tools` and the mypy gate.
- Compare this branch's file list with scored brain PR 2's real diff.
- Docs, event ledger, parity ledger and mechanism entries keep naming `event_shapers.py`. The one docs file that changes is the generated wall-clock inventory (json and md), because a test requires it.
- If any check wants `mechanisms.yaml` changed: stop and tell rpg-planner-ubuntu. None cites the file today.

## 9. Design-fit
Not triggered, on rpg-planner-ubuntu's condition: no durable record or field, no new shared mechanism or `mechanisms.yaml` entry, no field read by another domain; classes keep their names, state and callers. Caveat: the rule also lists "files route to more than one domain", and this plan's bookkeeping files do route to testing, codebase and perf. rpg-planner-ubuntu should confirm that reading.

## Decisions needed
- **A. File-level rows.** Moving the code necessarily creates rows keyed by the new files. Recommended: re-key them with sums never higher (precedent). The alternative, fixing every finding in every moved shaper, widens the work to all ten methods.
- **B. "Pinned tests unchanged".** A plain move cannot leave two test files untouched: the two patch strings and the label-reader path lists must be edited. Recommended: allow path-string edits only, no assertion change.
- **C. Commit 1 rename.** Without it, `shapers/combat.py` needs a re-keyed private-import row.
- **D. Design-fit** reading, above.

## Known limits
- `docs/guides/observability.md` will still say to add an event "in `event_shapers.py`".
- The no-queue test covers `event_shapers` globals only.

## Conditions of rpg-planner-ubuntu's agreement (2026-12-25, read at a2b1bb3c2; these override the text above)

- Code starts after the milestone 1 closing PR and the ceiling tighten are pushed, and codebase-planner approves.
- Stream compare: urban_political, seed 42, 2000 ticks. Run "before" first and count per shaper and type. A wholly silent shaper gets one second world (two at most), not a longer run; a single type that never occurs is named as covered by its unit test only.
- CombatShaper reads the wall clock: freeze the clock the same way in both runs, or leave out exactly the wall-clock fields and name them. Run "before" twice and require them equal. Compare order, not only the set.
- Design-fit line for the PR body: "Design-fit: not triggered, because classes, callers and records stay the same; only path lists of other domains change."
- Re-key is agreed; no sum may rise. codebase-planner has the last word on ceilings.
- Path-only test edits: patch strings only, no assertion changed; list the edited lines in the PR body. Patch the module where the name is now read, and check each patched test still fails with the patch removed.
- The hit_events rename is the first commit.
- Correct the one sentence in docs/guides/observability.md in the same PR (known limit 1).
- Ask rpg-planner-ubuntu for the host slot when "before" is ready.

## codebase-planner's approval (2026-12-25, of a2b1bb3c2); also overrides the text above

- Re-key file-level rows by script, sum per (tool, rule) never higher; if a scan shows a rise, fix the finding or stop.
- The hit_events rename keeps the old name available to the tests that import it; all callers follow.
- One permitted test addition: test_run_shadow_shapers_does_not_touch_a_queue keeps its two assertions and runs the same check over every module in src/observability/shapers/.
- docs/guides/observability.md: update all three mentions (file table row, the "Emit the event in" step, the shaper paragraph); name symbols, no line numbers. This replaces the one-sentence correction.
- Stream compare: emission order, no sorting; it fails on "push_event_shapers raised"; every event type the run does not emit needs a named unit test that asserts it, listed in the PR body.
- Before starting, re-check the plan against main after the tighten and against the state of scored brain PR 2.
- The testing notice for the boundary test is sent by codebase-planner through lead.
- Added by codebase-planner: TCK-20261203-AN-EVENT-SHAPER-DOCSTRING-SAYS-DEAD-BODIES-ARE-REMOVED-FROM-THE-STATE rides in the same PR as its own last commit, after the plain move (the move stays byte-identical); text only; close the ticket with it. If the shaper's logic relies on removal, stop and tell codebase-planner.
