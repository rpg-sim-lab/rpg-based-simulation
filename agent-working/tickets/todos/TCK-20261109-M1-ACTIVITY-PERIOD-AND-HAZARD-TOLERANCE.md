---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
phase: open
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE

## Title
Each kind has an activity period, and each body has a hazard tolerance

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1: "An activity period per kind, and hazard tolerance per body."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Declare the activity period per kind and the hazard tolerance per body in content.
2. Wire their readers.
3. **Shape of the activity period (owner, 2026-12-12, #1093 7651559173):** day and night are a factor on scores. The kinds' active periods (SURV-08, Q5(a), 2026-11-17) become per-kind numbers in data, read by one shared formula that replaces the flat +30 night sleep bias (src/ai/goals/scorers.py). No day/night branch and no branch per kind or period in decision logic. rpg-designer shapes the formula so that the cognition milestone's scored proposals can reuse it (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA).
4. **Prediction sheet before any code (owner, 2026-12-12, #1093 7651596373), for sleep, food and time of day, all kinds:** one table of the numbers (need growth, action costs and recoveries from current data, plus the proposed per-kind factors); per species the expected action chain over at least one full day, with rough ticks and crossover points; the standard scenes (calm day, hungry at night, wounded with an idle enemy in view, attacked while starving, knows no food); the paper checks (nobody starves in the calm case, no flip-flopping near a crossover, species differ visibly, time is left for goals beyond survival); and what paper cannot show. The owner sees it before code starts. The full sheet for all goals belongs to the cognition milestone.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- (Split 2026-12-12: hazard tolerance moved to TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE; what follows applies here to the activity period and the sleep fixes only.)
- Both are declared in content and read by decisions, with no name branch and no day/night branch: changing a kind's period is a data change only.
- A run compares each species' actual timeline with the prediction sheet, and the differences are explained.
- A test pins one kind active by night and one by day.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (reuses the formula)
- TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE (lands together with the factor: without it the factor hardly reaches bodies that have no payable bed, and alone it would widen TCK-20261030)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
content schemas, src/strategy/, hazard handling

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
- 2026-12-12: prediction sheet by rpg-designer, with the owner: `day_night_factor_design.md` (sha256 70b72d9b), tables 3174d128, calculator b35325e9, in the main checkout's `.claude/handover/drafts/rpg-designer-day-night-factor/`; move them into this ticket's staging artifacts when work starts. Its main finding: the factor, the rest-on-the-spot fix (TCK-20261123) and sleep's own wake and urgency numbers must land TOGETHER. The fix alone would widen TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED. Owner answers (2026-12-12, #1093 7652019492): sleep until debt 5 with the urgent rise at 83-98; other goals at 0.2 in deepest rest; strength 1.0 for every kind first; and the day kinds' sleep hours are fixed on paper BEFORE code (mostly late evening and night, no midnight work shift on a calm day). If the recalculated sheet passes the same checks with these values unchanged, the code plan follows without a new owner yes; a changed value goes back to him. The first run compares real days with the sheet (its section 10 signals), including deaths while asleep.
- 2026-12-12: sheet v2 (59391333): peaks 15 (day kinds) and 3 (night kinds), approved values unchanged, checks pass. File-by-file change list for the plan: `code_change_list.md` (d53cfe6e), same folder. Owner (2026-12-12, #1093 7652092887): being hit WAKES a sleeper, every kind, in this change, in its own commit so it can be reverted and measured apart. Shape (owner, relayed by the lead the same day): not "if hit and asleep, then wake", but ONE general interruption rule driven by numbers in data: a stimulus has a strength, the held action has a hold strength, and when the stimulus beats the hold the body decides again; the rule never says what it does next. M1 scope: sleepers only, two stimuli (a hit, from `last_hit_tick` and `last_hit_attackers`; and hunger, with today's wake line of 57 expressed as numbers). A hostile merely in view is no stimulus. Today only pressing hunger wakes a sleeper (src/engine/scheduler.py `_is_need_woken`). TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET is related. A collapse also lasts longer (about 930 ticks instead of 390).
- 2026-11-21 (rpg-designer finding, via rpg-planner; inspected by rpg-planner-ubuntu at e72270894 and 87792e3e8): no code at either sha declares a kind's active period. SURV-08's periods exist only as owner text (Q5(a)). The O3 trace (TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES) measures rule R5 against a kit-side copy of that table. An R5 miss there is tagged "SURV-08 law MISSING in code" and is evidence for this ticket either way.
None yet.

## Test Summary

## Files Changed

## Completion Summary
