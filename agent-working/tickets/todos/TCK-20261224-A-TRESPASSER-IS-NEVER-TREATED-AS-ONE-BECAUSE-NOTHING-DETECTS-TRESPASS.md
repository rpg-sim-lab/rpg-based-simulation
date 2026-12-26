---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS

## Title
A trespasser is never treated as one, because nothing detects trespass
## Status
OPEN
## Tier
standard
## Type
feature
## Priority
P2
## Route
R2
## Estimate
files 6; src medium; layers 2
## Request Summary
Some peoples' perspectives call others intruders (`contextual_intruder_groups`). `is_hostile_compat` counts an intruder as an enemy when `intruding` is true or a fight is on. A fight is on when one targets or has hit the other, or when the other is coming for it (a step closer, within 4 tiles). Nothing ever sets `intruding`, so a trespasser that stands or walks past is left alone at any distance. The clearest case is the swamp tribe toward the town: its row says hostility `high`, its perspective says intruder, and the perspective wins.
Until divergence 2.293 the fight goal hid this, because it asked as if a fight were always on.

**Not dispatched.** It starts new fights, so it needs a design ruling, and it waits until after milestone 1 (rpg-planner, 2026-12-24).
## Scope
- Decide what counts as trespass: whose ground, and seen by whom.
- Then set `intruding` from that decision, for goal scoring and tactics together.
## Out of Scope
- A 5-tile rule for intruder labels in place of trespass.
- The hostility rows themselves.
## Acceptance Criteria
1. A ruling says whose ground counts and who must see the trespasser.
2. In the real kernel, a body on ground it may not enter is treated as an enemy by the people who hold it and see it; the same body outside is not.
3. The limits line in ch04 and in divergence 2.293 is updated.
## Related Tickets
- TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT
## Related Docs
- `docs/mechanics/04_strategic_cognition.md`, "Whom a body goes to fight, and what it only watches"
- `docs/guidelines/intentional_divergences.md`, section 2.293
## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT/`
## Related Code Areas
- `src/content_semantics/relation.py`, `src/content_semantics/faction.py`, `src/engine/body_verdicts.py`
- `data/content/social/perspectives.yaml`
## Assumptions / Open Questions
- When the intruder label gets its real meaning, four readers still take it as a fight already on: splash damage (`combat.py`), flanking and melee engagement (`legality.py`), and whether a report may be answered (`danger_reports._relation`).
- The row and the perspective disagree for the swamp tribe toward the town; the ruling should say which one wins.
## Durable state, lifecycle and clocks
None expected: trespass is read from positions and region holders.
## Problem
An intruder label is dead data until a fight has already started.
## Approach
To be ruled.
## Revert Path
Revert the PR.
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary

## Ruling 2026-12-25
A people may attack strangers for standing on its ground: only a people whose own data calls that group intruders, only in the region it holds, only by a member who sees them. The same rule holds for wolves. (Owner, #1093 8067514804.)

Its own PR, after wolves and spiders hold their land and after parents guard their young. The design is the section "Intruders" of docs/plans/systemic_world/own_land_goal_design.md. Two points are settled (rpg-designer, rpg-planner, 2026-12-25): who is an intruder is read from the observer's own kind and group data, not from whether that body has land of its own; and the merge ask says plainly that people gathering near wolves can then be attacked.
