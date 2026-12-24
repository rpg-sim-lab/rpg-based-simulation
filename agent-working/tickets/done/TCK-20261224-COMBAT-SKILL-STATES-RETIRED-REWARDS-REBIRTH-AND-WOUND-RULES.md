---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMBAT-SKILL-STATES-RETIRED-REWARDS-REBIRTH-AND-WOUND-RULES
phase: done
date: 2026-12-24
tags: [skills, combat]
---

# TCK-20261224-COMBAT-SKILL-STATES-RETIRED-REWARDS-REBIRTH-AND-WOUND-RULES

## Title
The combat skill states the current kill reward, death and wound rules

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
rpg-planner-ubuntu reported that the combat-mechanics skill still gives kill gold, which #1278 removed (owner #1093 8025134361 item 3), and names a deleted test file. lead-planner asked for the correction in the next agent-working PR.

## Scope
In both copies of the skill (`.claude/skills/` and `.agents/skills/`): kill rewards, death, wound infliction and the kill reward test file. A test that each test file the skill names exists.

## Out of Scope
The skill's other sections were not checked against the Mechanics Bible.

## Acceptance Criteria
1. Both copies agree with `docs/mechanics/02_combat_laws.md` §4 and §5 and are equal.
2. A test fails when the skill names a combat test file that does not exist.

## Related Tickets
TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/02_combat_laws.md §4 and §5; docs/guidelines/intentional_divergences.md §2.63

## Related Stored Artifacts
None.

## Related Code Areas
.claude/skills/combat-mechanics/SKILL.md, .agents/skills/combat-mechanics/SKILL.md, tests/tools/test_combat_mechanics_skill_content.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
An agent that loads the skill reads rules that no longer hold (`.claude/skills/combat-mechanics/SKILL.md:77` to `:83` and `:113` at b872f457d): role-based XP and gold per kill, hero rebirth, and role-based wounds that heal into scars.

## Approach
State the current rules in short form and cite the chapter section for formulas and values, so that a number has one home.

## Revert Path
Revert the commit.

## Implementation Notes
The report named only the gold and the test file. The check against main showed that the XP formula, the rebirth rule and the wound type, penalty and healing were out of date too.

## Test Summary
The new test fails on the old skill text and passes on the new one. With the other skill, pr_render, CI triage and close_ticket tests: 314 passed.

## Files Changed
- `.claude/skills/combat-mechanics/SKILL.md`, `.agents/skills/combat-mechanics/SKILL.md`
- `tests/tools/test_combat_mechanics_skill_content.py`

## Completion Summary
Both copies of the combat skill state the current kill reward, death and wound rules, and a test catches a named combat test file that was deleted or renamed.
