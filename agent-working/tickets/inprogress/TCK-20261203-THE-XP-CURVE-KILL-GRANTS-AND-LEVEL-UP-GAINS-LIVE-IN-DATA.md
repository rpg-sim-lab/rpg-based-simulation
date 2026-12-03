---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA
phase: open
date: 2026-12-03
tags: [progression, content]
---

# TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA

## Title
The XP curve, the kill grants and the level-up gains live in data/, with no behaviour change

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Levelling step 1 of 3. Owner answer "Q1 A, Q2 A, Q3 correctness bar now", #1045 7367991071 (ask file levelling_pace_owner_ask.md 3824a998; designer read e3f3b1a7; data #1045 7366717526). Parent: TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS. Filed by rpg-planner.

## Scope
Move these values, read from src on main 848448ed3 (inspected), into one catalog-family settings record, following the `src/content/perception_settings.py` pattern: read from the warmed catalog, schema-checked, and no code default.
- Curve: `LevelingService.get_xp_required` (src/progression/leveling.py:11-19): base 100, exponent 1.5, and the level<=0 → 100 floor.
- Kill grants: `CombatRewardClassificationService` (src/engine/combat_rewards.py) xp_multiplier MONSTER 10, HERO 20, NONE 0, hostile 10 (both the class constant and the relation_projection literal at :94); the hard-coded `evolution_level * 10` at src/engine/combat.py:472 and :537.
- Level-up gains:
  - leveling.py `_execute_level_up` AP 5 and the skill-unlock thresholds {2, 5, 10};
  - src/engine/evolution.py:93-116: AP 5 per level, +5 at every 5th level, the attribute gains 5/5/2 × aptitude, and HP +20 per level.
- Every reader gets its value from the record. The role-keyed shape stays as it is (step 2 replaces it); the keys in data name today's branches, no more.

## Out of Scope
- Any value change. Fight XP and a property-based grant are step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES).
- Gold multipliers.
- Quest XP (it comes from quest data already).
- The level caps (99 in leveling.py, 100 in evolution.py), EvolutionSystem chaining, and the well-rested ×1.5 that has no writer. These belong to rpg-planner's parity triage against attribute_progression_contract rules 3/4, outside the owner's answer.

## Acceptance Criteria
1. None of the listed literals remains at its site. `grep` of the sites shows a settings read.
2. A catalog missing the record raises an error that names the file. A test covers this.
3. Behaviour is identical. The existing progression, combat-reward and evolution tests pass unchanged; no test expectation is edited (an edit there is an owner ask).
4. A parity test pins every data value against today's literal: 100, 1.5, 10/20/0/10, ×10, AP 5, +5/5th, 5/5/2, HP 20, unlocks {2, 5, 10}.
5. Docs: 01_entity_anatomy.md and attribute_progression_contract.md name the data file as the source of the values. The parity ledger progression.yaml entries cite it.
6. The catalog fingerprint change is reported. If a gate baseline keys on it, stop and tell rpg-planner before changing anything.
7. The no-behaviour-change signal: one same-seed world run, main vs branch, with identical final XP and level per body. It runs only under its own S9.

## Related Tickets
TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS (parent); TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS.

## Related Docs
docs/mechanics/01_entity_anatomy.md (XP curve); docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml.

## Related Stored Artifacts
/mnt/data2/rpg-measure/m1close/levelling_pace_owner_ask.md 3824a998; .claude/handover/drafts/rpg-designer-levelling-pace-read-and-options.md e3f3b1a7.

## Related Code Areas
src/progression/leveling.py; src/engine/evolution.py; src/engine/combat_rewards.py; src/engine/combat.py; src/content/ (new settings module); data/content/ (new record).

## Assumptions / Open Questions
- The data file location (data/content/progression/progression_settings.yaml, suggested) is the implementer's call in the plan.
- Both XP paths are live: patches.py:752 calls LevelingService.process_progression, and EvolutionSystem calls get_xp_required. Both must read the same record.

## Durable state, lifecycle and clocks
No new durable state. The record is static content and part of the catalog fingerprint.

## Problem
Tuning values for levelling are scattered literals in src, so the owner's pace target (step 3) can't be tuned in data. That breaks the standing "sim settings belong in data" rule.

## Approach
One settings record, read through a small typed accessor, replaces each literal. Values are unchanged.

## Revert Path
Revert the PR. No data migration is needed.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
