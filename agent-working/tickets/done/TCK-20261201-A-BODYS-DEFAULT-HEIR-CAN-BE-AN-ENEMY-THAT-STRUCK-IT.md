---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261201-A-BODYS-DEFAULT-HEIR-CAN-BE-AN-ENEMY-THAT-STRUCK-IT
phase: done
date: 2026-12-01
tags: [lifecycle]
---

# TCK-20261201-A-BODYS-DEFAULT-HEIR-CAN-BE-AN-ENEMY-THAT-STRUCK-IT

## Title
A body's default heir can be an enemy that struck it

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 9; src 10-40; layers 3

## Request Summary
Filed by rpg-planner on 2026-12-01, post-M1, not HARD, on rpg-designer's pin-cause read (drafts/rpg-designer-dead-body-zero-hp-pin-cause-read.md, f6c4501c). It is a design question for the owner, not a defect against the Bible: ch05 "Succession" says negative-sentiment bonds are down-weighted, not excluded. Put it with the loot questions.

- One case seen (executed, pin trace #715 7296140596 item 1, frontier_living_world s42): body 26, a goblin raider, died at tick 905 and its heir was body 3, which had hit it before. Its gold 5 and 3 goblin_tokens went to 3, the corpse held nothing to loot, and a dying wish was seeded on 3. The frequency isn't measured.
- The designer's reading (inspected): its two kin bonds (23, 28) were inactive; any hit writes a bond (familiarity 0.05, sentiment -0.1), so hitters can be chosen; the tie went to the lowest id.
- Docs: ch05 gives the trigger as OLD_AGE or COMBAT; the code assigns a heir for every recorded death (DEFEAT here).

## Scope
1. The owner's ruling (#1093 8067514804, point 5): an heir on bad terms with the dead does not inherit; else the goods stay with the body.
2. The rule, with any threshold in data/ and no split by kind or person; tests; docs (ch05), parity and divergence with it.
3. In either case: ch05's trigger line names every recorded death.

## Out of Scope
- The death branches (zero-hp, dead-body heal).

## Acceptance Criteria
- The owner's answer is recorded and followed; the ch05 trigger line matches the code.

## Related Tickets
- TCK-20260824-DEFAULT-HEIR-ASSIGNMENT
- overlap scan: search_docs, graphify and a text search of todos for heir/inherit. Nothing open covers it.

## Related Docs
- docs/mechanics/05_world_evolution.md (Succession)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/dead_body_ownjob/trace_v2/ (zero_report.json 0bc0a443)

## Related Code Areas
- src/systems/lifecycle_systems/lifecycle.py (_select_default_heir, _apply_death)

## Assumptions / Open Questions
- None. The owner has ruled (below); the first value of the limit is rpg-designer's (2027-01-01): 0, in data, also for an heir named beforehand.

## Durable state, lifecycle and clocks
- None new.

## Ruling 2026-12-25
Someone on bad terms with the dead does not inherit; the next heir on good terms does, else the goods stay with the body. (Owner, #1093 8067514804.)

## Problem
Any blow writes a card about the striker, and a default heir was chosen from those cards: a raider's coin and goods went to the creature that had killed it.

## Approach
Who the dead body felt below a limit about (`heir_feeling_min`, 0 in data) never inherits, neither as the default heir nor as an heir named beforehand. The next creature on good terms does; with none, the goods stay with the body. Only the dead body's own feeling counts; exactly the limit may inherit. No kind is named.

## Revert Path
Revert the pull request: no saved field, no flag, no data migration.

## Implementation Notes
- Decided: `heir_feeling_min: 0.0` is in `creature_card_settings.yaml`, a float from -1 to 1 like its float neighbour, with no code default. One helper, `LifecycleSystem._on_bad_terms`, is asked by the candidate filter and by `_apply_death` for a named heir. Law text, divergence 2.359 and parity were not rewritten.
- Shown without the rule: with the helper forced to False, all 4 scene cases failed (heir was the striker, id 2, where the friend or nobody was expected). Restored.
- Moved pins: none. Changed old tests: none in what they assert; the docstring of `test_succession_heir_selection_value_differential.py` now gives the card formula and divergence 2.359.
- Tried and failed: `test_entity_death_authority_boundary.py::test_defeat_deaths_are_recorded_in_unscripted_corpus_play` (slow) hits the per-test time limit on this host, with the rule and with it switched off. Its assertions were not reached here.
- Not run: measurements (no form on this host); a repeat of the code health check after the test commits (refused; it had passed after the last change under src/).
- Left: the planner's push and PR, and the closing steps.

## Test Summary
- New: `tests/mechanic_scenarios/test_bad_terms_with_the_dead_bar_an_heir.py` (real kernel, human and wolf, each with a control; all 4 fail with the rule switched off) and `tests/unit/progression/test_heir_on_good_terms.py` (limit below, at and above; read from data; a named heir).
- Planner, on edba8dab4: every test that names an heir or the card settings, with `tests/unit/content` and `tests/static`: 1168 passed, 1 failed. The failure is the slow corpus test named in the notes above: time limit, the same with the rule off.
- Lint: no finding added against main; mypy clean on the two changed modules it was run on.

## Files Changed
`src/systems/lifecycle_systems/lifecycle.py`, `src/content/creature_card_settings.py`, `src/content/settings_schema.py`, `data/content/social/creature_card_settings.yaml`, `docs/mechanics/05_world_evolution.md`, the divergence list (2.359), the parity ledger, and the tests above.

## Completion Summary
A creature the dead body disliked no longer inherits from it. A friend does, and with no friend the coin and goods stay with the body for whoever finds it. The ch05 trigger line names every recorded death.
