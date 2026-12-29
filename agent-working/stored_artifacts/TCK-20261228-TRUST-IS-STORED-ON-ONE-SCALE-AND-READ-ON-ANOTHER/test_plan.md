---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER
artifact_type: test_plan
date: 2026-12-29
tags: [social, cooperation]
---

# Test Plan

Nothing here has been run. Expected values are worked out from the source.

## 1. New unit tests
**`tests/unit/core/test_trust.py`**, the module alone:
- stranger 0.0 stored and 0.5 as a share; `known_ids` lacks a stranger, holds a body with a stored 0, and keeps the record's order;
- `as_share` of -1, 0, 0.1, 1 gives 0, 0.5, 0.55, 1;
- `regard_in` takes the bond when there is one, also a negative one, else trust;
- `moved` adds and clamps at both ends;
- no function in the module has a default argument (`inspect.signature`).

**`tests/unit/social/test_trust_scale_contract.py`**, acceptance criterion 1. One table row per reader: a callable that takes a stored value or `None` (stranger) and returns a number in which higher means trusted more.

| Reader | Number returned |
|---|---|
| agreed task | utility of `AgreedTaskScorer.score` |
| social contract | raw score for one LOAN |
| partner fit | `trust_score` and `fit_score` of the report |
| candidate provider | `trust_score` of a body in range; separately, a body out of range is kept or not |
| objective alignment | 1 when the member does not drift |
| cohesion | 1 when the member does not abandon |
| contract appraisal | rank of the result of a TEAM_UP offer: accepted 1, refused 0 |
| recruitment cost | minus the cost |
| group objective | 1 when the directive reaches the member |
| shared target | 1 when the member picks the leader's target over a slightly nearer one |
| grief | strength, 0 without a trigger |
| campaign grief | strength, 0 without a trigger |
| party composition | `score_trust_bonds` |

Assert for every row `f(0.1) >= f(None)` and `f(-0.1) <= f(None)`. For the readers that return a graded number also assert `>` and `<`. For the TEAM_UP row give the source a public reputation at which a stranger is accepted (public 1.3: 0.455 + 0.15 = 0.605); a stored 0.1 must be accepted too.

Red before: the good-deed assertion for the ten share readers. Green before and after: all bad-deed assertions, and the three stored-scale readers. Say so in the file's docstring.

**`tests/unit/social/test_social_memory.py`**: one new test, an import on top of existing trust stops at 1.0 and at -1.0.

## 2. The guard: `tests/static/test_trust_is_read_in_one_place.py`
Acceptance criterion 3. Parse every `src/**/*.py` except the owner `src/core/trust.py` with `ast`. Report `file:line` for every read (`Load`) of an attribute named `trust_history` or `relationship_scores`, and every `getattr` with either name, **outside this closed list** of places that copy or walk the whole record:

| File | Function |
|---|---|
| `src/systems/social_systems/relationships.py` | `RelationshipService.process_update`, `RelationshipService.prune_low_salience` |
| `src/core/canonical_strata.py` | `social_canonical_dict` |
| `src/api/presenters/state_presenter.py` | `StatePresenter.present_entity` |
| `src/domains/campaigns/social_memory.py` | `SocialMemoryRecord.to_dict`, `SocialMemoryDecay.apply_decay`, `SocialMemoryExporter.export`, `SocialMemoryImporter.apply` |
| `src/domains/campaigns/plan_revision.py` | `PlanRevisionService.detect_and_revise` |
| `src/systems/social_systems/consequence_events.py` | `evaluate_social_consequence` |

One more read is allowed anywhere: as an argument of `stored_trust(...)` (`CampaignOrchestrator._advance_grief_urgencies`). A list entry whose function no longer reads the record fails the test, so the list cannot go stale. The builder passes a dict key and `src/core/models/social.py` declares the field; neither is an attribute read.

Self-test on source strings. Each of these is reported when it stands in an unlisted function:
- `e.social.trust_history.get(x, 0.5)`;
- `getattr(e.social, "trust_history", {}).get(x, 0.0)`;
- a `for` over `e.social.trust_history.items()`;
- `scores = rec.relationship_scores; scores.get(x, 0.0)`;
- `dict(e.social.trust_history).get(x, 0.5)`;
- `{k: v for k, v in e.social.trust_history.items() if v > 0.7}`.

`stored_trust(rec.relationship_scores, x)` is not reported, and neither is a read in a listed function.

Limits, stated in the docstring: a default written around `known_ids` is not seen (`trust_in(e, x) if x in known_ids(e) else 0.5`), nor one inside a listed function.

## 3. Existing tests to restage
These wrote a 0..1 number into the stored field. Use `new = 2 x old - 1`, so each test keeps its meaning and its expected result. Read each test before the edit.

| Test | Stored value now | Becomes |
|---|---|---|
| `tests/unit/ai/goals/test_agreed_task_scorer.py`, row `{ASKER: 0.8}` expecting 0.8 | 0.8 | 0.6 |
| `tests/unit/ai/goals/test_social_contract_goal_scorer.py`, expecting raw 2.2 and 2.3 | 0.8 / 0.9 as found | 0.6 / 0.8 |
| `tests/unit/strategic/test_social_contract_materialization.py`, expecting 2.2 | 0.8 | 0.6 |
| the same file, low urgency | 0.3 | -0.4 |
| `tests/unit/social/test_recruitment.py`, cost 150 | 0.0 | -1.0 |
| the same file, `{2: 0.2}` | 0.2 | -0.6 |
| `tests/unit/social/test_betrayal_consequence.py:109` | 0.2 | -0.6 |
| `tests/unit/strategic/test_strategic_social_contracts.py:101` | 0.1 | -0.8 |
| `tests/unit/social/test_social_lifecycle.py:80` | 0.1 | -0.8 |
| `tests/unit/domains/cooperation/test_partner_fit_evaluator.py`, report 0.95 | 0.95 | 0.9 |
| the same file, 0.5 with grudge 0.4 | 0.5 | 0.0 |
| `tests/unit/domains/cooperation/test_partner_candidate_provider.py:40` | 0.2 | -0.6 |
| `tests/integration/scenarios/test_social_cooperation_scenarios.py:92` | 0.1 | -0.8 |

`tests/unit/domains/cooperation/test_candidate_index_differential.py`: the old reference reads the field at two places; both become `(entity.social.trust_history.get(cand_id, 0.0) + 1.0) / 2.0`. Write it out there and do not import the module, or the test compares the code with itself. The random choices `[0.2, 0.5, 0.7, 0.71, 0.9]` become `[-0.6, 0.0, 0.4, 0.42, 0.8]`.

If float rounding breaks an exact `==`, use `pytest.approx`.

Expected green with no edit: `test_grief_triggers`, `test_grief_trigger_drain`, `test_grief_urgency`, `test_mid_episode_grief_trigger`, `test_party_composition`, `test_relationships`, `test_plan_revision`, the observability tests, `test_canonical_digest_equals_reference`, `test_party_objective_alignment`, `test_told_task`, `test_cooperation_pipeline_phase`, `test_p1_semantic_hardening`, `test_recruit_moves_no_gold`. A red one here is a finding: stop and look, do not restage.

## 4. The scene: `tests/mechanic_scenarios/test_a_body_asks_the_one_it_trusts_more.py`
Real kernel, default flags, by day, seed 42, kinds `HERO` and `wolf`, through `run_with_control`. Take the body, errand and region set-up from `test_a_helper_walks_to_the_told_place.py`.

**World.** The asker, id 1, at (5, 5) with 20 of 100 health and an errand to (18, 18). Two healthy helpers of the asker's kind: id 2 at (18, 5) and id 3 at (5, 18). Each stands 13 tiles from the asker and 13 from the place, with the same food. One region, bounds (0, 0, 60, 60). `tick=1`, `world_time=DAY_WORLD_TIME`.

**Staging of the past.** Change only the asker's `social`, before the first tick, with the real writers:
- betrayal by B: `RelationshipService.process_update(asker.social, SocialAppraisalSystem.process_betrayal(asker, B, salience=0.8, current_tick=0)[0])`;
- a rescue by G: `process_update` with the trust change the learning service gives for "rescue" (+0.22).

**Observe.** The target of the asker's first recruitment contract, the tick it appears, and the bodies the asker ever asked. Run until the errand's help is agreed, 40 ticks at most.

**`check_setup`, both arms.** Both helpers can be told (`can_be_told`), both are 13 tiles away, neither is hostile to the asker, and the arms differ in the asker's `social` only.

| Test | Treatment | Control | Before the fix |
|---|---|---|---|
| `test_the_betrayed_body_asks_the_stranger`, kinds x betrayer 2 and 3 | asks the other one, never the betrayer | no betrayal: always asks 2, whichever id is called the betrayer | green too |
| `test_the_rescued_body_asks_its_rescuer`, kinds, rescuer 3 | asks 3 | no rescue: asks 2 | **red**: 0.22 loses to the stranger's 0.5 |

With equal helpers the lower id is asked, so the control shows "no difference": the choice does not follow who is called the betrayer. The rescuer must be id 3; id 2 would be asked anyway.

The rescue adds 0.11 x 0.35 = 0.0385 to the fit. Differing objectives of the helpers weigh more than that, so the first ask must come while both helpers are alike. Assert that the first ask happens at the same tick in both arms. If the helpers already differ at that tick, give both the same starting state; do not raise the rescue amount.

## 5. Folders for the final check
`tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools`, `tests/static`, `tests/simulation_quality`, the `@slow` tests of cooperation and social, and from `tests/architecture` the boundary, tuning-literal and social-write-path tests. Changed simulation-quality anchors are reported with their before and after, never re-pinned by the worker.
