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
- Context, not a finding of ours (testing-planner via lead, relayed by rpg-planner-ubuntu 12-04): the slow test passed in slow run 47299646558 (12-04) at e12635d26, after 11 reds. e12635d26 equals arm A over src/data/config/calibrate_simq, so A is that green state. That fits 42.108 sitting just inside the 20% band (51.887 x 0.8 = 41.51), while B's 31.599 is outside it.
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

## 6. R0 (kit preflight): VOID, and the checker fix

- R0 ran once under GO #1045 7417375906 from 07cc069b5. Out: `/data/vboxuser/social-score-breakdown/r0/out`, sealed (SHA256SUMS sha256 470bb1fc7b8d4d0f22727c4b108ab4928e6d682b40d47ac7190c344fbf5e8dff). STATUS VOID: kit_preflight gave 1 FAIL of 39, check (f).
- Everything else passed on both trees: the tree checks before and after were EQUAL, and the positive control PASS with problems []. Both trees gave the same numbers at 100 ticks: raw 3324.0, 910 events, D 100, normalized 33.24, add() False 0.
- Cause: check (f) collects script names with `_PY_TOKEN = [\w./${}\-]*\.py\b`. That class has no backslash, so the launcher's heavy-word regex literal `paired\.py` (line 25) yields a bare `.py` token, which matches no manifest file. Every real script the launcher names was in the manifest.
- Fix (rpg-planner-ubuntu ruled (c), lead agreed with binding test conditions: the defect is in the checker, so the launcher stays unchanged): new `kit_preflight.py::names_a_script(basename)`, which check (f) now applies to every token. **The exact rule: the basename minus its trailing `.py` is neither empty nor ends in a backslash.** (`Path(".py").stem` is `".py"`, a dotfile, so pathlib's stem cannot express it.) The rest of (f) is unchanged.
- Tests in `tests/unit/tools/test_kit_preflight.py`:
  - a launcher holding `paired\.py` passes (f);
  - a launcher holding that literal plus the unpinned real scripts `foo.py` and `./x/bar.py` FAILs, naming exactly `['bar.py', 'foo.py']` and no bare `.py`;
  - the rule is tested directly (`foo.py`, `bar.py`, `step_probe.py`, `a.py` are scripts; `.py` and `paired\.py` are not);
  - the existing cases are unchanged.
  The file plus the kit test: 35 passed, 1 skipped (the pre-existing skip). Negative control: the old logic gives `['.py', 'step_probe.py']` on the first launcher text, a FAIL. The change rides in this ticket's PR.
- R0 stays VOID as sealed. The re-run is R0b under its own GO, in a fresh root `/data/vboxuser/social-score-breakdown-r0b`.

## 7. R1: the two 1000-tick arms, and the joint reading

- R1 ran once under GO #1045 7418012548 at 99e83cfb6. STATUS OK; tree checks EQUAL before and after; seal `/data/vboxuser/social-score-breakdown-r1/r1/out/SHA256SUMS`, sha256 ef73c43cd12ed5af595caa2c54ed30cdc4e22f69e8199b854235564c2920d60f (all 53 entries verify). Breakdown copy: `r1_breakdown.md`.
- Positive control PASS on both arms. Expected values: A 42.107604 vs 42.108 PASS; B 31.599 vs 31.599 PASS.
- Normaliser: raw A 29349 / B 31599; last SOCIAL tick A 697 / B 1000; D A 697 / B 1000.
- Read-only follow-up reads of the sealed engine logs (outputs `quiet_read.txt`, `coop_link_read.txt`, `coop_decision_read.txt`; scripts kept as `*.py.txt`): A's world keeps running after t697 (14-16 active entities per bin, no deaths after the t300s in either arm). A's open contracts reach 0 by t699; B's never do.
- Joint reading (with rpg-designer-ubuntu), sent to rpg-planner-ubuntu: the SOCIAL drop is the normaliser, not a social loss. Both arms grade S. B earns +7.7% raw and runs to t1000. By design (TCK-20260702-SIMQ-UPLIFT-GRADE-DECAY) D ignores silence after a pillar's last event, so A's stop at t697 raises its value (it would be 29.349 over the whole run). Whether SOCIAL needs another denominator is the SimQ owner's question. No anchor or test change proposed.
- Mechanism of A's stop: `src/domains/cooperation/phase.py:133` evaluates an entity only if it has help needs, a group or a pending incoming offer. A's contracts close (last offer t598, last completion t697) and none reopen. "Help needs empty" is inferred, not logged.
- Open: why A stops offering after t598 (untested hypothesis: expected pay = 10 x level, appraisal.py:140; plus A's 96 decision_divergence_detected rows in t600-697). That would need its own record set and GO.
- SOLO finding (mine, added after the joint read; the designer has since read it and confirmed it on main): 78% of cooperation_event rows are SOLO decisions (A 5056/6447, B 5129/6682). `phase.py:203-210` writes `last_cooperation_decision` for every evaluated entity whatever posture it chose; `event_shapers.py:821-829` emits cooperation_event with `payload.decision`; `scorers/social.py` gives +4 `cooperation_active` to every one, with the reason "cooperation event (joint task or help accepted)", which is wrong for SOLO and DEFER_NO_PARTNER. The designer's nuances:
  - A SOLO decision is still social engagement weighed and declined, since an entity is evaluated only with help needs, a group or an incoming offer. The defect is the +4 "help accepted" on a decision to go alone, not that the event exists. How to weight postures is for the SimQ owner.
  - It does not change the A-vs-B reading: the SOLO share is the same in both arms (78% / 77%), so it inflates both raw scores alike and does not explain the drop.
- Evidence in this staging dir (copies; the originals are under the sealed R1 out dir, seal ef73c43cd12ed5af595caa2c54ed30cdc4e22f69e8199b854235564c2920d60f, or were written read-only from it), sha256:
  - `r1_breakdown.md` 0612cf1162d66e8db42322540934474bc6886fefd9ae5924221e37b20a9ca2d3
  - `quiet_read.txt` 2fea057450bbb2494acb78da9344ac5e18acaf0505d5bbdd75d9b00f13b0667f
  - `coop_link_read.txt` 5302377ecc80a0c09ca44140d0ab843253cd9c6c6b8d51c084d65526705dfb33
  - `coop_decision_read.txt` a4ffea912dbfcb5a69076a19fe74b5bdd64b7ee3337283a115be7047b6692546
  - `social_quiet_read.py.txt` 86d4294448a84ebfe6596c5a7ef42c9fab7b1924b4a5e7c266166e01960c173a
  - `coop_link_read.py.txt` f09e9b0f5c61b21f7e26eb0277ac4144e8e15ed49e7110a14133d5e0ed6da35b
  - `coop_decision_read.py.txt` 187a4b47f4df939f693ede0d6445be7d0fb4a59191a994b47c4d7cabd124f831
