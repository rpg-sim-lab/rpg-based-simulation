---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION

## Title
Every body built in src states its role and faction, and a carry-forward record without them is refused (item 8 stage 8a0)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 12; src 1-150; layers 3

## Request Summary
A stage of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (item 8), filed as its own child ticket by rpg-planner-ubuntu on 2026-12-16 so that the stage's PR closes a completed ticket (delivery_process.md, "PR size"). The parent stays open until its last stage. Spec: the parent's plan.md, section 8a0. Rulings: #634 7739331577, #634 7740252357.

## Scope
Plan section 8a0 steps 1-4: the static guard in tests/static with an empty allowlist; role and faction stated at every src builder with today's values; EntityCarryForward.from_dict refuses a missing key; comment and docs/core/entities.md lines. Default values unchanged.

## Out of Scope
Every other item 8 stage; see the parent plan's Dependency Map.

## Acceptance Criteria
- tests/static/test_src_builders_state_role_and_faction.py green with an empty allowlist.
- from_dict refuses a record without role or faction, naming the record and the key.
- Run-neutral: certification scenario and gate-world t0 images hash-equal before and after (kit evidence/item8-8a0-identity-hash-kit 40587db53).
- The 0 default is not removed.

## Related Tickets
- Parent: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/ (plan.md section 8a0, investigation.md, test_plan.md)

## Related Code Areas
src/certification/scenarios.py, src/domains/campaigns/, src/testing/scenario_runner.py, src/observability/readiness/harness.py, src/core/state.py

## Assumptions / Open Questions
None beyond the parent's.

## Durable state, lifecycle and clocks
No new durable state. from_dict now refuses a legacy dict missing two keys that to_dict always writes.

## Problem
Bodies built in src rely on the IdentityComponent default (role 0 = HERO, faction 0 = HERO_GUILD), so the later removal of that default would silently change them.

## Approach
State the default's values at every src builder, guard it statically, refuse at from_dict.

## Revert Path
Revert the PR. The stage is run-neutral, so nothing downstream depends on it before the next stage.

## Implementation Notes
Hand-orchestrated, standard tier. Written at close from records. Staging artifacts: `agent-working/staging_artifacts/TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION/`.
2026-12-16 pushed 1bb36d42d and kit 40587db53 by rpg-planner-ubuntu under #1045 7580614369.
The guard excludes `src/core/builder.py` (the file that defines the default) and checks a factory that returns an unbuilt builder at its callers; both are structural rules, the allowlist stays empty.
## Test Summary
New: 13 tests pass (static guard 5, carry-forward 3, certification builders 2, gate-world t0 3). tests/unit/domains/campaigns 197; tests/architecture 273; tests/unit/worldassembly, worldbuilding, certification 627; tests/tools in 8 pieces, 7 green and piece 2 hit MemoryError under the 3 GB scope (test_generate_retro.py alone: 196 passed on this branch and on main 9e5e06b1d); tests/unit/observability 1394 passed, test_phase9_mining hit a DuckDB out-of-memory error in the full run and passes alone; paths guard 11 passed; mypy gate and lint-imports green; code-health leaves only report-only jscpd duplicates in untouched files. Run-neutral: certification and gate-world t0 images byte-equal (kit 40587db53, sha256 4b946860badd4ca3c4ceee3660546d88399f6cd25f559efa22a8a26841ec2668); no kernel run.
Fix round on PR #1141 (planner review 7743276521): guard now fails on a factory returning an unbuilt builder outside `_STARTS`, on `EntityState(...)` without `identity=`, and scans class bodies; each rule has a positive-control test (guard file 10 tests, up from 5, including a bad module written to tmp_path and scanned from disk); carry-forward test asserts the error type, record id and key name exactly; t0 test anchors `data/worlds` to the repo root. tests/static plus the two touched tests: 207 passed. Known and unchanged: from another cwd the t0 test still fails inside `src/content/perception_settings.py`, which reads `data/content` relative to the cwd (not this test's path).

## Files Changed
src/certification/scenarios.py, src/core/state.py (comments), src/domains/campaigns/runner.py, src/domains/campaigns/state.py, src/observability/readiness/harness.py, src/testing/scenario_runner.py, docs/core/entities.md, tests/static/test_src_builders_state_role_and_faction.py, tests/unit/domains/campaigns/test_entity_carry_forward_states_role_and_faction.py, tests/unit/domains/campaigns/test_campaign_state.py, tests/certification/test_scenario_bodies_state_role_and_faction.py, tests/integration/worldassembly/test_identity_defaults_unchanged_at_t0.py.

## Completion Summary
Every src body builder states its role and faction with today's value, a static guard with an empty allowlist keeps it so, and `EntityCarryForward.from_dict` refuses a record without them. No default value changed. The parent ticket stays open at 8a0. Scratch data under /data/vboxuser/8a0-tmp is the implementer's; deletion is logged when done.
