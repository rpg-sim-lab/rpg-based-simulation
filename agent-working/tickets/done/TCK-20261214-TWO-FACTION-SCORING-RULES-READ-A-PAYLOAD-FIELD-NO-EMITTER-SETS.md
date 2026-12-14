---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS

## Title
FACTION's tension_active and all_factions_neutral rules read payload fields no emitter sets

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
files 4; src 30-60; layers 2

## Request Summary
`FactionScorer` scores `faction_tension_delta` only when the payload has `threshold_crossed` (rule `tension_active`, +2) or `all_neutral` (rule `all_factions_neutral`, -25). `FactionShaper` sends only `faction_id` and `delta`, and nothing else in `src/` sets either field, so both rules can never score. `tension_oscillation` counts its own tag, so it can never start either. Found while tracing TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE.

## Scope
- `tension_active` only (rpg-planner, 2026-12-14): `FactionShaper` and the rollback extractor set `threshold_crossed` when prior tension_level <= T < new, with T the constant the DEFEND_BORDER check reads. The scorer is unchanged.
- `all_factions_neutral` and `tension_oscillation` stay dead: one limits line each in docs/simulation_quality, citing their design ticket.
- A test that reproduces the dead rule first, using the payload the shaper really emits.
- Re-measure the FACTION keys (the fix moves FACTION record counts).
- A re-anchor of the held keys follows this and the combat ticket (owner ruling #1093 7690021739); that re-anchor is not part of this ticket.

## Out of Scope
- The `min_events` = 3 rule (TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS).
- Faction balance; the held-rows re-anchor itself.

## Acceptance Criteria
- A reproducing test fails before the fix and passes after.
- The PR names its SimQ coverage, with the re-measured FACTION keys.
- Parity ledger and contract updated if rule meaning changes.

## Related Tickets
- TCK-20261214-FACTION-TENSION-ONLY-RISES-SO-WHOLE-RUN-NEUTRALITY-AND-OSCILLATION-CANNOT-SCORE
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS

## Related Docs
- docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE/

## Related Code Areas
- src/simulation_quality/scorers/faction.py
- src/observability/event_shapers.py (FactionShaper)

## Assumptions / Open Questions
- Decided by rpg-planner 2026-12-14: the threshold is DEFEND_BORDER's ambient tension level, computed by the emitters.
- T lives in code (`src/core/faction_thresholds.py`; observability may not import from `src.engine`), not in a data file; moving it is not in this fix's scope.
- Also seen, not in scope unless rpg-planner adds it: `diplomacy_dormant` fires on a late first `diplomatic_transition`, so a run with no transition at all never gets it, unlike the table's "zero diplomatic transitions" row.

## Durable state, lifecycle and clocks
N/A expected: scoring and event payload only.

## Problem
Two FACTION rules could never score: `src/simulation_quality/scorers/faction.py:120` and `:123` read payload fields no emitter set.

## Approach
Reproducing test on the shaper's real payload, then the smallest scorer or shaper change.

## Revert Path
Revert the fix commit.

## Implementation Notes
- `tension_events()` in `src/observability/extraction/faction.py` is now the one emitter for both `FactionShaper` and the rollback extractor. It tallies tension across the tick's updates and clamps as `apply.py` does.
- `DEFEND_BORDER_TENSION` is in `src/core/faction_thresholds.py`; the DEFEND_BORDER directive reads the same constant. `FactionScorer` is unchanged.
- Fresh-eyes review by rpg-planner of 964f21737..7b7cca63a: no blockers; its test and doc fixes are applied (no `src/` change).
- Parity: FAC-016 added.
- CI fix: `test_wider_scope_numbers_pinned` scope_files 418 -> 419 for `src/core/faction_thresholds.py` (owner #1093 7691779969). Slip: that test reads every `src` module and `tests/unit/tools` was not in the pre-push scope; a new `src` file needs it.

## Test Summary
- Red first: 4 failed in `test_faction_tension_crossing.py` before the fix.
- mypy and code-health rc=0; tests/architecture 273 passed.
- On the final head: simulation_quality, domains/faction and the faction extractor/shaper tests, 917 passed.
- unit/observability on 7b7cca63a: 1393 passed, 2 `test_phase9_mining` failures (DuckDB out of memory under the 4 GB cap of a chunk run; the file alone 12 passed).
- SimQ re-measure (queue job q11, kit 616b1b04, compare bf8f24c9, head 7b7cca63a, rc 0): 81 keys at offset 0 against the kept 5f3a0d0f1 pairs: FACTION rows changed 0, `tension_active` records 0, other-pillar differences 0.

- Known gap: no corpus key reaches the new record at offset 0, so no run shows `tension_active` in a real world.

## Files Changed
- src/core/faction_thresholds.py, src/engine/faction_decision.py, src/observability/extraction/faction.py, src/observability/event_shapers.py
- tests/simulation_quality/test_faction_tension_crossing.py
- docs/simulation_quality/quality_scoring_contract.md, docs/systems/faction_contract.md, docs/parity_ledger/faction.yaml

## Completion Summary
`tension_active` can now score: the emitters mark the update that lifts a faction's ambient tension past the DEFEND_BORDER level. No corpus key reaches such a rise at offset 0, so the fix moves no measured FACTION row; its coverage is the unit and hub tests. Not established: whether any key reaches it at offsets k1..k8, and why the corpus never crosses (the kept outputs hold no tension history). `all_factions_neutral` and `tension_oscillation` still do not score.
