---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM
phase: inprogress
date: 2026-12-17
tags: [combat, cognition, content]
---

# TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM

## Title
Power bands in data and the `judge_power` seam (M1 item 2, PR1)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
M1 item 2 PR1: S0 (power-band cuts and kind fields in data) and S1 (the pure `judge_power` seam). No caller, no state-hash move. Child of TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL.

## Scope
Plan steps 1-7 and the designer rulings, in the staging plan.

## Out of Scope
Any caller of `judge_power` (PR2), KindExperience, new durable state, parity rows (PR2).

## Acceptance Criteria
- [ ] Cuts and step live in data, validated, with no code default.
- [ ] Every placed kind declares its bands.
- [ ] A level-1 band mismatch is a list, not a failure.
- [ ] `judge_power` follows the spec and the designer rulings; a tie is no.
- [ ] The seam writes nothing, has no caller and moves no state hash.

## Related Tickets
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (item 2)

## Related Stored Artifacts
None.

## Related Code Areas
src/content/, src/engine/power_judgement.py (new)

## Assumptions / Open Questions
- PR body limit (Q4): OBSERVED = perceived now with an OpponentModel entry at any tick; a typed first-seen record is C5b's.

## Durable state, lifecycle and clocks
None: `PowerJudgement` is not stored or serialised.

## Implementation Notes
**STOPPED 2026-12-17 (item 2 paused by rpg-planner). This WIP commit holds only the ticket and staging artifacts: no file under src/, data/, tests/ or docs/ was changed, no script was written, and nothing was run.** Source reading is done (see investigation.md).

Left to do:
1. `content/schema.py`: `PowerSettingsDefinition`; `SpeciesDefinition.danger/speed/temperament/group_habit`.
2. `data/content/strategy/power_settings.yaml`, `content/power_settings.py` (with `band_of`), `repository.py` family, `matrix.py` entry and matrix doc row.
3. Fill `species.yaml` from the 14-row ruling table; add speed, temperament, group_habit to CAT-PROP-001.
4. `CAT-BAND-001` INFO check in `content/validator.py` (see investigation on wiring).
5. `engine/power_judgement.py`; move `opponent_subject_key` to `memory_store.py` and re-export it.
6. Tests C1-C6, K1-K4, J1-J16, A1-A3.
7. Register entry, `graphify`-free gates: ruff, code health, frontmatter.
8. Read-only compiled-body band-list script under /mnt/data2/rpg-measure/power-bands/ (owner: never in the repo); report path and sha256.

## Test Summary
None run.

## Files Changed
- agent-working/tickets/inprogress/TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM.md
- agent-working/staging_artifacts/TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM/plan.md
- agent-working/staging_artifacts/TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM/investigation.md
- agent-working/staging_artifacts/TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM/test_plan.md

## Completion Summary
Not complete: paused after source reading; only the ticket and artifacts exist.
