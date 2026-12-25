---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT
artifact_type: investigation
date: 2026-12-25
tags: [combat]
---

# Investigation (source read)

Only `CombatActions.execute_attack` called `apply_combat_learning`; `SkillActions.execute_skill` returned its updates without it. Opportunity and group blows (movement) and the area attack also resolve their own updates without it.
