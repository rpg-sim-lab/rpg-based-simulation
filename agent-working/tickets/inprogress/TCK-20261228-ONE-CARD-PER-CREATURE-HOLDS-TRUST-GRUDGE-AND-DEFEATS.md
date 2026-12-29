---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS
phase: inprogress
date: 2026-12-28
tags: []
---

# TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS

## Title
What a creature thinks of another stands on one card

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 20; src 150-300; layers 3

## Request Summary
Part 3b of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Memory design v2, step 2a (#1093 8138663775). Trust, grudge, feelings, defeats and sworn enemies stand in separate records today.

## Scope
1. One card per creature: trust, grudge, how well I know it, how often it beat me, what it is to me; when last renewed. ("How sure and from whom" comes with the telling step, which gives it a writer and a reader.)
2. The same numbers are read by the same decisions, through one read function; nothing else walks through the store.
3. Limit 16, the same for every kind, one row in data. The weakest goes first. Family and sworn enemies are not pushed out by strangers.
4. The old records go in the same change; an old checkpoint loads and keeps what it held.

## Out of Scope
Fading (step 3), the strength estimate (3c), telling others about creatures, any little case without visible value in the simulation (owner, 8138663775).

## Acceptance Criteria
- Two neighbours after a blow: the same decisions as before the change while no more than 16 creatures are known.
- No memory record is left without a limit, a writer and a decision that reads it.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261229-A-LONG-FEUD-MAKES-A-SWORN-ENEMY (its own PR right after this one)
- TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER (goes first)
- TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM (its record of beliefs becomes this card)

## Related Docs
docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS/

## Related Code Areas
src/core/cognition.py; the social and strategic records and their readers (list at the plan)

## Assumptions / Open Questions

- The choice of a partner takes the higher of trust and feeling, so a body with a bad feeling toward another still counts it as neutral there. That changes behaviour and is its own small ticket after this one: TCK-20261229-A-BAD-FEELING-LOWERS-A-PARTNERS-TRUST (rpg-planner, 2026-12-29). Here the choice stays as it is.
The decisions are at the end of the plan: how the weakest is ranked, and that "how sure and from whom" waits for the telling step.
The later "told beliefs" acceptance value 0.3 must say which scale it is on: a stranger passes on the share (0.5) and fails on the stored scale (0).

## Durable state, lifecycle and clocks
A new durable record that replaces the present ones: one owner module, written on a change only, a renewal at most every 50 ticks, limit in data. Needs the design-fit review on the plan.

## Problem
Eight records speak of one creature, some without a limit, and no decision sees them together.

## Approach
Plan with a table of every present writer and reader first.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
- Steps 1 and 2 of the plan are built: the settings row; `CreatureCard`, `card_of` and `cards_of` over the old records, and the engine's and systems' readers. Choices are in plan.md, "As built, steps 1 and 2".
- Step 3 is built: the domains' and output readers, the dead reads gone (`fam`, `PartnerCandidate.relationship_score`), the fence renamed to `test_creature_cards_are_read_in_one_place.py`.
- Steps 4 and 5 are built: `tests/helpers` and `tests/unit/social` build and read cards. Kept on the old names until step 9: the `check_nemesis_promotion` tests (and the `grudge_history` keyword of `make_entity` for them), the `familiarity_delta` test, the `SocialBond` tests and the canonical-dict read of the refusal count.
- Step 6 is built: the unit tests of `domains`, `strategic`, `ai`, `cognition` and `tactical` build and read cards; no old record name is set or read there.
- Step 7 is built: the unit tests of `core`, `engine`, `combat`, `kernel`, `world`, `progression`, `observability` and `resource` build and read cards. Kept on the old names until step 9: the hash and checkpoint tests.
- Step 8 is built: the integration, scene, perf and simulation quality tests build and read cards. Kept on the old names until step 9: `test_import_compatibility.py` (`SocialBond`) and the `check_nemesis_promotion` corpus test.
- Step 9 is written (b8ebc8b282): `SocialComponent.cards` is the stored record, proof digest v7, old checkpoints are converted. Open until check q1214 is read and the v7 fixture digest is pinned in `test_proof_digest_contract.py`.
- Steps 10 and 12 are built: the limit of 16 with the family mark and the tick on every naming update, and the scene. Choices are in plan.md, "As built, step 10" and "step 12".
- Step 13 is written: mechanics, engine, core and domain docs, divergence 2.335, the hash scheme docs, stale docstrings. Choices are in plan.md, "As built, step 13".
- Left: the equality run again after step 10.
- Equality of steps 1 to 9 (planner, 2026-12-30): two worlds (frontier_living_world, frontier_extended, seed 42, 7,200 ticks), the state hash every 50 ticks with the cards written back as the old records. Old code against new code: 290 of 290 equal, and the counts of known creatures are the same. At the end of the run 5 of 63 and 11 of 77 bodies know more than 16 creatures, the most 24 (host jobs q1212, q1216).

## Test Summary
Not started.

## Files Changed
- Data and content: `data/content/social/creature_card_settings.yaml`, `src/content/{creature_card_settings,schema,repository,matrix_settings,settings_schema}.py`, `docs/mechanics/content_usage_matrix.md`.
- Store and writer: `src/core/{creature_cards,trust,builder,state,canonical_strata}.py`, `src/core/models/social.py`, `src/core/update_models/social.py`, `src/systems/social_systems/{relationships,memory}.py`.
- Readers and writers elsewhere: `src/engine/{combat,cognition,perceived_neighbours}.py`, `src/engine/decision/decide.py`, `src/engine/domain/core_actions.py`, `src/systems/social_systems/{appraisal,party_composition,contracts}.py`, `src/systems/lifecycle_systems/lifecycle.py`, `src/systems/strategic_systems/intelligence.py`, `src/world/mate_gate.py`, `src/domains/{cooperation/{evaluators,providers,phase},combat_engagement/service,adventure/generator,campaigns/{social_memory,orchestrator}}.py`, `src/api/presenters/state_presenter.py`, `src/replay/fingerprint.py`, `src/certification/scenarios.py`, `src/observability/shapers/social.py`.
- Checkpoint and hash: `src/engine/{checkpoint,checkpoint_schema,checkpoint_fields}.py`, `src/perf/benchmark_record.py`.
- Tests: the unit, integration, scene, perf and simulation quality tests that named the old records, the new scene and `tests/static/test_creature_cards_are_read_in_one_place.py`.
- Docs: mechanics 01, 02, 04, 05, 07; `docs/core/{entities,update_intents,dirty_state_and_dependency}.md`; `docs/engine/` (architecture, deterministic execution, known limitations, substrate baseline); `docs/simulation/` (social systems, social memory, adventure); `docs/guidelines/intentional_divergences.md` 2.335; `docs/architecture/performance_optimization_decisions.md`; `docs/performance/{baseline_invalidation_ledger,benchmark_identity_schema}.md`.
- Comments and docstrings only: `src/engine/apply.py`, `src/observability/event_extractor.py`.

## Completion Summary
Not started.
