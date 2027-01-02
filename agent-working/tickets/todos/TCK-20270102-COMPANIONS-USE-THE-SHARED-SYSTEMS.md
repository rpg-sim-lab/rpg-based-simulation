---
status: active
phase: open
date: 2027-01-02
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-COMPANIONS-USE-THE-SHARED-SYSTEMS
tags: []
---

# TCK-20270102-COMPANIONS-USE-THE-SHARED-SYSTEMS

## Title
Joining, following and guarding companions is chosen, judged and noticed the way everything else is

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Request Summary
rpg-designer looked for features that go round a shared system (rpg-private#2 8303224790). Companions and groups do it four times. Read in the code on main 5ebbfd2769; nothing was run.

## Scope
1. Choosing: teaming up compares a score for going alone with a score for going together in a phase of its own. It becomes one offer among the body's wishes.
2. Choosing: guarding the leader and coming back to the group run when no strike has won, without being weighed. They are weighed like the rest.
3. Can it win: the need for help uses health limits of its own. It asks the one judgement of a fight.
4. Noticing: the leader and the members are read at their true place, in sight or not. A body knows where it saw or heard of them last.

## Out of Scope
New group behaviour, lasting groups, wars. Any new number beyond what the shared systems need.

## Acceptance Criteria
- For each of the four: the feature's own rule is gone and the shared one decides, shown by a real-kernel scene with two kinds of body and a control.
- A follower that has lost sight of its leader goes to the place where it last knew it, not to its true place.

## Related Tickets
- TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK
- TCK-20261224-A-PARTY-FOLLOWER-IS-DRAWN-TO-ITS-LEADERS-FINISHED-OBJECTIVE
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE (first: it makes the judgement that 3 asks)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
None.

## Related Code Areas
Cooperation, the tactical turn of a group member, world groups.

## Assumptions / Open Questions
- Goes with the first delivery on groups and looks at the older tickets of that area together with these four. Not urgent.

## Durable state, lifecycle and clocks
Nothing new is planned; a last known place of a companion uses the existing memory of creatures.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
