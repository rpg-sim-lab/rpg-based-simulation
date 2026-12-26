---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261117-SPLIT-EVENT-SHAPERS-BELOW-ITS-LINE-CEILINGS
phase: open
date: 2026-12-25
tags: []
---

# Investigation

Read at `32cc0cd6c`. No test, scan, type check or simulation was run (host quiet window). Also covers TCK-20261203-EVENT-SHAPERS-PY-IS-ONE-MODULE-OVER-ITS-LENGTH-CEILING (same PR).

## Ticket claims, re-checked
- TCK-20261117 quotes module-length 2013. It is now 1879 with ceiling 1879, so the numeric criterion (at most 2011) already holds; the row still cites the ticket. `WorldDynamicsShaper.shape` is still at 182. Both still need the work.
- TCK-20261117 names the event-extractor characterization tests as proof. They drive `EventExtractor.extract` only, never `run_shadow_shapers`. The shaper behaviour is pinned by the `test_event_shapers*.py` files.
- TCK-20261203: `ProgressionShaper.shape` cognitive complexity is still 45; it was 44 before the raise (commit `a0f5e471b`). Its module-length item is retired by the other ticket.

## The module
- `EventShaper`, ten shaper classes, the helpers `_current_leads`, `_current_projects`, `_only_fight_bookkeeping`, `_level_growth_payload`, `_health_after_tick`, the constants `_GOLD_SINK_KINDS` and `_CONSERVATION_ECONOMY_TYPES`, four registries and `run_shadow_shapers`.
- Per-run class state with `reset_run_state`: `FactionShaper`, `StrategyShaper`, `ProgressionShaper`, `SocialShaper`.
- Each helper has one user family, except `_current_projects` (`NarrativeShaper`, `AgencyShaper`). `_CONSERVATION_ECONOMY_TYPES` is read only by `run_shadow_shapers`.

## Readers and patchers
- `Kernel._phase_observability` imports `run_shadow_shapers` lazily, inside a `try` that logs "push_event_shapers raised" and continues. A missing import in a moved module would therefore drop a tick's shaper events without failing the run.
- `event_recorder` imports `FactionShaper`, `ProgressionShaper`, `SocialShaper`, `StrategyShaper`; its `reset_run_state` calls their classmethods. A re-export is the same class object, so the class state is reset as before.
- `tools/`: no reader (only session role cards mention the name in text). No pickle, no registry entry, no `mechanisms.yaml` citation.
- Tests that import names: the `test_event_shapers*.py` files, `test_event_emit_order.py`, `test_entity_kind_constants.py`, `test_meals_births_and_deaths_as_events.py`, `test_fight_record.py`, `test_kind_experience.py`, `test_level_up_growth.py`, `test_evolution.py`, `test_faction_tension_crossing.py`, `test_region_transformation_pipeline_corpus.py`, `test_harvest_to_event.py`, `test_information_belief_scenarios.py`, and the hit-visibility mechanic scenario. All names they import can be re-exported.
- Patchers of the module object or its string path:

| Test | Patch | Effect of the split | Fix |
|---|---|---|---|
| `test_meals_births_and_deaths_as_events.py` (two tests) | `"src.observability.event_shapers.occupation_of"` | read by `WorldDynamicsShaper`, which moves; a re-export would not carry the patch | retarget both strings to `src.observability.shapers.world_dynamics.occupation_of` |
| `test_the_event_stream_shows_a_hit_that_a_heal_or_the_land_shares_its_tick_with.py` | `run_shadow_shapers` on the module object | the function stays and the kernel imports it at call time | none |
| `test_event_shapers_strategy.py` | `monkeypatch.setattr` on the adventure scorer and service | not this module | none |

- `test_entity_kind_constants.py` reads `event_shapers.SPAWN_CADENCE_EXCLUDED_OCCUPATIONS` by identity: keep the re-export.
- `test_run_shadow_shapers_does_not_touch_a_queue` inspects `dir(event_shapers)` only; after the split it no longer covers the classes' globals.

## Tests that pin the file by path (they will fail on a plain move)
- `tests/unit/core/test_occupation_label_readers.py`: `_KEPT` holds `event_shapers.py` for the `new_kind != prior_ent.kind` compare (moves to the progression module); `_KNOWN_REPORTED` holds `occupation in self._BOSS_KINDS` and `occupation_of(e) not in SPAWN_CADENCE_EXCLUDED_OCCUPATIONS` (move to the world-dynamics module). The scan matches variable names, so `prior_ent`, `occupation` and `e` must keep their names.
- `tests/architecture/test_phase18_import_boundaries.py`: `_OBS_DOMAINS_SYSTEMS_ALLOWED_FILES`.
- `tests/tools/test_perf_inventories_committed_in_sync.py`: `docs/performance/wall_clock_inventory.json` records the two `time.time` reads (`CombatShaper.shape`, `NarrativeShaper.shape`) by file. It ignores line numbers, not file names.

## Import contracts
- `importlinter.toml` contract `c03_obs_domains_systems_allowlist` has `event_shapers -> src.domains.**` and `-> src.systems.**`. Real edges: `WorldEventCategory` (world dynamics), `AbandonmentEvaluator` and `AbandonmentCategory` (agency), `_MAX_CONSECUTIVE_REJECTIONS` (agency).
- `src.engine.kernel -> src.observability.event_shapers` (layers block and `import_layers_baseline.txt`) is unaffected: the kernel keeps importing the same module.
- The lazy `from src.engine.kernel import Kernel` in `WorldDynamicsShaper.shape` moves with its code; contract `c02` already allows `src.observability.**` to it.

## Baselines
- mypy: four rows for the old path in `codebase/baselines/mypy_baseline.txt`: the `target_id` `arg-type` row (`CombatShaper`); the `EntityRole` `arg-type` row (no `EntityRole` use is left in the file, so it looks stale since the hit events moved out); the `RegionState` `assignment` row (`region` is reused in `WorldDynamicsShaper.shape`); a `str | None` `assignment` row whose site was not identified by reading.
- pyrefly: no row for this file.
- Code health: 31 rows (table in plan.md). `codebase.health move` re-keys symbol rows only; file-level rows (symbol empty) and the ast-grep `<module>` row are refused.

## Open work elsewhere
- Open PRs #1390, #1389, #1387, #1352, #1197: none touches `event_shapers.py`. #1352 also edits `code_health_exceptions.jsonl` (merge conflict possible).
- Local and remote branches that differ on the file are either merged by squash (#1345, the hit events) or old. No scored-brain PR 2 branch or PR is visible from this host.
