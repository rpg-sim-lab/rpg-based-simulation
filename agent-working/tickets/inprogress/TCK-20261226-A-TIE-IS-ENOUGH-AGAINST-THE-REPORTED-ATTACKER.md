---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER
phase: inprogress
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER

## Title
A tie is enough to stand for one's side against the reported attacker

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 11; src <100; layers 1

## Request Summary
rpg-designer ruling of 2026-12-26: against the body a live report names as having struck its side, while perceiving it, a body that is at least its equal strikes. Its own PR; it needs neither the wait action nor the report renewal.

## Scope
`SIDE_ATTACKER` and `may_start_on` through one shared "at least equal" question; tests.

## Out of Scope
`can_overcome`, hunting, the report factor `cannot_win_factor`, own company (PR #1405), the wait action.

## Acceptance Criteria
- [ ] Three guards, a bear one band up that struck a townsman: they strike (needs PR #1405)
- [ ] One weaker guard: waits in view (on this base only "no blow" is provable)
- [ ] The same attacker having struck nobody: no attack
- [ ] A raider that could eat the defender, at a tie: strikes
- [ ] A small animal with help value 0 at a tie: the result is reported to rpg-designer before the merge

## Related Tickets
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Related Docs
- `docs/mechanics/04_strategic_cognition.md` (not edited here, see Implementation Notes)
- `docs/guidelines/intentional_divergences.md` (not edited here)
- `docs/world_rules/knowledge-agency/agency-decision.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/`

## Related Code Areas
`src/engine/appraisal.py`, `src/engine/hostility.py`, `src/engine/side_defence.py`, `src/engine/decision/strike_candidates.py`

## Assumptions / Open Questions
- **For rpg-designer, before the merge:** the small animal with help value 0 WOULD stand (read and computed from the numbers, not run). The relation and `may_start_on` allow it at a tie, and no `defend_weight` is read on that path. Seen from a distance, at bravery 0.5 and full stamina, the strike bids about 70 against 37.5 for keeping away; only a very timid, exhausted one keeps away. Once hit, flight (180) and the strike (about 168, plus 15 when held) are close.
- A defender engaged at a tie may flee after its blow: the comparison is unchanged.
- The report walk still counts a tie as "cannot win" (`cannot_win_factor`), so a far defender may not set out.
- The top band is clamped, so two "extreme" bodies are a tie and may now stand.

## Durable state, lifecycle and clocks
None added. The tie rule lasts as long as the report it is read from.

## Problem
A body that was only the reported attacker's equal got no target and, if the attacker could eat it, was refused the first blow.

## Approach
`at_least_equal` on the one judgement, asked by the relation and by `may_start_on`. Leaves out company, waiting and the report factor.

## Revert Path
Revert the commit; no saved data changes.

## Implementation Notes
- `appraisal.at_least_equal` added; `hostility.relation` asks it for `SIDE_ATTACKER`.
- `side_defence.struck_my_side` split out of `attacked_my_side`; `may_start_on` uses it, with a perception check.
- Existing scenario: the two "cannot win" bodies had attack 10, a tie by kind belief; now 8, one band weaker, and the premise asserts the gap. Their claim is unchanged.
- Parity ledger at the milestone.

Text for chapter 04, "Defending one's own side", to add once PR #1405 is in:

> **The relation** is `SIDE_ATTACKER`: the reason holds, the body perceives the attacker and judges itself at least its equal, company counted.
> `may_start_on` asks the same of a body that could eat the holder, when a held report names it as having struck the holder's side, wild or not. When the report ends, the old test is back. `can_overcome` is unchanged; hunting reads it.

In the limits there, "a body that judges it cannot win gets no target" becomes "a weaker body gets no target".

Divergence entry (number at merge): "A tie is enough to stand for one's side against the reported attacker". Rationale class: Intentional Gameplay Change. Verification: `tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py`.

## Test Summary
Result: 0 run, 0 passed, 0 failed (no pytest run by instruction; syntax parsed only)

## Files Changed
- `src/engine/appraisal.py`
- `src/engine/hostility.py`
- `src/engine/side_defence.py`
- `src/engine/decision/strike_candidates.py`
- `tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py`
- `tests/unit/engine/test_tie_for_ones_side.py`
- `tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/investigation.md`
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/plan.md`
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/test_plan.md`
- `agent-working/tickets/inprogress/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER.md`

## Completion Summary
A tie now makes the reported attacker a target and lets it be struck first; `can_overcome` is unchanged. The designer's three-guards row and "waits in view" cannot be shown on this base. Not yet run.
