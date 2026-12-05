---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK
date: 2026-12-05
tags: []
---

# Plan: gate decision_divergence_detected per episode and score it as what it means

Base: origin/main 19043cc2b, branch `rpg-ubuntu-cognition-divergence-episode`. Ticket text from origin/rpg-planner-tickets-10 8305dcce5. Brief: owner #1045 7438036341 item 1, brief #1045 7438053644. Read-only facts behind each step are in `investigation.md`.

## The defect, at 19043cc2b

- **Emitter, live path:** `src/observability/event_shapers.py:909-933` (`StrategyShaper.shape`). It emits `decision_divergence_detected` on every visited update where the top concern is DANGER with urgency > 0.7 and the current project is in `_NON_SURVIVAL_PROJECT_KINDS`. There is no episode gate, so one held condition fires every tick that has a strategic update.
- **Emitter, rollback path:** `src/observability/extraction/leads.py:160-186` (`_danger_divergence_events`, used only when `ENABLE_PUSH_EVENT_SHAPERS_PHASE2` is off). It has the same condition and the same lack of a gate.
- **Scorer:** `src/simulation_quality/scorers/cognition.py:95-110` scores every non-collapse event as `subjective_divergence` (+5, reason "entities in same region diverged on route choice"). The rpg-designer ruling is that the event means a body acting against its own top danger, which is a warning sign, so the grade rewards a warning.
- The `decision_diverged_by_belief` block just above it (`event_shapers.py:900-907`) already gates on `DivergenceEpisodes.started` (`src/observability/divergence_episode.py`), and both paths share that module.

## Step 1: one event per episode (both paths)

Generalise `DivergenceEpisodes` so the two divergence kinds keep separate per-entity histories in the same run-scoped, reset-at-run-start observer state:
- add a second set, `_danger_diverged`, and a method `danger_started(entity_id, cause)`;
- or key the existing record by (kind, entity).

`reset_run_state()` clears both, and the recorder plugin snapshot in `tests/unit/observability/extractor_characterization/recorder_plugin.py` must include the new state. Both emitters call it, so the paths cannot disagree.

**Episode definition. Recommended:** an episode starts on the visited update where the entity enters the condition, or where the top DANGER concern's id changes while the entity stays in it (a new cause). A project change under the same cause stays the same episode. Leaving the condition (urgency ≤ 0.7, top concern not DANGER, a survival project, or no project) ends it.
- **Alternative:** plain in/out per entity, exactly like `decision_diverged_by_belief` (no cause key). It is simpler, but a second, different danger arriving while the first is still held would not count.

The ticket asks for "one cause, one run of ticks", so I recommend the cause-keyed version. The payload gains `concern_id`, so the episode's cause can be read off the event.

## Step 2: emitter and scorer agree on one meaning

**Option A (recommended): keep the event name and score it as a warning tag.**
- `CognitionScorer` scores `decision_divergence_detected` with a new COGNITION tag, `acted_against_top_danger`, with a negative weight and reason "entity kept a non-survival project while its top concern was DANGER above 0.7". The existing `is_collapse` branch stays as it is (nothing emits `is_collapse` on this event today; noted, not changed).
- Weight: proposed **-2.0** per episode, the same size as the other per-event COGNITION warnings (`zero_knowledge_decision` -2, `goal_lock_no_cognition` -2). The number is for rpg-designer to rule. It needs a new key under COGNITION in `config/simulation_quality/scoring_weights.yaml`. The key must be unique across pillars, because `ScoringWeights._build_flat_index` rejects ambiguous keys.
- COGNITION's `subjective_divergence` key (+5) then has no event that yields it. I keep the key, with a doc note that it is reserved for a real same-region route divergence; INFORMATION's own `subjective_divergence` (+30, on `decision_diverged_by_belief`) is untouched.
- Why A: the event name already says a decision diverged (from the body's own top concern), which is true. Renaming would change the event vocabulary in two emitters, `CognitionScorer.EVENT_TYPES`, 3 test files, `event_type_coverage.md`, two parity entries and stored long-run observations (`docs/simulation_quality/long_run_observations/*.json`, which stay historical), for no gain in meaning.

**Option B: rename and re-score.**
- Rename the event to `acted_against_top_danger` in both emitters, `CognitionScorer.EVENT_TYPES` and the docs, and score it with the same warning tag as A.
- It is clearer to a reader of the raw event log. It costs the churn above, and old run logs replayed through the scorer would no longer score the old name unless a translate entry is added.

## Step 3: the double `CognitionScorer.score` call (scope item 3). Cause found; not a cognition-path defect

- `tools/calibrate_simq.py` runs the engine through `Kernel`. With the default `QUALITY_FEED_MODE=inprocess`, `Kernel.__init__` builds its own in-process `QualityHub` (`src/simulation_quality/wiring.py::build_quality_wiring`), which scores the live events.
- `calibrate_simq` then builds a second hub (`_build_hub`, line 108) and replays `simulation_events.jsonl` through it (`_replay_jsonl_through_hub`).
- That makes two hubs and two scorer instances, and each instance scores each event once. The total is 2N calls for N events.
- Measured with a read-only probe (`/home/vboxuser/hc-cognition/probe/count_calls.py`, simq_routing_test s42, 150 ticks, cpus 0-3, 3G scope): `hub_instances=2`; `decision_divergence_detected` 13 events in the log (13 unique event_ids), 13 calls on each of the 2 CognitionScorer instances. AgencyScorer was 22+22 and InformationScorer 13+13: **every pillar doubles the same way.** It is two instances, not a double dispatch.
- Effect on scorer state: none within a hub. `_omniscience_fired` and `_belief_dormant_fired` are per instance, and each instance sees each event once. The grade comes only from the replay hub.
- The live hub's work is wasted, and it writes its own `quality_report.json` into the engine run directory.
- **Not in the cognition path, so not fixed here.** Routed to you for the SimQ normaliser ticket. A possible fix is that `calibrate_simq` sets `QUALITY_SCORING_DISABLED=1` for its engine run, or passes the replay hub in, but that is that ticket's call.

## Step 4: tests (detail in test_plan.md)

- Shaper: one event for a held condition over N ticks; a new event after leaving and re-entering; a new event when the top DANGER concern id changes (recommended definition); none below the threshold (the existing test stays).
- Rollback extractor path: the same episode cases through `_danger_divergence_events`.
- Run-state: `reset_run_state` clears the danger history; the recorder snapshot round-trips it.
- Scorer: `decision_divergence_detected` without `is_collapse` gives the warning tag with a negative delta, never `subjective_divergence` (acceptance line 3). The collapse cases stay.
- `test_scenario_coverage.py::test_sq21_cognition_owns_decision_divergence_detected` and `test_weights.py`: updated only if they pin the tag or the key set. **This changes RPG test expectations in `tests/simulation_quality/test_cognition_scorer.py:100` (the +subjective_divergence case) and possibly `test_event_shapers_strategy.py:396` and `test_event_extractor_information2.py:264-283` (each tick now emits only once). I tell you before I change them, as asked.**

## Step 5: docs and parity (same change)

- `docs/simulation_quality/quality_scoring_contract.md` §COGNITION: a new row for `acted_against_top_danger`, and the `subjective_divergence` row says it is reserved.
- `docs/simulation_quality/event_type_coverage.md` lines 168 and 278: once per episode, and its meaning.
- `docs/parity_ledger/strategic_cognition.yaml` (the entry at ~3020-3033: the event fires once per episode) and `infrastructure.yaml` INFRA-240 (the rule list) plus the note at ~4744 (the "no dedup gate" sentence gets a dated follow-up line; history is not rewritten).
- `docs/mechanics/04_strategic_cognition.md` does not name the event or the tag (checked); no change.
- Intentional divergence: none expected; the scoring meaning is a fix, recorded in the ticket.

## Step 6: later, heavy (not started)

Re-run before and after on simq_routing_test s42 500t and 1000t and urban_political s123 500t, then propose anchors to rpg-planner for a ruling. The record sets come to you and lead gives the GO per run. Brief A has the heavy slot first. No re-anchor before the fix.

## Not done here

- The three TCK-20261202-SLOW-*-COGNITION-GRADE-UNOWNED tickets are cited only; testing-planner closes them.
- The behaviour half (loop_detected under high danger) belongs to the held cognition rework.
- The known-red entries and their two pins are testing-planner's.

## Questions for you

1. Option A or B, the episode definition (cause-keyed or plain in/out), and the warning weight (-2.0 proposed): your call or rpg-designer's.
2. `config/simulation_quality/scoring_weights.yaml` has no owning domain (`python3 -m tools.sessions.route` says "no domain's owns glob matches this path"). Who approves my edit there?
3. OK to change the test expectations named in Step 4 once you have told rpg-planner?
