---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING
phase: open
date: 2026-12-24
tags: [combat, cognition]
---

# TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING

## Title
A guard that can clearly win reaches the attacker it answers, never strikes it and walks away

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src 0-50; layers 1

## Request Summary
Found by rpg-implementer-ubuntu-3 in a staged kernel scene on main's code and repeated by rpg-planner-ubuntu (relayed by lead-planner-u24, 2026-12-24): a guard with 300 hp answers an attack by a 45 hp wolf, reaches it, never hits it and walks away. It is not caused by #1289. The known limit of town defence step A says only that a guard does not strike an attacker it judges stronger, so the gap is wider than recorded.

## Scope
1. Trace first, with no `src/` change. In that scene, list per tick from the first tick the guard is within 2 tiles of the wolf: the goal, the active objective with its target, the act it chose, the recorded reflex and its gate inputs, the threat terms that held, its power judgement of the wolf, its safety pressure, and any attack that was withheld and why.
2. Name the one path that stops the strike. One control: the same scene with only that input changed, and the guard strikes.
3. Then rpg-planner decides on the fix (see Assumptions).

## Out of Scope
- A defender counting its companions, and an attacker the guard judges stronger (TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK).
- Changing a safety pressure value for one kind.
- A second fix of a path that the scored brain's first slice deletes.

## Acceptance Criteria
- [ ] The trace is in this ticket, and names the path that stops the strike with its control.
- [ ] The scene is on main as a strict xfail that cites this ticket, until the fix removes the mark.
- [ ] A real-kernel scenario with default flags: the guard strikes the wolf it can clearly win against. Control: a wolf it cannot beat. It lands with the change that fixes the path.
- [ ] The limit line in the Bible that cites this ticket is removed by that change.

## Related Tickets
- TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN (the suspected path, seen from the attacker's side)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (slice 1, PR 2 deletes the suspected path)
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (step A, done)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-07)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
- src/engine/tactical.py
- src/engine/tactical_threat.py
- src/engine/power_judgement.py

## Assumptions / Open Questions
- THE SCENE, as rpg-planner-ubuntu ran it on the src of 3e984abd1 (seed 42): a hungry `wild_beast_pack` wolf (45 hp, atk 12) hits a hurt `village_worker`; a `frontier_guard` (300 hp, atk 60, can_overcome True) stands 12 tiles off. The guard takes COMBAT_ENGAGE, walks there, steps back and forth 2 to 3 tiles from the wolf while the victim dies, stands beside the wolf from tick 25 to 38, then takes RESOLVE_BLOCKER and walks away. Script, on the ubuntu host and not committed: /data/vboxuser/rpg3-warm-out/contextual_attacker.py, args `strong wolf`.
- REPORTED by rpg-implementer-ubuntu-3, not repeated: the same for a stronger wolf and for a 150 hp orc brute, which is plainly hostile; and the objective stays REACH_LOCATION on the report's place (the victim's own tile) and is never pointed at the attacker.
- CAUSE NOT TRACED. Candidates, read in source only:
  1. The answer is never re-pointed from the reported place to the seen attacker, so the guard has no target to strike. The objective above speaks for this one.
  2. The safety retreat: it asks only for a cautious body and any present threat term, not whether the body can win, and runs before a strike is weighed. It can explain the steps back and forth, but not the 13 ticks beside the wolf.
  3. The watch posture withholds the attack. It can explain the 13 ticks.
  4. The RESOLVE_BLOCKER that ends it is a known limit of step A (TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK). It comes after 13 idle ticks, so it is not the first cause.
- FIX RULE: if the trace shows candidate 2 or 3 alone, no fix is made here. Slice 1 PR 2 deletes both paths and compares strike with flee by the chance to win; the scenario of the acceptance criteria joins that PR, and this ticket closes with it. If candidate 1 or another path that PR 2 keeps plays a part, that part is fixed here as its own small PR.
- Slice 1 lets a guard strike an equal or weaker attacker only. A stronger one stays with step B.

## Durable state, lifecycle and clocks
None expected.

## Problem
Guards come to an attack and leave without a blow, even when the attacker is far weaker, so the town still has no defence.

## Approach
Trace the scene, then let slice 1 fix it if it owns the path.

## Revert Path
The trace changes nothing. A later fix reverts with its PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
