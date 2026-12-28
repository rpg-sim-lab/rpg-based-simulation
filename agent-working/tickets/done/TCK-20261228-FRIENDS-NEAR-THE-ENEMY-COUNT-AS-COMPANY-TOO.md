---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO
phase: done
date: 2026-12-28
tags: [cognition, combat]
---

# TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO

## Title
Friends standing near the enemy count as company, not only friends standing near oneself

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 12; src 20-60; layers 2

## Request Summary
Owner, 2026-12-26 (in the rpg-designer window, kept in the designer's rulings ledger), to the narrow rule: "yes, but whatever make we easy to implement and correct". It replaces the wider wording of #1093 8083681157 point 3. It is the first of the three small fight fixes of TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC.

Today a body counts only companions within 4 tiles of itself. Three guards who come at a wolf from three sides each judge it alone, and none strikes.

## Scope
- The company of a side against another body: bodies of the SAME side, seen by the observer, within 4 tiles of the one whose company it is, OR within 6 tiles of the body it is judged against.
- The same rule for both counts: the observer's own company, and the other's company as the observer sees it. One function decides "near enough" for both.
- 6 is a second distance in the power settings data; 4 stays.
- Who belongs to a side does not change. A shared enemy alone never makes a companion: a third side beside the enemy counts for nobody.

## Out of Scope
- Waiting for company, renewing a report, a defender's stake.
- Mixed factions, groups and contracts as company.
- The number of companions (2) and the size of the step (one band).

## Acceptance Criteria
- [x] A guard with two companions on the far side of a wolf strikes it; without the second distance (control) nobody strikes. The same for wolves against a person. Real kernel, default flags.
- [x] Three sides: two bodies of a third faction beside the enemy count for neither the observer nor the enemy.
- [x] The other's company counts by the same distances: two of its own beside the observer raise it one band.
- [x] An unseen friend does not count. A friend at 7 tiles from the enemy and 5 from the observer does not count.
- [x] Bible chapter 04 section 13.2 and one divergence entry say the rule.

## Related Tickets
- TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT (the count this widens)
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK (the bigger step, not this)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
- docs/mechanics/04_strategic_cognition.md, section 13.2
- docs/guidelines/intentional_divergences.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO/

## Related Code Areas
- src/engine/power_judgement.py; src/content/schema.py; src/content/power_settings.py; data/content/strategy/power_settings.yaml

## Assumptions / Open Questions
- None open.

## Durable state, lifecycle and clocks
None: the count is worked out at each judgement and never stored.

## Problem
Companions who surround an enemy are more than 4 tiles from each other, so each judges the fight as if it were alone.

## Approach
A companion is near when it stands near its own friend or near the enemy. One small function answers that for both sides; the second distance is data.

## Revert Path
Revert the PR; nothing is stored.

## Implementation Notes
- `power_judgement._near_enough` is the one nearness test; `_company` and `_own_company` call it. New data field `company_enemy_radius_tiles: 6`.
- Two existing rows held the old distance and were changed: `test_the_radius_is_measured_from_the_observer` (a companion 5 from the observer and 3 from the other now counts; replaced by `test_a_companion_is_near_the_observer_or_near_the_other`), and the `(2, 5, False)` row of `test_company_counts_two_bodies_within_the_radius` (its mates now stand on the far side of the other, so they are also past 6 from the observer).
- The mechanism registry entry states no distance, so it is unchanged.

## Test Summary
- Queued check on the worker's commit: 5,702 passed, 2 failed, both mistakes in new tests: the third side was of the enemy's own species, which the unchanged rule counts as its company; and the scene's control changed the setting for one reader only, while the threat reading hands its own settings to the judgement, so the guard still counted its friends. The control now switches off the nearness test itself.
- After the corrections: the scene (guards against a wolf, wolves against a person, each with a control), the judgement's unit tests and the architecture tests: 484 passed. The scene requires that the holder strikes first, before it is struck.

## Files Changed
- `data/content/strategy/power_settings.yaml`, `src/content/schema.py`, `src/content/power_settings.py`, `src/engine/power_judgement.py`
- `tests/mechanic_scenarios/test_friends_on_the_far_side_of_an_enemy_count.py` (new), `tests/unit/engine/test_power_judgement.py`, `tests/unit/engine/test_power_judgement_own_company.py`, `tests/unit/content/test_power_settings.py`
- `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md` (2.325)

## Completion Summary
- A body of the same side now counts as company when it stands within 4 tiles of its own friend or within 6 tiles of the enemy, for the observer's side and for the enemy's, by one shared test. Who belongs to a side is unchanged. Friends who come at an enemy from several sides now judge the fight together.
