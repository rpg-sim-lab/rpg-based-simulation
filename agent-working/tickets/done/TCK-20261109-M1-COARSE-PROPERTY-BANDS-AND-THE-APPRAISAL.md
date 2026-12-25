---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL
phase: done
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL

## Title
Kinds carry a property model in coarse bands, as schema and content, and subjects appraise each other by it

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1: "The property model in coarse bands, as schema and content" and "The appraisal."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Write the band schema (rule work first), then the content for every kind.
2. Build the appraisal that reads the bands in place of names.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- Every placed kind declares its bands in content.
- The appraisal reads only bands and perceived state, never a name.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
content schemas, src/strategy/ (appraisal)

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
- 2026-12-17, BUILD ORDER (rpg-designer, draft main-checkout .claude/handover/drafts/rpg-designer-item2-build-order.md, sha256 cca08c68982b3202..., inspected at origin/main). Recorded by rpg-planner; dispatch to lane A after S3 #1154 merges. Owner pace: #1093 7799439206.
  - **The seam:** item 2 builds `judge_power` and routes every caller through it. TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM closes into this ticket. That ticket's step B only reads the seam; its "v1 delegates to can_overcome" clause and its allow-list become moot. C5b later layers the seam behind its flag with the same signature.
  - **PR1 (no hash move).**
    - S0: power-band cut points on `true_power`, in data (owner A, 7305832579); the band step; danger, speed, temperament and group_habit, with a validator; a level-1 band check per kind (a list for the designer, not a build failure).
    - S1: `judge_power` returns `PowerJudgement {perceived_band, own_band, can_overcome, basis OBSERVED|FOUGHT|KIND_BELIEF, confidence}` (confidence is a data constant per basis, with no M1 reader). Kernel spec points 3-4; a tie is no. Company = 2 or more bodies within 4 tiles that the observer gives the same hostility verdict as the other (kind-neutral). A pure function, with unit tests.
  - **PR2 (one measurement).**
    - S2: route `appraisal.can_overcome`, OUTMATCHED (`tactical_threat` :93-94), CombatPosture (own `true_power` × step^(band difference)), the risk evaluator, the selector and `capability_estimate`. Source test with an empty allow-list; the xfail is removed.
    - S3: KindExperience; closes TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER.
    - S4: Bible 13.2/13.3/13.6/13.9 and its header, the catalog, parity, divergence and the register, all in the same PR.
    - S5: pre-registered counts B1-B6. Re-read TCK-20260915-COMBAT-RISK-EVALUATION-ACCEPTABLE-AT-3X-MISMATCH and the kill reward (the band already carries the level, so the reward must not pay for the level twice). A fix that changes what a kill pays goes to rpg-designer before the run.
  - **Out of item 2:**
    - Spec point 7 (hostility: same-faction no-predation, and faction-first for monsters) moves to item 6 R2.
    - Own-side allies stay with town defence step B.
    - Memory that goes out of date stays with C5b.
None yet.

- 2026-11-17 (rpg-planner; owner #715 6937049127 Q8 (a)): this item keys kill XP and gold to the defeated body's power band and level. AC: Bible 02's kill-reward table is rewritten ONCE to the new rule (it omits the hostile-first step today; TCK-20261117-BIBLE-02-KILL-REWARD-TABLE-OMITS-THE-HOSTILE-FIRST-STEP marks the ledger row divergent first), and the reward ledger row returns to verified with a pinning test. Q9 (a): movement priority is removed (equal priority, id tie-break). Q10 (a): a tie means cannot overcome.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
Built and merged: PR #1172 (commit 6afdc835c) and PR #1203 (commit a166462ad). Its known misses are row D5 of the M1 disclosure draft (branch `codebase-m1-record-docs`); its parity ledger rows come at the milestone review.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL: close, done
```
