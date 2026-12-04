---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
artifact_type: investigation
tags: [regression]
---

# Investigation: why urban_political s42 1000t SOCIAL falls when fight XP lands

Scope of this step (dispatch, owner #1045 7417082241 item (2), first step of 7410894649 B5): a per-rule SOCIAL breakdown, arm A 6021160c4 vs arm B 183db2e9c.
Read-only so far: nothing has run. Everything below is from reading code and records at 183db2e9c.

## 1. How the test builds the score

`tests/unit/worldassembly/test_corpus_diversity.py:888` `test_urban_political_seed42_1000t_social_grade_stability`:

- profile `urban_political` (`config/simulation_quality/profiles/urban_political.yaml`: SOCIAL pillar weight 1.5, `ENABLE_SOCIAL_COOPERATION: "ON"`); feature flags from that profile.
- `n_trials = 1`. One `tools/calibrate_simq.py::_run_engine("urban_political", 42, 1000, extra_flags=..., audit_mode=True)` (default `entity_count=10`). The docstring's 3/9-trial text predates
  TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE. Under audit_mode the run is deterministic: one trial.
- The run's `simulation_events.jsonl` is replayed through a fresh hub (`_build_hub`, `_replay_jsonl_through_hub`), and `hub.get_quality_report().pillars["SOCIAL"]` is read.
- Pass: the grade is within ±1 of the anchor's grade, and the score is within `_within_score_tolerance` (the wider of abs_floor 0.05 and 20% of the anchor).
  Anchor `tests/simulation_quality/fixtures/grade_anchors.json` `urban_political_seed42_1000t.SOCIAL` = S / 51.887. The fixture was last touched by 346c2dc78 (#955). The value comes from the TCK-20261014 re-anchor, which moved 37.708 to 51.887 (`stored_artifacts/TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1/reanchor_table.tsv:188`).

## 2. How SOCIAL turns records into normalized_score

- `src/simulation_quality/scorers/social.py`: one fixed-weight record per event. There is no payload weighting except two cases: `reputation_delta` scores only when `|delta| > 0.5`, and the one-shot `all_flat` / `cooperation_dormant` records.
  `contract_offer_created` is NOT scored (it is counted for context only, `return None`).
- Weights (`config/simulation_quality/scoring_weights.yaml`, SOCIAL; the urban profile overrides no SOCIAL rule weight, only the pillar weight):

| tag (event) | delta |
|---|---|
| cooperation_active (cooperation_event) | +4.0 |
| cooperation_dormant (one-shot) | -15.0 |
| group_forming (group_joined) | +2.0 |
| group_enforcement (group_expelled) | +1.0 |
| negotiation_active (contract_offer_accepted) | +2.0 |
| contract_honored (contract_milestone_completed) | +3.0 |
| contract_complete (contract_completed) | +6.0 |
| contract_broken (contract_lapsed) | -3.0 |
| offer_dead (contract_expired_offer) | -1.0 |
| reputation_shifting (reputation_delta, abs > 0.5) | +2.0 |
| reputation_flat (one-shot) | -10.0 |
| relationship_depth (social_memory_created) | +2.0 |
| grief_urgency (grief_urgency_triggered) | +3.0 |
| nemesis_relation (nemesis_relation_formed) | +3.0 |

- `src/simulation_quality/pillar_accumulator.py::add`: each record is counted once per `event_id`, so a redelivery adds nothing. `raw_score += delta`, `event_count += 1`, and `last_event_tick = max(...)`.
- `src/simulation_quality/quality_report.py::QualityReportBuilder.build`: `normalized_score = raw_score / D`, where `D = max(tick // 4, last_event_tick)` if `last_event_tick > 0`, else `tick`.
  It is None below the pillar's min_events. **So the normaliser inputs are `raw_score`, `event_count`, `last_event_tick` and the final `tick`.** A change in when the last SOCIAL event happens moves
  the score with no change in raw_score. The kit records `D` for that reason.
- The SOCIAL pillar weight (1.5) only enters the overall weighted score. It does not enter SOCIAL's own normalized_score.

## 3. Where 42.108 / 31.599 / 51.887 come from

- 51.887: the anchor (section 1).
- 42.108 and 31.599: S9 #1045 7410034753 (lead-planner-u24, 12-04), `chain_fight_xp_shape_urban_grade_read.sh`. It was one audit_mode run each (the test's own one trial), on fresh
  archives of **main e12635d26** and **fight-XP branch 36b66b4f6**. Main gave 42.108 and the branch 31.599 (the branch result is also restated in 7410034753 item 1).
  The read's output json is in `/mnt/data2/rpg-measure/fightxp-shape/`, which I have not opened (it is u24's host).
- Those are NOT the dispatched arms, so I checked whether they are equivalent:
  - `git diff e12635d26 6021160c4 -- src data config tools/calibrate_simq.py` is empty, and e12635d26 is an ancestor of A.
  - `git diff 36b66b4f6 183db2e9c -- src data config tools/calibrate_simq.py` is empty (36b66b4f6 is a #1061 branch commit, fetched by full sha).
  - So, if the run is deterministic as audit_mode claims, **arm A must give exactly 42.108 and arm B exactly 31.599**. That is the positive control's target. Any gap is reported, not explained away.
- Contract counts already on record (fight-XP ticket Test Summary, same read): offers 378 to 448, accepted 207 to 290, completed 207 to 274, expired 171 to 158. Milestones and lapses are not stated.

## 4. Arithmetic the table must settle (not a verdict)

If `D` is close to 1000 in both arms, raw_score is about 42,100 (A) and 31,600 (B): a drop of about 10,500 raw.
The recorded contract moves add about +580 raw on B (+83 accepted x 2, +67 completed x 6, and 13 fewer expired x 1; milestones unknown).
So either other tags fall by roughly 11,000 raw (cooperation_active at +4 and relationship_depth / reputation_shifting at +2 are the high-volume candidates), or `D` differs between the arms.
The table answers which. Neither is assumed.

## 5. Arms

- A 6021160c4: main just before #1061.
- B 183db2e9c: main now.
- The planner checked, and I confirmed with `git diff --stat 6021160c4 183db2e9c -- src data config`, that they differ only by #1061's 5 files: progression_settings, schema, `src/progression/combat_xp.py` and `src/core/update_models/resources.py`. The scorer, weights, profile and `tools/calibrate_simq.py` are identical in both.
