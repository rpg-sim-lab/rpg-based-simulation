---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES
artifact_type: plan
phase: inprogress
date: 2026-12-17
tags: [testing]
---

# plan for TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES

Approved by testing-planner (with conditions) before the code was written.

1. Alias: rewrite the AST first. `from .. import EntityRole|Faction as X` at any depth, module-level `X = EntityRole`, and `E.EntityRole.M` become the plain enum name.
2. Int: the other operand passes `_subject_word`, the named side is an int (not a bool) or an all-int tuple, set or list. Name from `src/core/enums.py` read with `ast`, else `int=N`.
3. Table: a dict literal whose keys are all content ids (roles, factions, species, `camp_spawn_kind`). A missing or empty source raises.
4. Allowlist rows with stages ruled by rpg-designer and accepted by rpg-planner.
