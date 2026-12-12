---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
phase: open
date: 2026-12-11
tags: []
---

# TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT

## Title
A starving body that knows no food widens its search as hunger rises and may search at night with worse sight; find out why max hunger never kills

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Owner decisions 2026-12-11 (#1093 7607115406), from the S2b-i measure (TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES):
- In crowded_frontier s42, the three stronghold orcs (ids 34, 37, 38) know no food, reach hunger 100 at tick ~1900, and stay there to tick 5000 without dying. They stand still at night (SEARCH is closed TOO_DARK), and by day they sweep a box (x 164-200, y 60-100) that holds no food.
- A map read on the head arm found no food of any class within 80 tiles of (180, 80) except berry_thicket 10002 at distance 71, which no orc came within 28 tiles of (sight is 10). On main they were fed only by the true-map nearest_sale shop, 170 tiles away and never seen.
- The evidence is lane A's s2b_trace_read_v1_out and s2b_orc_food_map_run_v1_out under /mnt/data2/rpg-measure/known-places/ (executed).
The owner chose:
1. **Desperation widens the search.** As hunger rises, a body that has searched out its area roams further (toward forests, roads and towns). Told-by-others comes with S3.
2. **Night search at 95+.** At hunger 95+ a body may search at night with reduced sight, as a brain trade-off, not a fixed switch. This changes the S2a TOO_DARK rule.
3. **Starvation death.** Find out why a body at max hunger for about 3000 ticks never dies: is the starvation death rule never reached, or is that by design?
Filed by rpg-planner.

## Scope
1. Item 3 first, as a read: trace the starvation path (src/engine/starvation.py, the hp-loss source, the death cause) for orc 37 on the S2b-i head arm tree. Report whether hunger 100 drains hp to a death, at what rate, and why it didn't within 3100 ticks (hp went 150 to 73). Cite Bible 01's biological pressures and say "by design" or "defect".
2. **Widening search:** SEARCH's sweep bound grows with hunger once the current area is searched out. Use the known settlement rule first, then near cells before far. The growth and its cap go in data/, with no constants in code. Variety comes from each body's senses, hunger and start place.
3. **Night search at 95+:** a scored brain choice between searching on with reduced sight and resting until light. The sight factor and the hunger line go in data/. Bible 04 and the parity row record the change to the S2a TOO_DARK rule.
4. Proof: on the three gate worlds, the S2b-i TOO_DARK >=95 row (crowded 5700 ticks) and the orc hold must fall, with starvation deaths named and the hunger rows run. F2 stays 0.

## Out of Scope
- S3 (told leads).
- Worldbuilding food placement.
- Starting knowledge per kind.

## Acceptance Criteria
- Item 3 is answered, by design or defect, with evidence. If it's a defect, it's fixed here or in its own ticket, with an owner note.
- The crowded orcs either find food or act visibly on hunger (they roam, search at night, or take risks). They do not sit at 100 through nights. Hunger rows and starvation deaths are reported base vs head.
- The new tuning values live in data/, and Bible 04, the parity yaml and mechanisms.yaml match.

## Related Tickets
- TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (source)
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent epic)
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES (S2b-ii)

## Related Docs
- docs/mechanics/01_entity_anatomy.md (biological pressures)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- S2b-i stored artifacts (on landing)

## Related Code Areas
- src/engine/search_cells.py, src/engine/known_places.py, src/ai/goals/opening_steps.py, src/engine/starvation.py, data/content/perception/perception_settings.yaml

## Assumptions / Open Questions
- Whether "roam toward forests, roads, towns" needs world-region tags the body can know. Settle it in the plan.

## Durable state, lifecycle and clocks
Possibly the sweep bound per body; it must be typed if it persists.

## Problem
A body that knows no food idles at max hunger through nights and never widens its search.

## Approach
Read item 3 first; then widen the search and add the night trade-off, with data-held values.

## Revert Path
Revert the slice PR.

## Implementation Notes
Planner rulings on plan.md 013494a3 (rpg-planner, 2026-12-11):
1. Order: the probe ticket (TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE) lands first, done by this seat on its own branch off main. This branch waits, then merges main (never rebase).
2. Unmeasured defaults accepted (owner 11-26 signal first): each new yaml key is commented "planner default, not measured", and the PR says so.
3. Uniform rings plus rule 0 (known settlements first) is enough for this slice. The deferred forest/road bias is named in the PR as a limit.
4. Runs: no S9; host slots from rpg-planner only. The region-size and night-gate-distance reads fold into the proof kit.
5. SimQ line: none on purpose in this slice; TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER adds gate row V9 and the SURVIVAL pillar, which will see it.

Item 3 (why max hunger never killed) is by design: `starvation.py` death_ticks 6000, so a full-health body dies about 6000 ticks after the starving line; the runs end before that.

Changes to the plan (2026-12-12), from a fresh-eyes review of fd136b38f and the rulings on it:
- As first built, neither mechanism reached the crowded_frontier orcs: the stronghold's nearest region is a gap of 35 away (ring gap 10), and a body without night sight could not pass the night probe at any distance.
- Widening: a hunger ring that would add no region takes the nearest remaining one(s) (rpg-planner).
- Night: from the starving line a body without night sight drops `starving_night_vision_steps` (1) instead of 2 rungs, for everything it looks at (rpg-designer; exception to the 11-17 two-rung rule, owner may veto).
- Night pull: raw + 0.75 x (pull - raw), not 0.6 x the whole (rpg-designer).
- `search_cells_max` 64 to 128, which changes every searching body; a mark written now is never the one evicted.
- Limit kept: a homed body with a leash does not use the extra rings.

## Test Summary

## Files Changed

## Completion Summary
