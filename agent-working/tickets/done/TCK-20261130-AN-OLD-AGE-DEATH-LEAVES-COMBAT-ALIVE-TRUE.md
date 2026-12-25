---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE
phase: done
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE

## Title
An old-age death sets active False and a death record but leaves combat.alive True

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R3

## Estimate
files 14; src 26 lines; layers 2

## Request Summary
Filed by rpg-planner on 2026-11-30 as a post-M1 finding, unclassified, from rpg-designer's kit review (drafts/rpg-designer-dead-body-zero-hp-kit-review.md, 5d9495bf). INSPECTED only, nothing run.

- An OLD_AGE death goes through lifecycle.py `_apply_death` only: it sets active False and a death_record and never writes combat.alive (vacancy.py:46 and test_death_ends_live_projects say so). So the body keeps hp > 0 and combat.alive True, and any reader of combat.alive alone sees it alive; the passive branch may heal or starve it (the dead-body guard of TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN keys on combat.alive, so it doesn't cover it).
- Executed 2026-12-24 (review of TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT): a 50 HP body at its maximum age, through lifecycle and the apply step, keeps 50 HP and combat.alive True, with active False and an OLD_AGE record, on that tick and later ones.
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
`agent-working/stored_artifacts/TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE/`

## Related Code Areas
- src/systems/lifecycle_systems/lifecycle.py, src/observability/death_ledger.py, src/observability/hard_law_monitor.py, src/core/death_cause.py, src/economy/vacancy.py

## Assumptions / Open Questions
Ruled; see Ruling. Condition 1's "hp stays" was replaced on 2026-12-25 (rpg-designer agrees): health goes to 0 at an old-age death; the rest of condition 1 stands.

## Durable state, lifecycle and clocks
No new durable field. An old-age death now writes `combat.alive` False on the death tick, so it also leaves a corpse. State hashes move where a body dies of old age; no gate world reaches maximum age.

## Problem
A body that died of old age was inactive with a death record but read `combat.alive` True (src/systems/lifecycle_systems/lifecycle.py, `_apply_death`): no corpse, its goods out of reach, and readers of `alive` saw it living.

## Approach
The lifecycle writes `alive_set` False and nothing else; the health rule and the corpse step every other death uses do the rest. The death ledger books the health under old age.
Leaves out: the heir taking only what fits (the goods ticket). An heirless old body's goods now reach its corpse, so that part of the goods ticket is done here.

## Revert Path
Revert the PR: old age stops writing the combat update; no data shape changes.

## Implementation Notes
- Built on the heal branch: an `alive_set` False write gives 0 HP by its rule.
- A first addition to the apply step's hunger branch was dropped: `LifecyclePatch` already clears a stale passive cause.
- The same-tick DEFEAT / hazard / starvation case and the event that may mark a non-lethal blow lethal are limits lines.

## Test Summary
Result: old-age scenario 2 pass, unit 5 pass, ledger rows pass; wide run (engine, observability, resource, economy, strategic, progression, api, architecture, static, mechanic scenarios, two integration folders): 7133 passed; the 14 old expectations since updated; 3 others pass alone: `test_live_anomaly_worker::test_worker_lifecycle_in_process` (its memory limit under two workers), `test_simulation_mining_pipeline::{test_pattern_mining_engine,test_priority_scorer_and_backlog}` (DuckDB memory cap, TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP). Type gate and code health OK.
The changed expectations follow from the ruling of 2026-12-25 and are listed in the test plan, with a 15th from a test that reached main later (split-stack heir: old, no corpse and goods on the record; new, one corpse with them).

## Files Changed
See Related Code Areas; docs: ch01, ch02, known_limitations, hard_law_monitor, api_protocol_contract; tests as in the test plan.

## Completion Summary
An old-age death is a death like any other: 0 HP, not alive, one corpse with its meat and whatever no heir took, no hit, reward or violent effect. The hard law no longer excludes it.
Known gap: an estate still goes to the heir whole or not at all (the goods ticket).
