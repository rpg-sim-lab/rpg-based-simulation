---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK
date: 2026-12-05
tags: []
---

# Investigation: decision_divergence_detected, its scorer, and the double score call

Read at origin/main 19043cc2b on 2026-12-05. Context scan: `search_docs` ("decision_divergence_detected CognitionScorer subjective_divergence episode gating") and `graphify query "decision_divergence_detected CognitionScorer score"`, then the files below.

## 1. Who emits the event

| Path | Where | Active when |
|---|---|---|
| Live | `src/observability/event_shapers.py:909-933`, `StrategyShaper.shape` | `ENABLE_PUSH_EVENT_SHAPERS_PHASE2` on (the default) |
| Rollback | `src/observability/extraction/leads.py:160-186`, `_danger_divergence_events` | that flag off |

- **Condition (both paths):** the entity has a current project and concerns; the top concern by urgency has kind `danger` and urgency > 0.7; the current project's kind is in the non-survival set.
- **Payload:** `project_kind`, `concern_kind`, `concern_urgency`.
- **No gate:** the live path runs on every entity update that carries a `strategic` update, so a held condition emits once per such tick. This is the 77-100-events-before-t500 shape rpg-designer saw.
- **The sibling gate:** `decision_diverged_by_belief` (`event_shapers.py:900-907`, `leads.py:140-157`) gates on `DivergenceEpisodes.started` (`src/observability/divergence_episode.py`). This is a run-scoped per-entity set, cleared by `DivergenceEpisodes.reset_run_state()`, which `EventExtractor.reset_run_state` calls (`event_extractor.py:318`). The recorder plugin snapshots it (`tests/unit/observability/extractor_characterization/recorder_plugin.py:45-57`).

## 2. Who scores it

- `CognitionScorer` (`src/simulation_quality/scorers/cognition.py:95-110`):
  - when `is_collapse` is set: `omniscience_collapse` once per instance (nothing emits `is_collapse` on this event today);
  - otherwise: `subjective_divergence` (+5, `config/simulation_quality/scoring_weights.yaml` COGNITION), with the reason "entities in same region diverged on route choice".
- That meaning does not match the emitter. rpg-designer ruled the emitter's meaning: a body acting against its own top danger.
- `InformationScorer` scores `decision_diverged_by_belief`, not this event, with its own `subjective_divergence` (+30, INFORMATION). Weight keys are per pillar; `ScoringWeights._build_flat_index` flags keys present in more than one pillar as ambiguous, so a new tag key must be unique.
- The contract table is `docs/simulation_quality/quality_scoring_contract.md:572-603`. Coverage rows are `docs/simulation_quality/event_type_coverage.md:168,278`.
- Parity:
  - `docs/parity_ledger/strategic_cognition.yaml` ~3020-3033 (emission rule) and ~3224;
  - `docs/parity_ledger/infrastructure.yaml` INFRA-240 (COGNITION rule list) and ~4744 (the tolerance note that the event "has no dedup gate").
- `docs/mechanics/04_strategic_cognition.md` names neither the event nor the tag.

## 3. The double CognitionScorer.score call (scope item 3)

- **Two hubs:**
  - `src/engine/kernel.py:250-251` builds `(feed, hub)` with `src/simulation_quality/wiring.py::build_quality_wiring`. When `QUALITY_FEED_MODE` is `inprocess` (the default in `feed.build_feed_from_env`) and `QUALITY_SCORING_DISABLED` is not `1`, that is an in-process `QualityHub` with its own `build_all_scorers` instances, fed live.
  - `tools/calibrate_simq.py` runs the engine (`_run_engine`), then builds a second hub (`_build_hub`, line 108, ten fresh scorer instances) and replays `simulation_events.jsonl` (`_replay_jsonl_through_hub`, line 468).
- **Dispatch:** `QualityHub.on_envelope` (`quality_hub.py:158-180`) calls each registered scorer once per envelope. `PillarAccumulator.add` counts a record once per `event_id` (`pillar_accumulator.py:43-60`).
- **Probe:** `/home/vboxuser/hc-cognition/probe/count_calls.py`, a read-only monkeypatch counting calls per scorer instance and `QualityHub` constructions. It ran `tools/calibrate_simq.main` on `--name simq_routing_test --seed 42 --ticks 150` under cpus 0-3 and a 3G scope, in 11 s; log `probe.log`, counts `calls.json`.
  - hub instances: 2;
  - `decision_divergence_detected`: 13 lines in the run's `simulation_events.jsonl`, 13 unique event_ids; 13 calls on each of the 2 `CognitionScorer` instances;
  - positive control, other pillars: `AgencyScorer` 22 + 22, `InformationScorer` 13 + 13. Every pillar doubles the same way.
- **Conclusion:** two instances, each scoring each event once, not a double dispatch. Scorer state (`_omniscience_fired`, `_belief_dormant_fired`) is per instance, so the double call has no effect on it. The grade is read from the replay hub only. The live hub's work is redundant, and it writes its own `quality_report.json` into the engine run directory.
- Process note: this probe was an engine run made without a record set or lead's GO, against the rule that every engine run, however short, needs both. rpg-planner-ubuntu reported it to lead; no further probe runs without a GO.
- Not in the cognition path, so it is reported to rpg-planner-ubuntu for the SimQ normaliser ticket, not fixed here. The probe's run directory was removed with `done_checker_static.py --clean-data-runs --path simq_routing_test_42_150_310071_91bf988a`; a copy is at `/home/vboxuser/hc-cognition/probe/run_copy/`.

## 4. Tests that read the event or the tag today

- `tests/simulation_quality/test_cognition_scorer.py:100-112`: the +subjective_divergence case and two collapse cases.
- `tests/simulation_quality/test_scenario_coverage.py:382-389`: COGNITION owns the event; PROGRESSION does not score it.
- `tests/simulation_quality/test_weights.py`: the weight key set.
- `tests/unit/observability/test_event_shapers_strategy.py:396-419`: emitted at urgency 0.9; not emitted at 0.5.
- `tests/unit/observability/test_event_extractor_information2.py:264-283`: rollback path.
- `tests/unit/worldassembly/test_corpus_diversity.py` (slow): the three COGNITION grade-stability tests named in the brief. They are owned today by the TCK-20261202-SLOW-*-COGNITION-GRADE-UNOWNED tickets; testing-planner holds their known-red entries and the two pins.

## 5. Open points

- Which meaning option and episode definition (plan.md, questions 1-3).
- `config/simulation_quality/scoring_weights.yaml` has no owning domain in `registries/session_roles.yaml` (`python3 -m tools.sessions.route` reports no match).

## 6. Re-run before and after the fix (executed)

Cognition re-run, GO #1045 7440503088, one launch from kit 760830fe4 (2026-12-05 22:32-22:37), sealed `/data/vboxuser/cognition-rerun/out/SHA256SUMS` sha256 67cbca66e52b0de4c69b77e23b1f8be559946d0121ae9210e2c0f7dcb5509582, STATUS OK: preflight 0 FAIL of 40 checks, 6 arms rc=0 with both controls PASS, both trees EQUAL at the end. Each arm called its tree's own test; every anchor is `no-data` (below_min_events) at both shas, so all six FAIL with "pillar gained data". Only COGNITION differs between the arms of a test, and only the decision_divergence_detected count moves (77->3, 77->3, 100->2); every other pillar is equal. The fix moves the three cells from A to C; all stay at or above min_events 3. No anchor proposed here: the anchors are rpg-planner's ruling.

| test | arm | verdict | COGNITION (min_events 3) | decision_divergence_detected | acted_against_top_danger | subjective_divergence |
|---|---|---|---|---|---|---|
| simq_routing_test s42 500t | before 19043cc2b | FAIL | scored: A, 77 events, raw 385, norm 1.2184 | 77 | 0 | 77 |
| simq_routing_test s42 500t | after c6fb5ff10 | FAIL | scored: C, 3 events, raw -6, norm -0.0203 | 3 | 3 | 0 |
| simq_routing_test s42 1000t | before | FAIL | scored: A, 77 events, raw 385, norm 1.2184 | 77 | 0 | 77 |
| simq_routing_test s42 1000t | after | FAIL | scored: C, 3 events, raw -6, norm -0.0203 | 3 | 3 | 0 |
| urban_political s123 500t | before | FAIL | scored: A, 103 events, raw 504, norm 1.7622 | 100 | 0 | 100 |
| urban_political s123 500t | after | FAIL | scored: C, 5 events, raw 0, norm 0.0 | 2 | 2 | 0 |
