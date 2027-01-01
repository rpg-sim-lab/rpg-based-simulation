---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL
phase: done
date: 2026-12-25
tags: [combat, progression]
---

# TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL

## Title
The level-up skill grant still reads the hero role, and judge_power counts no skill

## Status
DONE

## Disposition
REPLACED

## Tier
standard

## Type
repair

## Priority
P2

## Route
R3

## Estimate
files 8; src medium; layers 2

## Request Summary
REPLACED (2026-12-27, #1093 8122652005): TCK-20261227-SKILLS-BY-NATURE-AND-NEED takes over scope 1 and 3; scope 2 is settled by the design (the observer may stay blind at first). Close this ticket with that one.

Split from TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE once skill blows became fair.

## Scope
1. The level-up skill grant goes to bodies whose wits band is medium or more, and reads no role (owner #1093 8028119382).
2. `judge_power` is settled, not only noted: bodies that use a skill on every swing hit up to twice as hard and others would misjudge them. The plan proposes how an observer judges it from what it can perceive.
3. The name_switch_allowlist entry for EvolutionSystem.evaluate is removed (testing-planner owns the file).

## Out of Scope
New skills; how a body chooses among skills (scored brain); points and attributes at level-up.

## Acceptance Criteria
1. No level-up gain reads a role or kind name, and the allowlist entry is gone.
2. An observer's judgement of a skill user rests only on what it can perceive, or the owner accepts that it stays blind.
3. One real-kernel scenario with default flags and a control.

## Related Tickets
- TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE
- TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
src/engine/evolution.py; src/engine/power_judgement.py; src/domains/combat_engagement/power.py

## Assumptions / Open Questions
- The parity rows for the skill blow rule follow at the milestone.

## Durable state, lifecycle and clocks
None new.

## Problem
Only hero-role bodies ever learn a skill, and "can I win?" reads attack, defence and max hp only.

## Approach
Settle the judgement, then open the grant.

## Revert Path
Revert the PR.

## Implementation Notes
Nothing was built on this ticket itself.

## Test Summary
The tests are those of TCK-20261227-SKILLS-BY-NATURE-AND-NEED.

## Files Changed
None on this ticket.

## Completion Summary
Closed without a build of its own. Its first half is done by TCK-20261227-SKILLS-BY-NATURE-AND-NEED: no gain at a level-up reads a role or a kind name, a real-kernel scene with a control shows it, and the allow-list row is gone. Its second half, a fight judged with the skill a body would use, is TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE and stays open.
