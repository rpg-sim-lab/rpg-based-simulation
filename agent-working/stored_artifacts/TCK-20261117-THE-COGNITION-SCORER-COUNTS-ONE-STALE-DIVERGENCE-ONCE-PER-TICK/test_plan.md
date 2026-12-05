---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK
date: 2026-12-05
tags: []
---

# Test plan

Written for plan.md's recommended option (A: same event name, warning tag; cause-keyed episodes). If rpg-planner picks B or plain in/out episodes, the names and the cause case change; the rest stays.

## Proof Plan

| Acceptance criterion | Proof | Kind |
|---|---|---|
| A sustained single-cause divergence counts once per episode | `test_event_shapers_strategy.py`: the condition held over 5 consecutive updates gives 1 event; leave, then re-enter, gives a 2nd; a change of the top DANGER concern id gives a new event; a project change under the same cause gives none. The same 4 cases go through the rollback path (`_danger_divergence_events`) in `test_event_extractor_information2.py`. | unit, new |
| The episode history is run-scoped | `DivergenceEpisodes.reset_run_state()` clears the danger history (the next run's first update starts an episode again); the characterization recorder snapshot restores it | unit, new + existing recorder test |
| Emitter and scorer agree; acting against the top danger is not positive divergence | `test_cognition_scorer.py`: `decision_divergence_detected` without `is_collapse` gives tag `acted_against_top_danger` with delta < 0 and never `subjective_divergence`; the collapse cases are unchanged | unit, changed (told to rpg-planner first) |
| The weight key exists, belongs only to COGNITION, and is not ambiguous | `test_weights.py`: the key loads from `scoring_weights.yaml` and the flat index does not mark it ambiguous | unit, new or changed |
| The simq_routing COGNITION anchors are re-read under the fix | Heavy re-runs (simq_routing_test s42 500t and 1000t, urban_political s123 500t), before and after, each under its own lead GO; grades to rpg-planner for a ruling | heavy, later |
| Known-red entries removed after the re-run and re-anchor | testing-planner's change after the ruling; not in this branch | external |

## Regression set (local, cpus 0-3, 3G scope, one pytest at a time)

- `tests/unit/observability` (whole directory, including the extractor characterization corpus)
- `tests/simulation_quality`
- `tests/unit/engine` (StrategyShaper runs in the kernel's apply layer)
- `tests/static`, `tests/architecture` (CI marker), `tests/docs`, `tests/integrity`
- the whole of `tests/tools`
- `make docs-registry` with no drift, then `import_contracts` last on the committed tree
- the slow corpus tests in `tests/unit/worldassembly/test_corpus_diversity.py` are not run locally (heavy). They are covered by step 6's runs under GO.
