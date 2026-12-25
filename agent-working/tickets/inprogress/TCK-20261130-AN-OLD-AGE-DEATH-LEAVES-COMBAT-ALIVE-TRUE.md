---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE
phase: open
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE

## Title
An old-age death sets active False and a death record but leaves combat.alive True

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30 as a post-M1 finding, unclassified, from rpg-designer's kit review (drafts/rpg-designer-dead-body-zero-hp-kit-review.md, 5d9495bf). INSPECTED only, nothing run.

- An OLD_AGE death goes through lifecycle.py `_apply_death` only: it sets active False and a death_record and never writes combat.alive (vacancy.py:46 and test_death_ends_live_projects say so). So the body keeps hp > 0 and combat.alive True, and any reader of combat.alive alone sees it alive; the passive branch may heal or starve it (the dead-body guard of TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN keys on combat.alive, so it doesn't cover it).
- Executed 2026-12-24 (review of TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT): a 50 HP body at its maximum age, through lifecycle and the apply step, keeps 50 HP and combat.alive True, with active False and an OLD_AGE record, on that tick and later ones.
- Not reachable in the gate window (default max_age 70 x 288,000 t).
- Why it was missed: the first wording of the second hard-law flag would have fired on every old-age death; it is now narrowed to exclude OLD_AGE until this ticket decides.

## Scope
1. Designer's ruling: is combat.alive True after an old-age death a defect (make old age write alive False: a behaviour change, owner ask) or by design; who reads combat.alive without active or the record.
2. The fix or the statement that it is by design, with the law's OLD_AGE exclusion reviewed.

## Ruling
Ruling (rpg-designer, relayed by rpg-planner, 2026-12-25; by reading, nothing run): DEFECT. Nothing about an old body differs from another: no burial rule, food by the same taboos, rising by the same source kinds and chance, meat by kind, the heir first and then the corpse.

1. Old age writes alive_set False only. hp stays; no combat outcome_kind and no damage, so no kill reward, no grudge, no violent-death effect on the region, no danger report. death_record stays OLD_AGE.
2. Merge it into the body's pending update and keep that update's other combat fields.
3. The corpse comes from the existing alive-to-dead step in apply_plan, not from a second maker. Exactly one corpse per body.
4. LAW-DEAD-BODY-READS-ALIVE drops its OLD_AGE exclusion in the same PR. Correct the comments in vacancy.py and hard_law_monitor.py that become false, and give ch02's Death section a line on old age. Divergence 2.256 waits for the milestone.
5. The repro runs before the fix. Tests: with an heir (goods once, none copied); no heir (goods and meat on the corpse); a kind without meat; no reward, grudge or region effect; one tick later still dead, not healed, no second corpse; control just under the maximum age. At least two kinds in the kernel scenario.

In this PR the heir follows today's rule; "the rest lies with the corpse" comes with the goods PR. Pin only what holds in each.
Not in this PR: a body that reaches its maximum age on the same tick as a DEFEAT, hazard or starvation death is recorded as OLD_AGE, because only KILL overrides it (ch01 wants the first sufficient cause). Write one limits line for it.

## Out of Scope
- The dead-body-heals fix itself.

## Acceptance Criteria
- A ruling is recorded; if it is a defect, an executed repro before any fix.

## Related Tickets
- TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN, TCK-20260928-NATURAL-AGING-DEATH-DUAL-WRITER-RACE (done, 2.59)
- overlap scan: search_docs (old age death combat.alive): 2.59 and 2.61 are done; nothing open covers it.

## Related Docs
- docs/simulation/lifecycle_systems_contract.md, docs/guidelines/intentional_divergences.md 2.59, 2.61

## Related Stored Artifacts
None.

## Related Code Areas
- src/systems/lifecycle_systems/lifecycle.py, src/engine/apply.py

## Assumptions / Open Questions
- Unclassified until the designer rules.

## Durable state, lifecycle and clocks
- None new expected.

## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
