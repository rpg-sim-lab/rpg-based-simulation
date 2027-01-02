---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES
artifact_type: investigation
date: 2027-01-02
tags: [cognition]
---

# Investigation

- `seeking_project_id`: written nowhere in `src`, read only in the detector (name search on 5612b462eb; rpg-designer found the same).
- `information_providers`: the apply step carries it; no world file and no builder fills it. Only tests do.
- `intelligence.py`, goal scoring: with no free place a goal that needs a new one is left out before the pick; only an escalated need displaces.
- A failed lead writes the question anew (`lead_contradiction.py`), reason `lead_contradicted`, priority 0.7.
- Scene by the subagent (hunger 30, coin, known inn, 300 ticks): with none or two stuck projects human and goblin eat at tick 30; with three the human never eats and the goblin at tick 290.
- `RETIRED_PROJECT_KINDS` in `expire_suspended` is the model for ending records of an old save.
