---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE
phase: open
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE

## Title
Kill gold still reads the victim's role, and the AOE gold multiplier is hard-coded

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner from rpg-designer's levelling step 2 design read (drafts/rpg-designer-levelling-step2-fight-xp-design-read.md d76a8c28, §3; inspected on 078210b4b). Step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES) moves kill XP off roles. It leaves gold role-keyed on purpose, because the owner put economy depth after the RPG core.

## Scope
- CombatRewardClassificationService's gold_multiplier and gold_eligible (MONSTER 5, HERO 50, NONE 0, hostile 5) read EntityRole.
- The AOE kill gold is a hard-coded `evolution_level * 5` (combat.py:478, :543).
- Move both to data, and replace the role read with a property read. Then drop the name_switch_allowlist entries for combat_rewards.py, with testing-planner.

## Out of Scope
XP (step 2). Economy balance.

## Acceptance Criteria
1. No gold grant reads a role or kind name.
2. The values live in data.
3. The allowlist entries are removed by testing-planner.
4. Expectation changes go as owner asks.

## Related Tickets
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA.

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/03_economic_laws.md.

## Related Stored Artifacts
.claude/handover/drafts/rpg-designer-levelling-step2-fight-xp-design-read.md d76a8c28.

## Related Code Areas
src/engine/combat_rewards.py; src/engine/combat.py.

## Assumptions / Open Questions
- Lane A's step 2 investigation (91155e42 §2, inspected on 078210b4b): `gold_multiplier` and `gold_eligible` are read nowhere in src outside combat_rewards.py, so no kill pays coin through them (EXCH-02, test_combat_matrix.py:86). The only live kill gold is the AOE `level x 5`. This ticket may become "remove the unread gold fields and move the AOE x5 to data".
- Which property gold should read (power band, or something else) is a design question. It waits on the owner's economy timing.

## Durable state, lifecycle and clocks
None.

## Problem
Gold on a kill reads a role class, against "code reads no names".

## Approach
Same shape as XP step 2, for gold.

## Revert Path
Revert the PR.

## Implementation Notes
- 2026-12-24 (rpg-planner), scope cut after a read by rpg-implementer-ubuntu-3 on main 99249d9f9 (inspected): the gold fields and `combat_rewards.py` have no reader that matters, so they are deleted. The area attack's `evolution_level * 5` (combat.py:471, :532) reads no role or kind name, and nothing in src or data proposes AOE_ATTACK. It is not re-keyed. Deleting it would bring forward the milestone 2 step in the owner's Q8(a) (#715 6937049127), so the owner is asked through the lead. Until the answer it stays as it is, and acceptance criterion 2 does not apply to it.

## Test Summary

## Files Changed

## Completion Summary
