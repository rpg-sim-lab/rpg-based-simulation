---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER

## Title
Trust in another body is stored from -1 to 1 starting at 0, but most rules read a missing value as 0.5 on a scale of 0 to 1

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 12; src small; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-28 from rpg-designer's reading for the memory page, confirmed by reading the source; nothing was run.
The writer starts an unknown body at 0.0 and adds to it, clamped to -1..1. Most readers take 0.5 when nothing is stored; two take 0.0. So a first good deed of +0.1 stores 0.1, and those readers now trust the helper LESS than a stranger. Values below zero are read as if the scale began at 0.
Today only the two negative writers run (a companion who abandons the group, a betrayal), so the harm shows as soon as anything raises trust. The disclosure rows S1 and S3 name both halves (owner, 2026-10-18: one trust scale contract for every reader).

## Scope
1. One scale and one starting value for trust, written once and asked by every reader and by the writer. The scale and the value for a stranger are ruled below.
2. Every reader goes through that one place; no reader keeps a default of its own.
3. The rows S1 and S3 of the v1 disclosure are updated in the same PR.

## Out of Scope
- Connecting the writers that raise trust.
- The single record per known body (rpg-designer's memory page, not approved yet). If that is approved first, this ticket becomes its first part.
- S2, the cut repeated every tick of one abandonment.

## Acceptance Criteria
- [x] A first good deed never leaves a body trusted less than a stranger, and a first bad deed never leaves it trusted more: red before, green after, for every reader.
- [x] Real-kernel scene with two kinds: a body betrayed by one and unknown to another treats them differently. Control: no betrayal, no difference.
- [x] A test fails when a reader takes its own default.

## Related Tickets
- TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR (removes other social fields, not trust)
- Overlap scan 2026-12-28 (trust_history, trust scale, trust in open tickets): none.

## Related Docs
- docs/plans/systemic_world/v1_disclosure.md (S1, S2, S3)
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
- Writer: the relationships update (`process_update`).
- Read as 0.5: agreed_task.py, social_contract_scorer.py, evaluators.py, providers.py, services.py, tactical.py, groups.py, appraisal.py.
- Read as 0.0: grief_triggers.py, party_composition.py.

## Assumptions / Open Questions
- RULED by rpg-designer, 2026-12-28: the scale is -1 to 1 and a stranger is 0, "no opinion". A decision that works from 0 to 1 converts in one shared function, (trust + 1) / 2, so a stranger still reads 0.5 in the eight files. For the two files that read 0.0 the plan says for each whether 0 is meant on the stored scale (keep it) or on the 0 to 1 scale (convert it). Thresholds are not retuned.
- A design-fit review is due (one shared contract for many readers).
- Place: before any change that raises trust, and before or with the single record per known body. No place in the present order.

## Durable state, lifecycle and clocks
Existing: the trust history in the social component. No new field.

## Problem
Two scales for one number; the first kind act counts as a loss.

## Approach
One small module holds the stored scale and the conversion to a share; every writer and reader asks it, and a static test refuses any other reader.

## Revert Path
Revert the PR; the stored scale is the one that was already written, so saved numbers keep their meaning.

## Implementation Notes
- Run 1 (plan steps 1 and 2): `src/core/trust.py` is the one home of the scale; both writers and every reader that decides from 0 to 1 ask it. No threshold, weight or data value changed.
- `src/core/trust.py` is cited in `registries/mechanisms.yaml` under `affection_relationship_bonds`.
- The importer now clamps the merged trust to -1..1 (plan decision 2); the evaluator converts a bond's sentiment to the share too (decision 1).
- Run 2, step 3: grief, party composition, campaign grief and both observability paths ask `src/core/trust.py`; `tests/static/test_trust_is_read_in_one_place.py` guards it. No expectation changed.
- Step 4: the scene `test_a_body_asks_the_one_it_trusts_more.py` goes through `run_with_control`; its helpers are imported from the told-place scene. It has not run before the queued check.
- Step 5: ch07 §1 and §2, ch04, the two simulation contracts, divergence 2.334, v1 disclosure S1 and S3. The S1 quote is VERBATIM and is not reworded; the note sits in its "After v1" column. No parity-ledger change (once per milestone).
- Old-code proof (not run): in `evaluators.py` line 139 back to `requester.social.trust_history.get(candidate.id, 0.5)` and line 146 back to `max(trust_score, bond.sentiment)`; in `providers.py` line 147 back to `entity.social.trust_history.get(cand_id, 0.5)`. Expected: `test_the_rescued_body_asks_its_rescuer` red, the betrayal test green.

## Test Summary
- The scene on the old code (host job q1081, new tests laid over the base commit): `test_the_rescued_body_asks_its_rescuer` is red for both kinds, hero and wolf, because the body asks the stranger with the lower id; the betrayal rows are green there, so they guard and do not prove. 4 passed, 2 failed.
- Unit, static and simulation-quality tests on the finished code (host job q1082): 16,978 passed, 90 skipped, 0 failed. It found one new type error (a group member looked up as if it could be missing), repaired by a direct lookup.
- The scenes, architecture and integration tests run on the head with main merged in (host job and the online checks); the pull request names the result.

## Files Changed
- New: `src/core/trust.py`, `tests/unit/core/test_trust.py`, `tests/unit/social/test_trust_scale_contract.py`.
- Writers: `src/systems/social_systems/relationships.py`, `src/domains/campaigns/social_memory.py`.
- Readers: `src/ai/goals/{agreed_task,social_contract_scorer}.py`, `src/systems/social_systems/appraisal.py`, `src/systems/world_systems/groups.py`, `src/engine/tactical.py`, `src/domains/cooperation/{evaluators,providers,services}.py`.
- Restaged tests (`new = 2 x old - 1`): the rows of test_plan.md section 3; one new test in `tests/unit/social/test_social_memory.py`.
- `registries/mechanisms.yaml`.
- Run 2 readers: `src/core/grief_triggers.py`, `src/systems/social_systems/party_composition.py`, `src/domains/campaigns/orchestrator.py`, `src/observability/{extraction,shapers}/social.py`.
- Run 2 tests: `tests/static/test_trust_is_read_in_one_place.py`, `tests/mechanic_scenarios/test_a_body_asks_the_one_it_trusts_more.py`.
- Docs: `docs/mechanics/{04_strategic_cognition,07_social_political_dynamics}.md`, `docs/simulation/social_systems_contract.md`, `docs/simulation/domains/social_memory_contract.md`, `docs/guidelines/intentional_divergences.md`, `docs/plans/systemic_world/v1_disclosure.md`.

## Completion Summary
Trust in another body has one scale (-1 to 1, a stranger at 0) and one home. Every rule that works from 0 to 1 converts it there, so a stranger reads the same everywhere and a first good deed is a gain. A bad deed is read a little milder than before (one abandonment by a stranger was read as -0.25, now as a share of 0.375: divergence 2.334). Nothing raises trust in a normal world yet.
