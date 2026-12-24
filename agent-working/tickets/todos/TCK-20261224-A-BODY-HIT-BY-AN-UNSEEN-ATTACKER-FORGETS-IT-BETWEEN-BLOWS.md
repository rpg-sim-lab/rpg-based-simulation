---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-BODY-HIT-BY-AN-UNSEEN-ATTACKER-FORGETS-IT-BETWEEN-BLOWS
phase: open
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-A-BODY-HIT-BY-AN-UNSEEN-ATTACKER-FORGETS-IT-BETWEEN-BLOWS

## Title
A body hit by an attacker it cannot see or hear forgets it between two blows and goes back to its business

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 5; src under 60 lines; layers 2

## Request Summary
Filed on rpg-designer's answer Q4 to the scored brain slice 1 plan v2 (2026-12-24, 0ff8f5f7). Part of the scored brain's slice 3 (wakes, night); not slice 1. Nothing was run.

- Inspected (9fabe2a8c): `perceived_neighbours` admits a body the subject does not perceive only through `_felt_hit`, which holds for `ATTACKED_RECENTLY_WINDOW_TICKS` after the blow.
- Inspected: the engagement hold is 21 ticks, because a hungry or sleepless attacker strikes only every 20 ticks.
- Paper: prey of an unseen attacker that strikes every 20 ticks runs for 10, goes back to its business for 10, and is woken by the next blow.

## Scope
1. rpg-designer sets the rule: how long a body acts on an attacker it felt but cannot perceive, and what it knows about it (that it was hit, and from where; not where the attacker is now).
2. Build the rule in one place, read by the danger reading and the flight hold. Settle it together with TCK-20261130-A-HELD-TARGET-ENDS-UNPERCEIVED-AFTER-IT-HIT-THE-SUBJECT-BECAUSE-THE-TWO-QUERIES-DISAGREE, which asks the same question for a held target.
3. Replace limit 7 in chapter 04 (slice 1 adds it) with the new rule.

## Out of Scope
- Slice 1: it ships with the limit.
- Sight, hearing and night values; `judge_power`; damage and readiness.
- Following the live position of an attacker the body does not perceive (PERC-02).
- A hold longer than 21 ticks for slower attackers: TCK-20261128-AN-ENGAGEMENT-HOLDS-FOR-THE-HITTERS-OBSERVED-BLOW-INTERVAL.

## Acceptance Criteria
- AC1: the designer's rule is recorded before code.
- AC2, unit: a body struck by an attacker it cannot perceive still treats it as a threat at ticks 10, 11 and 20 after the blow, and no longer once the rule's time is over. The tick 11 row fails on the code before the fix.
- AC3, unit: the decision does not read the unseen attacker's current position.
- AC4, one real-kernel scenario, default flags: prey struck every 20 ticks by an attacker it cannot perceive does not go back to its business between two blows. Control in the same file: the attacker strikes once and leaves; the prey resumes its business.
- AC5: chapter 04 states the rule and limit 7 is gone.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (slice 3)
- TCK-20261130-A-HELD-TARGET-ENDS-UNPERCEIVED-AFTER-IT-HIT-THE-SUBJECT-BECAUSE-THE-TWO-QUERIES-DISAGREE (overlaps on the rule, not a duplicate)
- TCK-20261128-AN-ENGAGEMENT-HOLDS-FOR-THE-HITTERS-OBSERVED-BLOW-INTERVAL
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (source of the felt-hit rule)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/knowledge-agency/perception.md (PERC-02)

## Related Stored Artifacts
None

## Related Code Areas
src/engine/perceived_neighbours.py; src/engine/observed_acts.py; src/engine/engagement_hold.py; src/engine/decision/threat_reading.py (new in slice 1)

## Assumptions / Open Questions
- Starts after slice 1's PR 2 merges.
- The rule itself is open (scope 1).
- How often this happens in a run is not known.

## Durable state, lifecycle and clocks
None expected: `last_hit_tick` and `last_hit_attackers` exist. If the rule must remember where the blow came from, that is a new typed field and needs its lifecycle in the plan.

## Problem
Two windows disagree: an unseen attacker is known for 10 ticks, but danger from an attacker lasts 21. A slow attacker's next blow falls in the gap.

## Approach
One rule for a felt but unperceived attacker, set by the designer, in the one perception query.

## Revert Path
Revert the PR.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
