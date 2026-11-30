---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261128-AN-ENGAGEMENT-HOLDS-FOR-THE-HITTERS-OBSERVED-BLOW-INTERVAL
phase: open
date: 2026-11-28
tags: [combat]
---

# TCK-20261128-AN-ENGAGEMENT-HOLDS-FOR-THE-HITTERS-OBSERVED-BLOW-INTERVAL

## Title
An engagement holds for the interval between the hitter's last two blows, not a fixed hold.

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-28, deferred, from rpg-designer's PERC-02b T3 ruling (option D as follow-up). PERC-02b sets ENGAGEMENT_HOLD_TICKS (data; load-validated against the default readiness speed × the minimum recovery scale, 21 today). A slower attacker (levelled with agility < 5, or near the readiness_speed floor 1.0, up to about 101/201 ticks between blows) can still give its adjacent victim a free step between blows (disclosed in divergences 2.89/2.211). Must land WITH or BEFORE TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES, since applied agility makes slower kinds common.

## Scope
- A typed last-two-hits record per subject (hitter id, ticks); per pair, hold = max(window, the observed interval between that hitter's last two blows on this subject). Observable, no stat read.

## Out of Scope
- Changing ATTACKED_RECENTLY_WINDOW_TICKS (D-13).

## Acceptance Criteria
- A slow attacker (interval > ENGAGEMENT_HOLD_TICKS) keeps its adjacent victim engaged between blows; a unit test at interval 101.
- The own-job: engagement-hold releases against an adjacent attacker = 0 between blows.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
- TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES
- overlap scan: none known.

## Related Docs
- docs/guidelines/intentional_divergences.md §2.89, §2.211

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc02b_gap/probe_t3d.out

## Related Code Areas
- tactical_threat.is_engaged, CombatState (last_hit_tick), apply.py readiness

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- A new typed last-two-hits record per subject; cleared on death.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
