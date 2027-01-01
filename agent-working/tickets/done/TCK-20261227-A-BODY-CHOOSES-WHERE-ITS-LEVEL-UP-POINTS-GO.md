---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO
phase: done
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO

## Title
A body chooses where the points of a level-up go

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
files 10; src 100-200; layers 2

## Request Summary
Owner, #1093 8119554379: points at a level-up are the main source of growth; the body places them itself, by a system, with a little chance. This piece may go ahead of the full character building design.

## Scope
The rule in investigation.md (rpg-designer, 2026-12-27):
- The points a level beyond endurance's own (10 today) go to strength and vitality, placed one by one by weight: kind, temperament (bravery), an inborn taste, remembered fights, recorded wounds, a small seeded chance; slowed when one attribute is over three times the others. Endurance keeps its 2.
- One table of multipliers by wits. All numbers in the progression settings data. A data row says which attribute is open to choice.
- The taste is worked out from the world seed, the body's id and the attribute; no stored field. Its draws and the chance draws have their own stream, so no other draw moves.
- The kind reason reads the species' existing `attribute_tendencies` (low -0.2, low_medium -0.1, medium 0, medium_high +0.1, high +0.2, very_high +0.3, no row 0; first values in the settings data). No new species field; vitality gets its entry in the attribute file (rpg-designer, 2026-12-27).
- The level event names at most two reasons.
- **The number of points is read, never written in the code** (#1093 8138986648; rpg-designer, 2026-12-28): here it is the sum of `attribute_gain_per_level` (5 + 5 + 2). The choice works for any total, because the later talent part (T1 of the character building design) gives each kind its own number. No species field in this ticket.

## Out of Scope
- Agility and the other attributes; practice points; aims (slice 6); any new life record; collapses, work and kills as reasons.

## Acceptance Criteria
- [x] The seven tests of investigation.md, "Tests"; the control against today's function runs before it is replaced.
- [x] A test with another total in the settings (for example 15): all points are placed, endurance keeps its own, and no code changes.
- [x] Real kernel, two kinds (a person and an animal), the final points and the event's reasons, with a control.
- [x] Design-fit review of plan.md before code (choice pattern that later attributes and aims will use).
- [x] The PR body says: more bodies become one-sided, and the front fighter or protector role settles earlier; fights may end differently, not measured.

## Related Tickets
- TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH (same place; lands first)
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK (held)

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Level Up Rewards)
- docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO/

## Related Code Areas
- src/engine/level_up_choice.py
- src/engine/evolution.py
- data/content/progression/progression_settings.yaml

## Assumptions / Open Questions
- An endurance point gives +0.5 health and nothing else today (its stamina function has no caller), so it is not open to choice yet.
- Order: after the same-side count and the collapse work (#1093 8118261397: growth is third).

## Durable state, lifecycle and clocks
No new state on a body. One field on the level event.

## Problem
Every clever body splits its points by bravery alone and every other body grows 5/5/2, so bodies of one kind grow alike.

## Approach
The one choice function weighs six reasons and places the points one at a time; all numbers are in the progression settings data.

## Revert Path
Revert the PR that lands it; stored attributes stay as grown.

## Implementation Notes
- Built as plan.md steps 0 to 7. `ProgressionSettingsDefinition` moved to `settings_schema.py` in its own commit; the control against the old function was committed and run green (q1009) before the function changed.
- Choices within the plan: the attribute-to-aptitude table `APTITUDE_OF` and `ATTRIBUTE_NAMES` are in `settings_schema.py` (moved there after the review; beside `AptitudeComponent` in `state.py` it broke the module-length ceiling); the reason vocabulary is `LevelUpReason` in `core/enums.py`. With equal top points a reason names the tied attribute it pushes most.
- Older tests that state the exact bravery split now run with the other reasons' wits at 0 (`tests/helpers/level_up.py`).
- For the PR body: more bodies become one-sided, and the front fighter or protector role settles earlier; fights may end differently, not measured.
- After the review: the `level_up` event carries `levels_gained`; with no strong reason "kind" is named only if the kind does not push away from that attribute, else no reason.
- Declined: an unknown tendency word stays an error (content is checked by a test).
- Declined: two world seeds exactly 512 apart may swap tastes; no such pair is used as repeats of one world.
- Declined: the one-point difference at other aptitudes is stated in the divergence text.
- Declined: `bravery` stays by name in the event.
- Departure from plan.md: the `Domain` values are pinned by a test instead of drawing the other streams.

## Test Summary
- Check q1024 on e8d6326636 (main merged in): 5,077 passed, 1 failed, mypy no new error. Folders: unit progression, content, core and observability, the mechanic scenarios, simulation quality, architecture. The failure is the birth test that waits for a birth by chance; it is on the list of known failures of main (TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE).
- The first online run on 1510dbcf7d found one more: the unit quest folder was not in that check, and `test_evolution_trigger_and_stat_boost` still held the fixed split. It now checks that the 90 points of nine levels are placed by the body and scaled by its aptitude.
- The control against the old split at 1,001 bravery values ran before the function changed (q1009) and still passes with bravery as the only reason.
- No full-world run: how fights end afterwards is not measured.

## Files Changed
- `src/engine/level_up_choice.py`, `src/engine/evolution.py`, `src/engine/access_audit/declarations.py`
- `src/content/settings_schema.py`, `src/content/schema.py`, `src/content/progression_settings.py`, `src/content/repository.py`
- `src/core/updates.py`, `src/core/enums.py`, `src/observability/shapers/progression.py`, `src/content/matrix_settings.py`
- `tests/architecture/tuning_literal_allowlist.yaml` (one `not_tuning` row, ruled by rpg-planner)
- `data/content/progression/progression_settings.yaml`, `data/content/foundation/attributes.yaml`
- `tests/unit/quest/test_progression_regression.py` (the split of nine levels), `tests/unit/progression/` (growth, settings, two import changes), `tests/mechanic_scenarios/` (one new scene, the bravery scene), `tests/helpers/level_up.py`
- `docs/mechanics/01_entity_anatomy.md`, `docs/mechanics/attribute_progression_contract.md`, `docs/guidelines/intentional_divergences.md` (2.326), `registries/mechanisms.yaml`

## Completion Summary
Every body now places the strength and vitality points of a level itself, from its kind, temperament, an inborn taste, remembered fights, unhealed wounds and a small seeded chance. The level event names at most two reasons. Bible chapter 01 and divergence 2.326 say so. Left for later: agility and other attributes, aims, wounds that heal into scars.
