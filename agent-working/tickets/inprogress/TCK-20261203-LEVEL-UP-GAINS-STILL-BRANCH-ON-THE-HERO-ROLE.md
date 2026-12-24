---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
phase: open
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE

## Title
Level-up gains still branch on the HERO role: a hero gets AP, and every other body gets attributes

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R3

## Estimate
files 18; src medium; layers 3

## Request Summary
Filed by rpg-planner from levelling step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; lane A plan 458859f5 §5). Step 2 makes XP grants read properties. This branch is the remaining role read in levelling.

## Scope
- EvolutionSystem.evaluate (src/engine/evolution.py) branches on `entity.identity.role == EntityRole.HERO`:
  - HERO: AP per level plus milestone AP and skill unlocks;
  - everyone else: attribute gains × aptitude.
- The values are in data since step 1. Replace the role read with a property read, or one rule for all bodies. That is a design choice for rpg-designer and then the owner, because it changes behaviour.
- LevelingService._execute_level_up (the patches.py path) gives AP to everyone, so the two paths disagree. Settle that here too.

## Out of Scope
XP grants (step 2); pace (step 3); the caps, chaining and well-rested (parity triage).

## Acceptance Criteria
1. No level-up gain of points or attributes reads a role or kind name. (Amended 2026-12-24: the skill grant keeps its role read until TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE, which also carries the allowlist entry. Owner #1093 8028119382.)
2. One rule across both level-up paths, or a stated reason for two.
3. Expectation changes go as owner asks. The name_switch_allowlist entry for EvolutionSystem.evaluate stays for the follow-on ticket.

## Related Tickets
TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE.

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml.

## Related Stored Artifacts
Lane A's step 2 plan, 458859f5.

## Related Code Areas
src/engine/evolution.py; src/progression/leveling.py.

## Assumptions / Open Questions
- Is AP spent by anything for non-hero bodies? Check this before choosing.

## Durable state, lifecycle and clocks
None new.

## Problem
Level-up rewards read a role class, against "code reads no names", and the two level-up paths disagree.

## Approach
Design read first, then the owner's choice, then one property-based rule.

## Revert Path
Revert the PR.

## Implementation Notes

- After the first full run (rpg-planner approved): the reward clause of the level-up refill in `src/engine/apply.py` and the test row that isolated it (`test_clause_two_...`) are deleted because their path no longer exists, not because the row was red: a level is granted only by the evolution phase, which zeroes the reward XP, so a reward can no longer raise a level at apply. An inactive body that gets XP keeps the points and levels at its next update once active (unit row in `test_level_up_growth.py`).
- The real-kernel scenario stages two kinds with enough wits (goblin, dragonkin), each at bravery 0.1 and 0.9, and a small-wits wolf as control (#1093 8030177117).

## Test Summary

## Files Changed

## Completion Summary
