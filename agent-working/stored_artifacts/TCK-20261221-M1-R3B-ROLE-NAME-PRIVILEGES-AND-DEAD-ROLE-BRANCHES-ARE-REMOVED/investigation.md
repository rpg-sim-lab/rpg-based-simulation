---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED
phase: done
artifact_type: investigation
date: 2026-12-22
tags: []
---

# TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED — investigation

Read at eb4b2da30 (main 8a9d9dec8 merged).

## Per row
| Row | Site | Live? | Finding |
|---|---|---|---|
| U-01 | cooperation/providers.py:118 | yes | hostile SHOPKEEPER (role 1) passes the hostile filter |
| U-02 | providers.py:140, evaluators.py:195 | yes | only source of a non-zero cost: after removal cost_gold is always 0, poor_penalty 0, HIRE_SUPPORT (services.py:230) unreachable |
| R3-06 | world/environment.py:73-99 | inert | the whole get_aura_multipliers is the HERO_GUILD branch; one caller (engine/movement.py:374) |
| R3-07 | world/calamity.py:91 | no caller | grep: only its def, tests/unit/world/test_calamity_raid.py:41, tests/architecture/test_calamity_intensity_producer_unwired.py (pins that the def exists), mechanisms.yaml calamity_intensity implemented_by |
| R3-09 | adventure/scoring.py:252-255 | yes | else halves every non-HERO quest benefit; HERO multiplier (R3-08/10) stays |
| R3-14 | world_systems/routine.py:119,121,125 | part | HERO/QUEST matches ProjectKind.QUEST through apply_role_based_biasing (live +10): the "match no goal" claim is false for it. No SHOPKEEPING or PATROLLING goal or project kind exists (dead). :123 WORKER is R3-13, out of scope |
| R3-15 | core/builder.py:709 | yes, births | only producer of combat_lean=True; other users: genetics.combine_profiles, archetype_factory.py:246, test_genetics, test_birth_record_world_seed, test_component_patch_apply_parity |
| R3-24 | perception/filter.py:84 | dead | no producer of kind "HERO"/"MONSTER" (grep kind= in src: none) |
| U-03/U-04 | adventure/scoring.py:194,199 | dead | the only caller of decide() passes faction_directives=None (adventure_scorer.py:170); `factions` param then unused. :206 HERO is R3-11, out of scope |
| U-09 | content_semantics/role.py:65,72,79 | no caller | only tests/unit/content_semantics/test_semantics.py:54-56; comment in occupation_change_scorer.py:11 (8a's file) names is_civilian |

## Docs naming the branches
01_entity_anatomy.md ~250; 04_strategic_cognition.md ~728, ~927; adventure_routing_contract.md:95; 05_world_evolution.md:94-95; parity social_narrative ~3845, strategic_cognition ~2700 and ~2833.

## After the kit (2026-12-23)
- Findings from the dumps and the saved data: `evidence/dump_findings.txt` and `evidence/item_answers.txt`. No R3b defect found; every first difference traced is the removed role-1 hire cost.
- SimQ rows (all 891, pin, base, head): `evidence/r3b_simq_rows.jsonl`. Kit test results of both arms and the three failing logs: `evidence/kit_*`.
