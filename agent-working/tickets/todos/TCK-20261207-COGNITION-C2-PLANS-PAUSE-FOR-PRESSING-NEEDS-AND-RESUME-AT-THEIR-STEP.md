---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP

## Title
Cognition C2: one Plan model with two tiers, where pressing needs pause a plan and it resumes at its step

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): slice 5. Changed against the design: a plan ends by failure, not by a score under 20. A step fails when it is blocked or refused, when the body had to flee from the step's own target, when it is overdue (3 times the expected time, pauses not counted) or when the thing is seen gone. The project that was interrupted is the one resumed, and a paused step does not expire after 200 ticks. One errand per step, as a typed count on the step with its limit in data. The bid "follow my plan" (25 + 25 x strength; the higher of the two bids counts) with the aim taken from one data row per kind (strength 0.5) until slice 6, replaces "a step enters as an ordinary candidate".

Slice C2 (design §3, §15.3-15.6). Owner Q2.1 (guaranteed resume, a ch04 law change), Q2.2 (plan_max_steps 8) and Q2.3 (an opportunity pauses a plan by margin) were answered yes. It retires the CommittedIntention reader and the goal_queue.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
1. The Plan model, with a typed PauseCause and TargetSpec (design §15.4).
2. One plan_transition function, with a rule per ProjectEnd.
3. A step is carried out through the plan's own bid (see the order in force above).
4. Stub A = the drive vector; stub resolvers read known_places and leads.

## Out of Scope
- Ambitions (C3), body beliefs (C4), can-beat (C5).

## Acceptance Criteria
- [ ] Named test with a control (review finding 1): another goal of the same kind, with a nearer target, does not end the step's project.
- [ ] Named test with a control (review finding 2): a body whose places fall to one from hunger keeps its step's project, and resumes it.
- [ ] A second species with its own land keeps the same plan by its data row only, as its own test row.
- Before code: one design review reads the ambition, plan and weariness records together; the reply goes to the lead. Brief: `records_review_page.md` in this ticket's stored artifacts.
- Real kernel, two kinds: an errand interrupted by hunger and by a danger is resumed at its step and finished; a control without the plan is not. A second kind of plan is added by data only.
- One test per failure reason, each with a control where the step does not fail.
- Measures M2 (resume rate) and M3 (chain depth) are read against the baseline.
- Starvation and exhaustion guard rails hold, with hunger rows per the 11-19 rule.
- The ch04 change and divergences 2.212, 2.143 and 2.228 are updated.
- A plan's "gather the inputs" step whose stub resolver finds no known place for an input opens the kind=material need that `lead_search._wanted_searches` reads, so the S3 guild region walk and look can start (owner decision #1093 7791882043; added by rpg-planner 2026-12-17). Unit test: a gather step with no known place yields exactly one material need naming the input.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY
- M1 item 4 (known_places, the stub resolver source)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/systems/strategic_systems/intelligence.py, project_switch_rules.py, src/core/strategic.py

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
Plan records on StrategicComponent, plus plan_ref in ProjectState.canonical_extra (design §12, §15.2).

## Problem
Survival out-scores every plan, and suspended work dies.

## Approach
Plans pause and resume.

## Revert Path
Revert the PR.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** First part merged in #1460. The rest serves ambitions, which come after T2. Keep in mind: Pausing and resuming a plan at its step.
- 2026-12-27 (rpg-planner): design review of the ambition, plan and weariness records done, verdict FITS WITH NOTES (design_fit_review.md in this ticket's artifacts). It settles where brief, design and tickets disagree: a step's project does not expire while its plan is paused; weariness is its own record, not the boredom field; a minimal ambition from a data row comes with this slice, not slice 6; a paused plan has a limit. Order of the slice: (1) TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES; (2) a wolf keeps a plan to hold its land; (3) one errand per step, and gather and sell; (4) a step can fail for four reasons. Tickets for 2 to 4 are filed when the one before is merged.

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261207-A-DETOUR-THAT-ENDS-RESUMES-THE-FIRST-SUSPENDED-PROJECT-NOT-THE-ONE-IT-INTERRUPTED: when a detour ends, resume the project it interrupted, not the first suspended one: cause confirmed at file and line, a test, Bible chapter 04 and the parity entry.
- Carries TCK-20261207-COMMITTED-INTENTION-HAS-A-READER-BUT-NO-PRODUCER-AND-NEVER-COMPLETES: remove the committed-intention record that has a reader and no producer: report the count, record the ruling, and ask the owner before any test expectation moves.
