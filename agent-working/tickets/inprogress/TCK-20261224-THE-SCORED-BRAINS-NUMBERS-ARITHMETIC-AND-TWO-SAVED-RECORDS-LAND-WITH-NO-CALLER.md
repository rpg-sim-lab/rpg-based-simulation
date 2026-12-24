---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER
phase: open
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER

## Title
The scored brain's numbers, arithmetic and two saved records land with no caller

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 29; src large; layers 4

## Request Summary
PR 1 of scored brain slice 1 (child of TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA): the data, the arithmetic and the two durable records, before anything decides with them.

## Scope
Steps 1.1 to 1.5 of `agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md`.

## Out of Scope
Any decision, writer or reader of the new fields in a decision; `intelligence.py`; Mechanics Bible text; the switch-over (PR 2).

## Acceptance Criteria
- [x] `decision_settings.yaml` is a catalog family, checked at load and at catalog install.
- [x] `src/core/decision_bids.py` is imported only by the settings loader.
- [x] `TaskComponent.held_intent` and `FightOpponent.hits_since_fleeing` are saved, omitted from canonical bytes when None / 0, filled for older saves, and written by no decision.
- [x] `docs/core/state.md` and `registries/mechanisms.yaml` carry the two fields and the new files.
- [ ] The design's chase rows hold as arithmetic (wolf struck by guard does not, unrounded).
- [ ] CI is green (tests not run on this host).

## Related Tickets
TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (parent).

## Related Docs
`docs/core/state.md`, `docs/mechanics/content_usage_matrix.md`.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER/`, `agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md`.

## Related Code Areas
`src/core`, `src/content`, `src/engine`, `src/api/presenters`.

## Assumptions / Open Questions
- Are bids compared as whole numbers, as the paper sheet does, or exactly? Needs a planner or designer ruling (one chase row turns on it).
- The `FIELD_RULES` pin in `tests/unit/engine/test_checkpoint_group_fields.py` needs `held_intent` and `hits_since_fleeing` added with rpg-planner's approval; it was not edited.

## Durable state, lifecycle and clocks
- `TaskComponent.held_intent`: written and cleared only by the brain (PR 2) through `TaskUpdate`; outlives its task, no expiry, inert on a dead body; `since_tick` is the simulation tick.
- `FightOpponent.hits_since_fleeing`: counted by `FightRecordPatch`; dies with the fight record.

## Problem
The scored brain needs its numbers, its arithmetic and its two saved fields in place before any decision switches to it.

## Approach
Pure functions over plain numbers, with the numbers in a one-record catalog family; two appended record fields with update, apply, canonical and checkpoint handling. No caller, no writer.

## Revert Path
Revert the commits. Saves written after this PR stop loading once it is reverted: the checkpoint schema refuses a save whose class lost a field.

## Implementation Notes
- Added: `src/core/decision_bids.py` (`danger`, `answer_bids`, `motive_for_engaging`, `carry_on_bid`, `score_scale_max`, `choose`, `broken_checks`), `src/core/held_intent.py`, `src/content/decision_settings.py`.
- `release_held_task` copies the two update fields; `TaskPatch` applies them; `_with_blow` takes `fled_from`, and `_projected` passes False.
- `ReasonCode.ACTION_NOT_THE_HELD_INTENT` is added with no user.
- Deviations: see the stored plan.

## Test Summary
Result: 0 tests run (host rule: nothing that imports src); 2 expected CI failures.
- Expected red: `test_chase_row[wolf-guard-ffSSSS]` (rounding, see the investigation) and `test_every_rule_names_its_ruling_and_the_step_is_the_only_caller` (the `FIELD_RULES` pin).
- Run: `make code-health` OK (2 new, 2 worse, all report-only and in `src/observability`); the tuning-literal scan reports nothing; the mechanism registry validates and `unbound` stays 284; syntax parse of the Python files.

## Files Changed
- `data/content/strategy/decision_settings.yaml`
- `docs/core/state.md`, `docs/mechanics/content_usage_matrix.md`
- `registries/mechanisms.yaml`
- `src/api/presenters/state_presenter.py`
- `src/content/decision_settings.py`, `src/content/matrix.py`, `src/content/repository.py`, `src/content/schema.py`
- `src/core/approach_memory.py`, `src/core/decision_bids.py`, `src/core/enums.py`, `src/core/fight.py`, `src/core/held_intent.py`, `src/core/state.py`, `src/core/update_models/body.py`
- `src/engine/behavior_consumers.py`, `src/engine/checkpoint_fields.py`, `src/engine/danger_reports.py`, `src/engine/patches.py`, `src/engine/pipeline_phases/fight_record.py`
- `tests/unit/content/test_decision_settings.py`, `tests/unit/core/test_decision_bids.py`, `tests/unit/core/test_held_intent.py`, `tests/unit/engine/test_fight_hits_since_fleeing.py`
- `agent-working/tickets/inprogress/TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER.md`
- `agent-working/stored_artifacts/TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER/investigation.md`, `plan.md`, `test_plan.md`

## Completion Summary
The numbers, the arithmetic and the two saved fields are in place with no decision caller and no writer. Not verified by any test run; one design chase row and one field-rule pin are expected to fail until ruled on.
