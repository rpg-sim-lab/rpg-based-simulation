---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH

## Title
A guild hall and a membership record, joined, left and closed at death (item 8 stages 8b + JOIN/C1)

## Status
OPEN (parked WIP, 2026-12-21: host wind-down; code steps 1-4 committed, rest not started; see Implementation Notes)

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 30; src 300-600; layers 4

## Request Summary
This is a child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. It covers stage 8b (the guild record and the guild hall content) and stage JOIN/C1 (joining and leaving as their own unflagged step), in one PR as the plan requires: a record without its join writer would be durable state with no lifecycle. The design is the kernel spec `docs/plans/systemic_world/m1_kernel_spec_item_8.md` §3 point 5. The steps, files, do-not-touch lists, tests and docs are in the parent's `plan.md` sections "8b" and "JOIN/C1". This ticket does not restate them.

## Scope
- 8b steps 1-5 as in plan.md: GuildMembership/GuildState, the durability plumbing, all-membership lookups, the guild hall catalog entry and module content (one per world with the hall seeded at compile), and the shaped presenter.
- JOIN/C1 steps 1-4 as in plan.md:
  - Step 1, the join scorer, and step 3, the leave decision, follow owner Q1 = A (#1093 7740529631). Adventurer-family occupations declare a guild affinity as a typed content field, for example `guild_affinity: <guild hall catalog id>` on the occupation in `roles.yaml`, checked by the content validator. The scorer scores joining against the subject's other goals from that declared affinity, never from an occupation or role id. The starting trio are NOT pre-seeded as members.
  - Leaving follows loss of that occupation and needs no permission (ORG-05). Q2 = A is ruled (#634 7740252357): 8c lifts the CITIZEN gate (`occupation_change_scorer.py:33`) for adventurer-family occupations. Until 8c lands an adventurer cannot lose its occupation, so the leave half of step 3 WAITS ON 8C, which lands after the re-anchor and R3a. In this PR the LEAVE update, ApplyPath's LEFT closure and their tests are built and proven by unit tests (`test_leave_closes_with_left`). Live leave traffic starts when 8c merges; 8c's PR wires and measures it.
- Which occupations form the adventurer family: the 4-occupation reading confirmed in #634 7740252357 (hero, mage, hunter, shaman; `roles.yaml` :9, :126, :180, :189). The affinity is declared per occupation and never hardcoded.
- Ordering, refusals and the single writer exactly as in plan.md "Other writers to `AuthoritativeState.guilds`".

## Out of Scope
- `GuildNeedScorer`, `GuildVisitPhase`, `GuildAction.visit` and the quest flag at `pipeline.py:374` (C1: the quest visit is unchanged).
- `ClanState`.
- Any gift or privilege from membership (Q3: the guild gives nothing).
- `grade_anchors.json` and `tests/simulation_quality/**` before the ONE re-anchor merges.
- Stages 8a, 8c, 8d and 8e.

## Acceptance Criteria
- Module worlds have exactly one guild with its hall (G7: urban_political 1, crowded_frontier 1, frontier_living_world 0). Other worlds have none.
- Membership is typed durable state with join, leave and death closure. Only ApplyPath writes it. It round-trips through checkpoints, older checkpoints load with `{}`, and lookups return every membership sorted by guild id.
- Joins happen with the quest flag OFF (leave traffic from 8c on), from a declared occupation affinity, through typed GuildUpdates.
- Every test named under 8b and JOIN/C1 in plan.md and test_plan.md passes, and `test_guild_visit_phase.py` and `test_guild_need_scorer.py` stay green and unedited.
- Docs as in plan.md: ch07 :300/:302, ORG-05 implemented, `docs/core/state.md`, the `authoritative_pipeline.md` row, a regenerated `phase_inventory.md`, the `scorers.py` docstring, and a new parity row in `social_narrative.yaml`.
- Not run-neutral. Measure at the decision-76 floor (3 worlds × 5 seeds × 5000 ticks per arm, plus every world holding an affected known entry). Re-pin the 9 module worlds' SimQ cells with attribution, AFTER the ONE re-anchor.

## Related Tickets
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (parent)
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (merge gate)
- TCK-20261028-CURRENT-PROJECT-CLEARED-WITHOUT-ENDING-LEAVES-ORPHANED-ACTIVE-RECORDS (complete the project, never clear it)
- TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION (8a0, merged in #1141)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md §3 point 5
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/{plan,investigation,test_plan}.md
- docs/mechanics/07_social_political_dynamics.md; docs/world_rules organizations (ORG-05)

## Related Stored Artifacts
- none

## Related Code Areas
- src/core/state.py, src/core/update_models/world.py, src/core/updates.py, src/engine/apply.py, checkpoint.py, checkpoint_fields.py, executor.py, worker_protocol.py
- src/ai/goals/, src/engine/pipeline_phases/, src/engine/pipeline.py, src/engine/access_audit/declarations.py
- data/content/world/buildings.yaml, data/content/world_modules/hero_adventurers.yaml, roles.yaml, src/worldbuilding/compiler.py
- src/api/presenters/, src/api/schemas.py

## Assumptions / Open Questions
- The field name and shape of the affinity are the implementer's choice. It must be typed, validated and declared per occupation.
- Gate: code may be written now (owner go relayed by lead, 2026-12-16: no pytest/mypy before the re-anchor seal). The PR merges only after the ONE re-anchor, with its own attributed re-pin.
- 8b must land before 8d, because both edit hero_adventurers.yaml.

## Durable state, lifecycle and clocks
- `AuthoritativeState.guilds: Dict[str, GuildState]`.
- A record is created by a JOIN at the hall (joined_tick) and closed by a LEAVE (ended_by=LEFT, left_tick) or by death in the death tick (ended_by=DEATH). DISSOLVED is reserved.
- It is written only by ApplyPath, in checkpoint digests, and inspected through the shaped guild view.

## Problem
There is no guild record: the hero "guild" is a role label and a faction bucket, not membership a person chooses.

## Approach
A clan-shaped typed record, a hall in module content, and an unflagged join/leave/death lifecycle driven by a declared occupation affinity, per plan.md 8b and JOIN/C1.

## Revert Path
Revert the PR. Old checkpoints carry no guilds field, and the field rule fills it with `{}`, so the revert is load-safe.

## Implementation Notes

**Parked 2026-12-21 for the ubuntu host wind-down (owner decision #1093 7898379701). Merged main: 70eaba6e2 (head 636a5cdb4 on this branch).**

Done (committed, 8b steps 1-4): `GuildState` and `GuildMembership` records, the `GuildUpdate` plumbing through `src/core/updates.py`, `update_models/world.py`, `apply.py`, `executor.py`, `worker_protocol.py`, checkpoint field rules (the pin keeps main's two area rows and this branch's `guilds` row), world-assembly context/models/resolver fields, a compiler hook, and the guild hall content.

Not done: moving guild seeding out of `WorldCompiler.compile` into a module-level helper (planner brief: raise no code-health ceiling; compile 503 lines, class 596, complexity 143; run `make code-health` after the merge and after the extraction and report the three numbers); JOIN/C1; the presenter; docs and the parity ledger; the tests (including the resolver-fallback no-change test); naming every world whose digest changes and why; the next free divergence number (2.279 is taken by R3a; check main at merge time); the `@slow` run of every touched domain (at least tests/mechanic_scenarios); closing the ticket; the PR.

The acceptance-criteria measurement has NOT run: no decision-76 floor measurement and no re-pin of the 9 module worlds' SimQ cells. Planner's order for it: finish code first; CONTROL = the main commit this branch last merged (merge main first if R3a #1185 has landed); two arms of 3 worlds x 5 seeds x 5000 ticks plus every world holding an affected known entry; pin only the 8B-minus-CONTROL moves; completeness check from out/cells/*/cell.json (137-style count); tell the planner the world list, seeds, root dirs and wall time before launching. Kit: branch `evidence/r3a-simq-repin-kit` (0ac83f2f3) with the scripts `r3a-two-arms-2.sh`, `r3a-check.py`, `r3a-attribution.py` as templates.

## Test Summary

## Files Changed

## Completion Summary
