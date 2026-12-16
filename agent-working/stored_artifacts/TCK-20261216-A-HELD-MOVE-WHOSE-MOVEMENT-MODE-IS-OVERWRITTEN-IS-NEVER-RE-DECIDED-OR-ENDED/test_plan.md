---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED
artifact_type: test_plan
tags: [combat]
---

# Test plan

## Unit (tests/unit/engine/test_held_move_mode_overwrite.py, new)
Each through `ApplyPath._apply_entity_update`, failing on main where marked (F):
1. (F) PURSUE move + `_walk_to` update: task idle, new WANDER target kept.
2. (F) PURSUE move + merged executor re-emission and `regroup_to_town_update`: task idle, town target kept.
3. (F) flight-guard RETREAT pin over a PURSUE move: task idle.
4. Keeps the task: `reaffirm_move_update`; KEEP_WALKING; PURSUE to INTERCEPT with its task; same-mode walk (Q2); no navigation update.
5. A TaskUpdate carrying only `approach_set` still fires and keeps the approach rule of `approach_after`.
6. Non-ENTITY_MOVE bodies (idle, ENTITY_ACT ATTACK) are untouched.
7. (F) Dead target after an overwrite: no held ENTITY_MOVE remains; the scheduler gives the body ENTITY_BRAIN.
8. A real pursuit still gets the #1139 cadence wake.
9. If Q1(b): a body with items holding a move gets no town fallback, on both call sites; an idle one still does.

## Apply-path test (same folder, see plan Q3)
An AST scan: `extract_patches` is applied to an entity only through `_apply_entity_update_to_dict`, so no apply route skips the rule.

## Kit (after plan OK; rpg-planner's slot through host_ask.sh)
- Usual S10 kit, with @slow in touched domains (at least tests/mechanic_scenarios and tests/unit/engine) listed in the PR body.
- Every test naming a changed module (apply.py, candidate_selector.py, and intelligence.py if Q1(b)), import_contracts ci, mypy, code health.
- Twin diff on the 3 gate worlds.
- The 3 observed cases, base vs head, stuck ticks: hero_guild s42 500t body 10, crowded s456 200t body 16, urban s456 500t body 17.
- Count of rule firings by written mode, and bodies ended more than once (Q1).
- Hunger rows if the diff moves food behaviour.
- SimQ anchor sample (behaviour PR).
