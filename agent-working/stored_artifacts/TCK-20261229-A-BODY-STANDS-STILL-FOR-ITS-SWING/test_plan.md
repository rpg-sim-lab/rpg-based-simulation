---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
date: 2026-12-29
tags: []
---

# Test plan

Unit: length from share (11 and 6 ticks, hungry body, at least 1); load checks (share 0, 1, unknown column); price at the start and not at the end; refused start costs what it costs today; each reason of a lost blow; a hit, a wish to flee and a new enemy do not end a swing; a push-aside and a swap refused; save and load in the middle.
Scenes, real kernel, each with a control (the old code or a share near 0):
1. Two fighters standing still, two kinds: as many blows as today over 200 ticks.
2. A wolf after a walking person, a goblin after a walking orc: clearly fewer hits than today, more than one, some land with the target out of reach.
3. A body killed in its swing lands nothing.
4. A target that enters a building in the swing is not hit.
5. A target that steps away in the tick the swing starts is hit at the end.
6. A landing in a tick in which nobody else acts.
7. A striker hit in the middle of its swing weighs that hit when the swing is over.
8. Two equal fighters, one starts: the other sees it and its own blow lands at most 2 ticks after the first. Control: the target asleep answers only after the hit.
9. An archer shoots at a body that works: the body decides before the arrow's hit lands; a striker of no hostile kind likewise.
Unit: a plain blow, then a long skill, on a hungry body: the hold lasts.
Slow scenes of combat and movement. mypy over changed files.
