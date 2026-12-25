---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
artifact_type: plan
tags: []
date: 2026-12-25
phase: open
---

# Plan v2: sleep, recovery, guild and town targets come from known places

Read on scored brain PR 2 (a3b7133ed) and main; nothing run. Code starts after PR 2 and #1365 are in. rpg-designer's rulings are in; PR C has two open questions.

## Read before code

1. **A townsperson knows its own town's inn.** A coin keeper standing in a town at the start knows every building of that region; village, merchants, guards and heroes spawn in town, and no town lacks an inn. Exceptions: the four caravan merchants and guards on the trade road, and non-town coin keepers. No prerequisite for PR A.
2. **No sign says a building serves this body.** `PlaceSign` holds what the building is and offers; holder and hostility are read live at the door. Wolves and goblins know no town building at the start.
3. **A townsperson has no home field.** `home_position` and `home_region_id` are empty at the start; compiled bodies only carry `properties["spawn_region"]`.
4. **No flight test says a way does not lead past a threat.** `_way_is_open` checks the straight direction against the nearest threats, plus home range.

## Three PRs

| PR | behaviour | allow-list rows | count after |
|---|---|---|---|
| A | inns from memory, refusal by purpose | sleep, recover, adventure recover | 9 -> 6 |
| B | halls from memory, membership refusal | guild join, guild visit | 6 -> 4 |
| C | the town from memory | town, retreat, blocker, adventure ask | 4 -> 0 |

All nine rows survive PR 2; it changes only the retreat scorer (conflict expected with main's no-town guard).

## Seams

| seam | home | called by |
|---|---|---|
| `known_building_of_kind(state, subject, kind, purpose, reachable=None) -> Optional[KnownPlace]` | `engine/known_places.py` | sleep, recover, adventure, guild join, guild visit |
| `refused_for(place, purpose, tick, settings) -> bool` | `engine/known_places.py` | the readers above, work and sale finding |
| `arrival_refusals(state, subject) -> Dict[Tuple[str, RefusalPurpose], Optional[int]]` | same (widened) | `KnownPlacesPhase` |
| `PlaceRefusal(purpose: RefusalPurpose, tick: int)`; `RefusalPurpose` = TRADE_OR_WORK, BED, MEMBERSHIP | `core/cognition.py` | the above |

## The refusal carries a purpose (new typed field)

- `KnownPlace.refused_tick` stays, with today's meaning: trade or work. New `KnownPlace.other_refusals: Tuple[PlaceRefusal, ...] = ()`, one entry per purpose, sorted. One purpose never hides another.
- **Writer:** only `with_refusals`, from `arrival_refusals`, as today. BED: a fatigue project has reached the inn and `no_bed_for` is true. MEMBERSHIP: a join or visit project has reached a hall that does not serve the body.
- **End:** a later accepted arrival for that purpose clears it; after `place_recheck_ticks` it no longer counts (the one existing window); it goes with the record when the place is forgotten.
- **Old saves:** `refused_tick` reads as trade or work; the new field is filled empty by a row in `checkpoint_fields`; it enters the canonical form only when non-empty, so digests keep.
- After a bed refusal the selection skips that inn: the next remembered inn within 30 tiles, else rest in place. Meals and work there are unaffected.
- To confirm in code: the phase and the arrival both read the tick's starting state, so the refusal is written on the tick the project ends. Trace how a recover project is served at an inn first: `building_arrival_update` handles hunger and fatigue only.

## Rows

| row | replaced by | knows none |
|---|---|---|
| sleep, recover, adventure recover | one selection: known inn, open, within 30 tiles and home range, not bed-refused | rest where it stands; recover: nothing under threat |
| guild join | `known_building_of_kind(.., guild_id, MEMBERSHIP)` | no goal |
| guild visit | `known_building_of_kind(.., "town_hall", MEMBERSHIP)` | no goal |
| town | the town (below) | no goal |
| retreat | home settlement; else own home position; else nearest settlement that serves it | no goal, tactical flight acts |
| blocker | the town | the next blocker, else no goal |
| adventure, ask | the town | no goal |

**The town:** the home settlement's remembered building; else the nearest remembered settlement building whose sign serves this body; else nothing. No kind named.

**PR C is blocked on two questions** (read before code, 2 and 3): what "serves this body" reads, and what field says "home settlement".

A hall that the sign shows will not serve is not set out for; today no sign shows it, so until question 2 is answered the door teaches it (membership refusal).

**Retreat and the threat:** no existing test answers "does the way lead past the threat", so it is left out.

## A place that is gone

End the project at once, way closed. Memory already forgets it. Today nothing on arrival releases the body: `pursue_objective` returns a bare idle update, the strategic pass resolves arrival only for `detour`, these projects have no completion that applies, and idle emits no rejected intent; only another goal beating it through interruption resistance replaces it. PR A and B add one branch in `tactical_objective`: arrived, the named building is no longer there, project is fatigue, recover, guild, guild join or adventure -> end.

**Removed but unseen:** `_resolve_target_position` uses the live position of an existing id (buildings do not move) and, for an absent id, the objective's `target_position`. So the scorer sets it from the remembered place: the body walks there, sees it empty, forgets, ends.

## Tests (real kernel, each with a control)

- Knows the place: walks to it. Does not know it: does not walk to it.
- Removed but unseen inn: walks to the remembered tile, forgets it, project ends.
- Full inn: no second walk for a bed inside the window; still goes there for a meal. After the window it tries again.
- A hurt goblin and a hurt wolf that remember only a human town do not retreat to it (C; the record is seeded, since neither knows one at the start).
- Old checkpoint with a refusal loads as trade or work.
- "Told a wrong place" has no mechanism: the record is seeded.
- A and C: the hunger rows; gate-world digest moves named before the job.
- Unit tests that build a body never told the place will change (`test_recover_goes_only_to_a_bed_in_reach`, the guild scorer tests, `test_adventure_goal_scorer`, `test_expanded_goals`, `test_cognition_immediate_fixes`): found by reading; changed expectations are asked first.

A free bed is no longer read from afar: it is found at the door. Docs per PR: Bible chapter 04; ledger at the milestone.

## Not checked

PR #1365's diff; retreat, tactical, observability and perf tests; whether tactical flight walks to the retreat project's position; compiled tile positions; digest moves and cost.
