---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT
phase: inprogress
date: 2026-12-26
tags: [cognition, combat]
---

# TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT

## Title
A body counts its own companions when it judges whether it can win a fight

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 1-150; layers 2

## Request Summary
Child of TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK: the own-side company rule, split off as its own PR and measured arm (rpg-planner 2026-12-26).

## Scope
Copied word for word from the parent:

  - Step B (its own step, measured apart): can_overcome counts side power by the same rule as for the other side: `company_min_bodies` (2) or more companions within `company_radius_tiles` (4) raise the own band by one, for every kind (owner #1093 7990181556; replaces radius 5 and weights 1, 0.5, 0.25). Who counts as a companion, the defender's weighing and the required tests: rpg-designer's note of 2026-12-23 (sha256 f4d41acd), sections 2 and 3.
  - Step B (side strength in can_overcome) applies to every kind, as its own measured step after step A.

Rulings (rpg-planner 2026-12-26): companions are centred on the observer, radius 4, two or more; the companion test is one function; young bodies count exactly as in the other side's company term (no life stage named); mixed-kind parties do not count.

## Out of Scope
- The defender term, waiting for company and report renewal (parent ticket).
- Any change to data values, hostility data or `cannot_win_factor`.

## Acceptance Criteria
- [ ] A guard strikes an attacker it judges it can beat with its companions counted, in a real-kernel scenario with a control one companion short (scenario A).
- [ ] The rule runs for two kinds or more, one a pack animal and one people.
- [ ] Law text (chapters 02 and 04) and one divergence entry.

## Related Tickets
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK (parent)

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT/
- agent-working/stored_artifacts/TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK/

## Related Code Areas
- src/engine/power_judgement.py
- src/engine/observed_acts.py
- src/engine/body_verdicts.py
- src/domains/combat_engagement/schema.py

## Assumptions / Open Questions
- Ruling (rpg-planner 2026-12-26): an own-side companion is of the same faction and gives the same `can_eat` answer; no faction verdict is asked. The foe's side still counts faction OR species. Disclosed: two bodies without a people both read "neutral" and count for each other, as they already do on the foe's side.
- A mixed-kind party does not count as company; group or contract membership is not read.
- To disclose in the PR body: packs of three now judge lone people beatable (more raids and wolf attacks); group judgements change in every "can I win" reader; SimQ pillars may move.

## Durable state, lifecycle and clocks
No new field or record, nothing stored, no clock. The count is worked out each time a judgement is made.

## Problem
`judge_power` raises only the other body's band by company, so three guards judge an attacker as one guard does.

## Approach
Count the observer's own companions in `judge_power` by the same rule, centred on the observer.

## Revert Path
Revert the PR. Nothing is saved by it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
