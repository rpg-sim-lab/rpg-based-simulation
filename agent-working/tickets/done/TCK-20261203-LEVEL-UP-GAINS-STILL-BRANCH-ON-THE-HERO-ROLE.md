---
status: historical
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
phase: done
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE

## Title
Level-up gains still branch on the HERO role: a hero gets AP, and every other body gets attributes

## Status
DONE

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
TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE; TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE (filed by this change).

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
`EvolutionSystem.evaluate` (src/engine/evolution.py) and `LevelingService` (src/progression/leveling.py): level-up rewards read a role class, against "code reads no names", and the two level-up paths disagree.

## Approach
Design read first, then the owner's choice, then one property-based rule.

## Revert Path
Revert the PR.

## Implementation Notes

- After the first full run (rpg-planner approved): the reward clause of the level-up refill in `src/engine/apply.py` and the test row that isolated it (`test_clause_two_...`) are deleted because their path no longer exists, not because the row was red: a level is granted only by the evolution phase, which zeroes the reward XP, so a reward can no longer raise a level at apply. An inactive body that gets XP keeps the points and levels at its next update once active (unit row in `test_level_up_growth.py`).
- The real-kernel scenario stages two kinds with enough wits (goblin, dragonkin), each at bravery 0.1 and 0.9, and a small-wits wolf as control (#1093 8030177117).

## Test Summary
- New: tests/unit/progression/test_level_up_growth.py, tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py (goblin and dragonkin at bravery 0.1 and 0.9, small-wits wolf as control).
- q415 at f9d62a03d: unit 13602 passed, 10 failed; architecture 403 passed, 1 failed; integration 1297, scenarios 268 passed; tools 8644 passed, 1 failed (a timing row, host load); mypy 0; code-health 0. The failures were then fixed or, for the extractor characterization, not reproduced (below).
- The fixes at 62ca4021e and the merges of main were not run locally as a test set; CI is the result for the head.
- Known gap: q415 saw one extractor-corpus event missing (4 -> 3) in two characterization tests under xdist at f9d62a03d. q427 (the test alone) and q435 (the full corpus, base fc6d30bc4 and tip, 310 passed both) did not reproduce it. Cause unknown; fixture untouched.
- Not run in CI and not re-pinned: five @slow anchors in test_corpus_diversity (old -> new): generated_frontier_3_42_seed123_200t COMBAT 0.3969->0.4818, NARRATIVE 2.8179->2.2010; frontier_extended_seed42 NARRATIVE 2.9766->2.0750; frontier_extended_seed123 COMBAT 0.2196->0.3069; frontier_living_world_seed123 COMBAT 0.2676->0.3333, NARRATIVE 2.4542->3.2172; frontier_marches_seed42 NARRATIVE 3.5275->2.6212.

## Files Changed
- docs/mechanics/README.md, docs/mechanics/04_strategic_cognition.md, docs/engine/known_limitations.md (stale level-up and refill statements, found by the review)
- data/content/progression/progression_settings.yaml
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/content_usage_matrix.md
- registries/mechanisms.yaml
- src/content/matrix.py
- src/content/progression_settings.py
- src/content/schema.py
- src/core/updates.py
- src/engine/apply.py
- src/engine/evolution.py
- src/engine/level_up_choice.py
- src/engine/patches.py
- src/observability/event_shapers.py
- src/progression/leveling.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/helpers/xp_refill_scenes.py
- tests/mechanic_scenarios/test_entity_role_level_up_branch_value_differential.py
- tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py
- tests/unit/core/test_rpg_math.py
- tests/unit/engine/test_xp_without_a_level_does_not_refill.py
- tests/unit/progression/test_level_up_and_stat_scaling.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_level_up_keeps_kind.py
- tests/unit/progression/test_progression_settings_in_data.py
- tests/unit/progression/test_rpg_advancement.py
- tests/unit/quest/test_progression_lifecycle.py
- tests/unit/quest/test_progression_regression.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py

## Completion Summary
One rule on one path: a level is granted only by the evolution phase. Every body with enough wits splits its attribute gains by bravery, others grow 5/5/2 by aptitude as before; hero AP per level and milestone AP are gone. An inactive body keeps its XP and levels at its next update once active. The text now matches the running code (level cap 100). The skill grant still reads the role (follow-on ticket). The progression parity ledger rows, DEV-004 and the PROG-01 note are left for the milestone update.
