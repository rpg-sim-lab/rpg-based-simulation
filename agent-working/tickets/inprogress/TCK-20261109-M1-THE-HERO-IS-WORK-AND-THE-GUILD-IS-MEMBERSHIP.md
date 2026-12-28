---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
phase: inprogress
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

## Title
A hero is a person doing adventuring work, and the guild is a membership people join and leave (decision 63)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Roadmap §12.3 milestone 1, decision 63: retire the hero role and the hero-guild faction as kinds of being.

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Hero becomes work, through occupation, not a kind or role.
2. The guild becomes a typed membership with join and leave.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- No decision reads a HERO role or the hero-guild faction as a kind.
- Membership is durable typed state with a lifecycle and tests.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261001-EPIC-DEHERO-ROLE-GATED-PRIVILEGE-INVENTORY (adopt)
- TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/m1_kernel_spec_item_8.md (this item's own kernel spec, stages, own-job counts and inventory; drafted 2026-12-15 by rpg-planner-ubuntu from accepted-v2, rulings #634 7738523355)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
src/core/, guild and membership systems

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Done together with TCK-20261224-ITEM-8-STAGE-8E-THE-HERO-GUILD-FACTION-IS-DELETED-ONCE-NOTHING-READS-IT; both stay open because rows elsewhere name this ticket as owner. Jobs, guild membership, town councils and the lost hero privileges are done tickets; 8e is the open stage. Keep in mind: Row L5: no town can be declared for the orc clan or swamp tribe. Check first: the stage list in m1_kernel_spec_item_8.md against the done tickets.
- 2026-12-15, owner dispatch yes #1093 7737836215 (item 3), relayed to ubuntu's lead on #634 7737844717. The ubuntu RPG seats build it. The order is rule text and kernel spec, then investigation and plan, and the plan goes to rpg-planner before Implement. It merges only after TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN and TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS. Until the re-anchor merges, it does not touch movement, held-pursuit or combat files, or grade_anchors.json. Its own SimQ moves are re-pinned in its own PR, attributed, against the post-re-anchor main.
- 2026-12-15, stage asks (lead-planner-u24, under #1045 7580614369): 7737836215 dispatches the whole item, so stages 8a0-8e need no separate owner asks. The 12-02 line in the accepted rule text ("each code stage is its own owner ask") predates that rule. Each stage's PR is still an owner merge, brought by the lead, and any new design question (such as same-kind multiple memberships) goes to the owner. Inputs are on evidence/item8-rule-text-inputs f17b43ae7; accepted-v2 3bd182b9 supersedes draft2 45f599a7. Implement waits on item 7's code step, except for stages rpg-planner rules independent.
- 2026-12-02, owner answers #1045 7332882672 (ask m1close/item8_hero_work_guild_membership_owner_ask.md 4a3aa0e5; designer draft2 45f599a7 section 5): the recommended option on all six. Q1 A, adventuring is the person's own decision as an occupation; Q2 A, the starting adventurers begin with it as the world's past; Q3 A, nothing is gated by membership; Q4 A, town_council owns towns and treasuries and the guild only its building; Q5 A, no death is remembered more for a label; Q6 A, wits band medium or more spend points, others grow by aptitude. Q7 (dragonkin) was answered as item 7 D. Rule text only; code steps are their own asks.
None yet.

## Test Summary

## Files Changed

## Completion Summary
