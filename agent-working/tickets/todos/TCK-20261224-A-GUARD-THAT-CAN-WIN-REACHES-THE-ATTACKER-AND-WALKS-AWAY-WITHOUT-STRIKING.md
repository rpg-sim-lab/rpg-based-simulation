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
A guard never strikes a wild creature that is attacking somebody else, even one it can clearly beat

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
Found by rpg-implementer-ubuntu-3 in a staged kernel scene on main's code and repeated by rpg-planner-ubuntu (relayed by lead-planner-u24, 2026-12-24): a guard with 300 hp answers an attack by a 45 hp wolf, reaches it, never hits it and walks away. It is not caused by #1289. Traced the same day: the rule on wild creatures leaves the guard and the wolf without any relation. An orc attacker is struck.

## Scope
1. The trace is done (Assumptions).
2. DECIDED by the owner, 2026-12-24 (#1093 8030095425), "Yes, for every kind": a body that knows of an attack on its own side may fight that attacker when it is a wild creature, and the attacker may fight back. Animals that attack nobody are left alone and fights between people do not change.
3. The rule text is in CONFLICT-03 (amendment "defending one's own side", worded by rpg-designer) with one line in CONFLICT-05. The owner also said yes, 2026-12-24 (#1093 8030563932), to both details: the attacker may still be struck while the report lasts (at most 300 ticks), and an animal that only struck back counts as an attacker.
4. A plan with a design-fit review (its summary goes to the lead), then code. Conditions for the plan:
   - One shared answer for FOUR readers: the relation, the attack permission, the goal's own test that the holder is hostile to the reported attacker, and the test that drops a report on arrival when the source is not hostile. The last two read the faction verdict, so today a faction at peace with animals never answers a wolf that bit one of its people. It must: peace protects a victim, not an attacker.
   - The new reason does not hide WARY or THREATENING. A body that judges it can win strikes before it leaves, even when the attacker threatens it (rpg-planner and rpg-designer, 2026-12-24, wording inside the owner's answer; no owner question). A deer that cannot win still flees.
   - LIMIT until slice 2 of the scored brain: a body that judges it cannot win gets no target from this reason, whatever the attacker's kind. The rule itself allows a defender to weigh standing (AGENCY-07), so this is a limit of the code, not of the rule. The same change writes it in the Bible's limits.
   - The four readers share the REASON. "Can win" decides only whether the holder gets a target; the attack permission does not ask it. Unit test: the holder cannot win, no recent hit, neither hunts the other: permission is true both ways, and neither gets a target.
   - The reason is a relation of its own, not the faction one.
   - Extra controls: a wolf at the place of a report that names nobody is left alone; packmates do not turn on a wolf that bites a spider; a guard strikes for a merchant.
   - Disclose: a defender's kill of a wolf is not a feeding kill and counts toward trauma; wild kinds have no defend weight, so a pack defends only against an attacker it already perceives. Ordinary wolves keep away from a healthy person, because a tie counts as "cannot win".
   - Further scenario rows: a guard of a faction at peace with animals strikes the wolf that bit its own; a body the attacker threatens and that cannot win still flees.
5. The plan (rpg-implementer-ubuntu-3, local f33f3d0c7) is agreed by rpg-planner-ubuntu, rpg-planner and rpg-designer on these terms. The rule text is on main (#1307, 1b94509f2), so the code may start. The strict xfail comes to main together with the fix.

## Out of Scope
- A defender counting its companions, and an attacker the guard judges stronger (TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK).
- Changing a safety pressure value for one kind.
- A second fix of a path that the scored brain's first slice deletes.

## Acceptance Criteria
- [x] The trace is in this ticket, and names the path that stops the strike with its control.
- [ ] The scene is on main as a strict xfail that cites this ticket, until the fix removes the mark.
- [ ] A real-kernel scenario with default flags: the guard strikes the wolf it can clearly win against. The scenario stages at least two attacker kinds (a wolf and an orc) and a defender that is not a person (a pack defending its own), and checks the strike itself, not only the approach (#1093 8030177117); it uses the shared scenario runner where that fits. Controls: a wolf that attacks nobody is left alone, and people-on-people pairs keep today's answer. It lands with the change that fixes the path.
- [ ] The limit line in the Bible that cites this ticket is removed by that change.

## Related Tickets
- TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (step A, done)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/capability-progression/conflict-combat.md (CONFLICT-03, decision 47)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
- src/engine/hostility.py
- src/engine/legality.py
- src/ai/goals/live_record_route.py

## Assumptions / Open Questions
- THE SCENE, as rpg-planner-ubuntu ran it on the src of 3e984abd1 (seed 42): a hungry `wild_beast_pack` wolf (45 hp, atk 12) hits a hurt `village_worker`; a `frontier_guard` (300 hp, atk 60, can_overcome True) stands 12 tiles off. The guard takes COMBAT_ENGAGE, walks there, steps back and forth 2 to 3 tiles from the wolf while the victim dies, stands beside the wolf from tick 25 to 38, then takes RESOLVE_BLOCKER and walks away. Script, on the ubuntu host and not committed: /data/vboxuser/rpg3-warm-out/contextual_attacker.py, args `strong wolf`.
- CAUSE, traced by rpg-implementer-ubuntu-3 on 3e984abd1; rpg-planner-ubuntu reran the five cases with the same results, rpg-planner read both gates in source:
  1. The relation: with a wild creature on either side the faction verdict is dropped, and the appraisal gives a body that can win and is not hungry no reason to fight, so the relation is NONE and tactics never lists the wolf as a target. (A wolf can eat a person: a guard that cannot win is WARY of it, and a guard at hunger 40 or more that can win may hunt it today, so the scene keeps the guard's hunger under 40.)
  2. The attack permission: the same drop, no recent hit between the two and no predation, so a strike would be refused.
  The goal does name the wolf (seen at tick 18, DEFEAT_ENEMY), so the goal and the two gates disagree. Safety pressure was 0.0 against 0.75 and no posture was recorded: the safety retreat, the watch posture and a missing re-point are ruled out.
- CONTROLS, changed for the one pair in the script only: relation forced, no strike in 45 ticks; permission forced, no strike; both forced, the guard kills the wolf at tick 28. A 150 hp orc with nothing forced (report seeded by the scene) is struck at tick 18. The first report, that an orc is not struck either, was wrong.
- NOT CONTROLLED: the steps back and forth look like the victim standing on the reported tile until it dies.
- Script on the ubuntu host, not committed: /data/vboxuser/rpg3-warm-out/guard_trace.py.
- It is a general reason to fight, not a guard exception. Permission stays the same from both sides.
- Told to the owner: towns will defend against wolves, and more wolves will die (disclosed, not a stop).
- The scored brain's first slice does not fix this: it compares strike with flight only for a target tactics already lists.

## Durable state, lifecycle and clocks
None expected.

## Problem
Guards come to a wolf attack and watch, even when the wolf is far weaker, so the town has no defence against animals.

## Approach
The rule text first; then one shared answer for both gates.

## Revert Path
The trace changes nothing. A later fix reverts with its PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
