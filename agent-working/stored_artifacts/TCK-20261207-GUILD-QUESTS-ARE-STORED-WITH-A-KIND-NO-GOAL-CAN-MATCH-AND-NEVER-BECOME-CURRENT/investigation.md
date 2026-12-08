---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT
artifact_type: investigation
tags: []
---

# Investigation: why a guild quest never becomes current

Written at close, 2026-12-08, from the notes made before the build (inspected on origin/main a1b596a52).

- `route_live_record` is given the goal candidate, whose kind is a `GoalKind`. `same_kind` needs both sides to be `ProjectKind` or neither, so no goal matches a `ProjectKind.QUEST` record. Typing the kind alone cannot make a quest current.
- The adventure route's candidate is `GoalKind.ADVENTURE_ROUTE`; it becomes `ProjectKind.QUEST` only afterwards, as a new record. World-authored quests are never matched either.
- A guild quest has no objectives, so even a current one would move no body.
- Second defect: on reward only `quest_status` moved. `ProjectState.status` stayed ACTIVE, so the record held one of the 3 live slots for life.
- `quest_to_project` has no caller in `src/`.
- On Python 3.13 an f-string of the typed kind prints `ProjectKind.QUEST` (replay fingerprint text, cognition graph label). Canonical state and replay chunks store `quest`.
