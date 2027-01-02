---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-A-HURT-MEMBER-COSTS-THE-LEADER-NO-TRUST
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-HURT-MEMBER-COSTS-THE-LEADER-NO-TRUST

## Title
A badly hurt member does not cost the leader the trust of the whole group

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
Found by rpg-designer by reading at 5612b462eb; nothing was run and how often it happens is not measured. While any follower is under a quarter of its health, or trusts the leader less than a fifth, the group counts as "member abandoning", and every follower loses 0.25 trust in the leader and gains 0.3 grudge on every tick of it. Healing takes many ticks, so trust is soon gone, and low trust then keeps the state going until the group ends. Nobody leaves the group through it, and the leader did nothing wrong.

Ruling (rpg-designer): the penalty goes. Being hurt is no betrayal. An opinion of somebody changes once, from something he did.

## Scope
1. The whole penalty goes: no loss of trust and no grudge for a badly hurt member, for a member with low trust, or because the leader died (rpg-designer's complete ruling, 2027-01-02). That the group ends when its leader is lost stays.
2. The group chapter says what is true: today nothing makes a member leave by itself, and defection cannot happen because nothing writes its record.

## Out of Scope
Joining an existing group, leaving by one's own decision, weighing an invitation, groups that last beyond their task: they wait for the group layer (rpg-private#2 8297666119). This ticket is a plain repair and waits for none of it.

## Acceptance Criteria
- Real kernel, default flags, a live group of two kinds with one follower under a quarter of its health for 50 ticks: the trust and grudge of every follower towards the leader are unchanged. Control: the same group on the old code loses trust (the red run is written into the ticket).
- A group whose leader dies still ends as today; no follower loses trust in the dead leader or keeps a grudge against it.
- Watch: how long groups last. Wrong if: groups end as soon after a wound as before.

## Related Tickets
- TCK-20261229-A-BAD-FEELING-LOWERS-A-PARTNERS-TRUST (same records; build after each other)

## Related Docs
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
None.

## Related Code Areas
the cooperation phase; the group cohesion service

## Assumptions / Open Questions
- None open. Whether a healthy follower's low trust should end the membership belongs to the group layer.
