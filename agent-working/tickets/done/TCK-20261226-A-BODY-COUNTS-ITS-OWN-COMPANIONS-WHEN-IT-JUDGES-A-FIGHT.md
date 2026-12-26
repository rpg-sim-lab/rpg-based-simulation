---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT
phase: done
date: 2026-12-26
tags: [cognition, combat]
---

# TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT

## Title
A body counts its own companions when it judges whether it can win a fight

## Status
DONE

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

Rulings (rpg-planner 2026-12-26): companions are centred on the observer, radius 4, two or more; the companion test is one function; young bodies count exactly as in the other side's company term (no life stage named); a party of mixed factions is not company (the rule is same faction, whatever the species).

## Out of Scope
- The defender term, waiting for company and report renewal (parent ticket).
- Any change to data values, hostility data or `cannot_win_factor`.

## Acceptance Criteria
- [x] A guard strikes an attacker it judges it can beat with its companions counted, in a real-kernel scenario with a control in which the own-company count is switched off (scenario A).
- [x] The rule runs for two kinds or more, one a pack animal and one people.
- [x] Law text (chapters 02 and 04) and one divergence entry.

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
- A party of mixed factions does not count as company; group or contract membership is not read.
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
- `judge_power` counts the observer's own companions within `company_radius_tiles` (4) of the observer; `company_min_bodies` (2) or more raise the own band by one, before the one clamp. The perceived set is read once for both counts.
- The companion test is one function, `_sides_with` (same faction, same `can_eat` answer about the other, did not just step away); `_own_company` filters alive, perceived, in radius.
- `observed_acts.drew_away` is the mirror of `closed_the_distance`. `PowerJudgement` carries `own_company_count` and `own_company_delta` (transient).
- No data value changed; `power_settings.yaml` and `src/content/schema.py` changed only in descriptions.
- Differs from the plan's PR 2 text (ruling 2026-12-26): own companions are of the same faction only, with no faction verdict; `body_verdicts.py` needed no change.
- Parity ledger not updated (updated once per milestone).

## Test Summary
Result: run q712 on 745cb7f2c: new and touched files 67 passed; mechanic_scenarios 602 passed, 4 xfailed; touched unit dirs 4576 passed, 3 skipped; architecture 406; naming 382; slow 16 passed, 1 xfailed; mypy delta 0; gate rc 0; import contracts clean; shared-runner rule 5.
- One code-health violation was found on 745cb7f2c and fixed in 77c290444. Run q721 on 77c290444 is green: code health rc=0; new and scene files 67 passed; tests/unit/engine 2874 passed, 3 skipped.
- Known gap: the other counts on the Result line are from 745cb7f2c; q721 did not rerun those suites on 77c290444.
- Known gap: SimQ pillars were not measured.

## Files Changed
- src/engine/power_judgement.py
- src/engine/observed_acts.py
- src/domains/combat_engagement/schema.py
- src/content/schema.py (descriptions only)
- data/content/strategy/power_settings.yaml (comments only)
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (entry 2.299)
- tests/unit/engine/test_power_judgement_own_company.py (new)
- tests/unit/engine/test_power_judgement.py
- tests/mechanic_scenarios/test_a_body_counts_its_own_companions.py (new)

## Completion Summary
A body now counts its own companions when it judges whether it can win: two or more of its faction within 4 tiles raise its own band by one, for every kind. Three wolves or raiders together now judge a lone person beatable, so more attacks on lone people are expected. Company alone does not make a defender stand against a stronger attacker; that stays with the parent ticket.
