---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
phase: done
date: 2026-12-11
tags: []
---

# TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT

## Title
A starving body that knows no food widens its search as hunger rises and may search at night with worse sight; find out why max hunger never kills

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 18; src 7; layers 4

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
No new field: the extra rings are read from hunger each time, and a night mark is a `SpatialMemory.swept_cells` entry stored with an earlier tick so it expires sooner.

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

**Reversed after close (2026-12-12, owner NO, #1093 7651419538):** the better night sight from the starving line (`starving_night_vision_steps`) is removed from code, data, tests and docs; only a kind's natural night vision changes night sight. Wider hunger rings, the nearest region for an empty ring and the night search at the reduced reach stay. Every later mention of the strain or of that key, and the gate-world results on a36d7eec, describe the removed version. Night gap (worked out from the species, sense and signal data, not run): only `small_plant_eater` passes the night probe at the reduced reach and fails it at the normal one (it smells a food node). Human, orc, elf, dwarf and lizardfolk see a building at that reach but not a food node, so they still close TOO_DARK at night; wolf, goblin, spider and troll have night sight and never need it. The night gap for those humanoid kinds, the stronghold orcs included, stays open.

## Test Summary
- New `tests/unit/ai/test_starving_search.py` (21 tests). One-file run on 83a2ef39f: 21 passed; with the night-sight guard removed from `gate.py` the wolf case fails.
- On 8038e8db: mypy 0 new, import contracts 17/0, code health rc 0, unit ai 214 passed and 1 failed (re-run green on a36d7eec, test only), engine 2033, world 739, architecture 273.
- On 824a10b5: integration 1159 and mechanic_scenarios 240. Two phase9_mining failures there were DuckDB out of memory on this host.
- Gate worlds base 7870ac2bf against head a36d7eec, seed 42, 5000 ticks: see the stored investigation.md. Full suite: CI on the PR.
- After the removal and the merge of #1109: gate worlds base 780e5d07b against head e7bb3d3d5, all cells valid (stored investigation.md). No local test run on the merged tree; CI on the PR is the test of it.
- The one-mutant control covered the strain guard only; that guard is removed. All results above predate the removal.

## Files Changed
- src: `engine/search_cells.py`, `engine/known_places.py`, `ai/goals/opening_steps.py`, `ai/goals/scorers.py`, `world/perception/gate.py`, `content/perception_settings.py`, `content/schema.py`
- data: `content/perception/perception_settings.yaml`
- tests: `unit/ai/test_starving_search.py` (new), settings fixtures in `unit/engine/test_content_hotpath_guard.py` and `unit/world/test_perception_calibration.py`
- docs: Bible 04, `world_rules/knowledge-agency/perception.md`, `intentional_divergences.md`, strategic_cognition parity row, `starvation_watch.md`, `registries/mechanisms.yaml`

## Completion Summary
A starving body's search now takes more rings of regions as hunger rises, and from the starving line a body may search at night at a reduced reach, scored below a day search; night sight is the kind's natural trait only. Item 3 (max hunger never kills) is by design: death is about 6000 ticks after the starving line.

**Gate-world evidence superseded:** the head numbers measured on a36d7eec had the removed night sight on, so they do not describe this code and are not cited. The acceptance line "do not sit at 100 through nights" is **NOT met**, by owner decision (#1093 7651419538): the stronghold orcs' night gap stays open. Measured on this code (gate worlds, base 780e5d07b against head e7bb3d3d5, seed 42, 5000 ticks; one seed, so observations): all three leave the stronghold by day (ticks 3669 to 3728) and reach the goblin camp; orcs 34 and 37 eat there, orc 38 does not. Deaths crowded 19 to 23 (all four in combat), frontier 26 to 27 (one spider, hazard), urban unchanged; starvation deaths 0 on both sides.

Known limits: orc 38 still finds no food; no forest or road bias; a leashed body gets no extra rings; the new settings are unmeasured defaults; `search_cells_max` 128 changes every searching body; night marks and the watch or eviction (TCK-20261212-A-NIGHT-SEARCH-MARK-IS-BACKDATED-SO-THE-STARVATION-WATCH-MISSES-IT-AND-A-FULL-MARK-MAP-EVICTS-IT-FIRST).
