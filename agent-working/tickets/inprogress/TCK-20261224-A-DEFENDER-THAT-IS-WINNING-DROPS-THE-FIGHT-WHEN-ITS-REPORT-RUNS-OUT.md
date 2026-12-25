---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
phase: inprogress
date: 2026-12-24
tags: [combat, cognition]
---

# TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT

## Title
A guard that is winning drops the fight 300 ticks after the last known bite on its side

## Status
INPROGRESS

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
Filed with TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING, for slice 2 of the scored brain (rpg-planner takes it into that plan). Read in the code, not measured.

A body fights a wild creature for its own side while it holds a report of the attack. The report ends 300 ticks after the last attack on that side which the body saw or heard. The body's own blows do not refresh it, so the reason ends in the middle of a fight that the body is winning.

## Scope
1. QUESTION FOR THE OWNER before any code: may a hit between the two keep the reason alive? This is the proposal. It changes what his 300 ticks count from: "at most 300 ticks after its last known strike" (#1093 8030563932).
2. A possible gap, named separately: a bite that the defender takes itself does not count, although the defender belongs to its own side. The victim of an attack gets no report about it. Not checked beyond the code.

## Out of Scope
- The length of the memory (300 ticks).
- Weighing a fight against leaving (slice 2 itself).

## Acceptance Criteria
- [x] The owner's answer is recorded here before code starts.
- [ ] If the answer is yes: a real-kernel scenario where the fight lasts longer than the memory and the defender keeps its target, with at least two kinds; control: with no hit between the two, the reason still ends on time.
- [ ] The limit line in chapter 04 section 14 that cites this ticket is removed by the same change.

## Related Tickets
- TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
- docs/mechanics/04_strategic_cognition.md (section 14)
- docs/world_rules/capability-progression/conflict-combat.md (CONFLICT-03)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT/

## Related Code Areas
- src/engine/danger_reports.py
- src/engine/side_defence.py

## Assumptions / Open Questions
- How often a fight lasts this long is not known.
- After the reason ends, the pair keeps permission from recent hits, so a body may still strike back while it is being hit.

## Durable state, lifecycle and clocks
None new expected: `DangerReport.last_tick` already dates the news.

## Problem
A report ends by the age of its last news (`_end_cause`), and news came only from attacks on other bodies (`_learnt`), so neither the defender's blows nor its wounds counted.

## Approach
`_reports_after` sets `last_tick` to the tick on a held report with a source when this tick's attacks show a damaging hit either way between holder and source, before the end check. Leaves out: sourceless reports, hits with any other body, the 300 ticks, merge and eviction rules.

## Revert Path
Revert the commit.

## Implementation Notes
Changed: `_hit_between` (new) and `_reports_after` in `src/engine/danger_reports.py`. A "landed hit" is what `_attacks` already counts (a combat update with a hit tick; refused and hazard outcomes are not).
Built as its own PR, ahead of the rest of step B (PR 3 of the step B plan), so the Ruling section's "Built in ... step B" no longer holds. It was built from step 1, first bullet, and scenario C of that plan.

Held until PR #1405 is merged (not edited here):
- Chapter 04 section 14, "Limits of the report itself": delete the bullet that starts "A fight that lasts `danger_report_forget_ticks`" and add to the "Report" bullet list: "A landed hit either way between the holder and the source a report names sets its `last_tick` to that tick, a sleeping holder included; place, sense, source and first tick stay. So a report is forgotten `danger_report_forget_ticks` after the last known strike. A miss, a hit with another body and a report with no source renew nothing."
- `docs/guidelines/intentional_divergences.md`, next free number: "A danger report is renewed by hits between its holder and its named source. Before: only attacks on other bodies refreshed it, so a defender lost its reason 300 ticks into a fight it was winning. Now: a damaging hit either way counts as the last known strike (owner #1093 8067514804). Class: Intentional Gameplay Change. Verification: `tests/mechanic_scenarios/test_a_defender_that_keeps_hitting_keeps_its_report.py`, `tests/unit/engine/test_danger_reports.py`."
- Parity ledger: at the milestone.

## Test Summary
Result: not run. Syntax checked only. Run kit: /mnt/data2/rpg-measure/defender-companions/run_renewal_v2.sh.

Open, from reading the code (not executed): the scenario's control (renewal switched off) is expected to fail, because the defender would go on hitting. A defender that sees the attacker takes a DEFEAT_ENEMY step on it, which does not end with the report (`entity_target_outcome`), and `attack_allowed` keeps permitting the pair while a hit is within `engagement_hold_ticks`. If the run confirms it, the report's end alone does not drop such a fight.

## Files Changed
- src/engine/danger_reports.py
- tests/unit/engine/test_danger_reports.py
- tests/mechanic_scenarios/test_a_defender_that_keeps_hitting_keeps_its_report.py (new)
- docs/world_rules/capability-progression/conflict-combat.md
- agent-working/tickets/todos/TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT.md (moved to inprogress/)
- agent-working/stored_artifacts/TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT/investigation.md
- agent-working/stored_artifacts/TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT/plan.md
- agent-working/stored_artifacts/TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT/test_plan.md

## Completion Summary
A held report that names its source is now renewed by a damaging hit either way between the holder and that source, before the forget check. Tests are written and not yet run; the chapter 04 and divergence text waits for PR #1405. The ticket is closed later.

## Ruling 2026-12-25
Each hit in the fight counts as the last known strike, so a defender still landing hits fights on past 300 ticks. This changes what the 300 ticks of #1093 8030563932 count from. (Owner, #1093 8067514804.)
Built in TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK, which holds rpg-designer's wording and the tests; this ticket closes with it.
