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

Read on scored brain PR 2 (a3b7133ed) and main; nothing run. Code starts after PR 2 and #1365 are in. rpg-designer's and rpg-planner's rulings are in; no PR is blocked.

## Read before code

1. **A townsperson knows its own town's inn.** A coin keeper standing in a town at the start knows every building of that region; village, merchants, guards and heroes spawn in town, and no town lacks an inn. Exceptions: the four caravan merchants and guards on the trade road, and non-town coin keepers. No prerequisite for PR A. Known limit: the caravan people rest in place until they have seen an inn.
2. **No sign says a building serves this body.** `PlaceSign` holds what the building is and offers; holder and hostility are read live at the door. Wolves and goblins know no town building at the start.
3. **A townsperson has no home field.** `home_position` and `home_region_id` are empty at the start; compiled bodies only carry `properties["spawn_region"]`.
4. **No flight test says a way does not lead past a threat.** `_way_is_open` checks the straight direction against the nearest threats, plus home range.

## Three PRs

| PR | behaviour | allow-list rows | count after |
|---|---|---|---|
| A | inns from memory, refusal by purpose | sleep, recover, adventure recover | 9 -> 6 |
| B | halls from memory, membership refusal, the holder in the sign | guild join, guild visit | 6 -> 4 |
| C | the town from memory | town, retreat, blocker, adventure ask | 4 -> 0 |

All nine rows survive PR 2; it changes only the retreat scorer (conflict expected with main's no-town guard).

## Seams

| seam | home | called by |
|---|---|---|
| `known_building_of_kind(state, subject, kind, purpose, reachable=None) -> Optional[KnownPlace]` | `engine/known_places.py` | sleep, recover, adventure, guild join, guild visit |
| `refused_for(place, purpose: RefusalPurpose, tick: int, settings: PerceptionSettings) -> bool` | `engine/known_places.py` | the readers above, work and sale finding |
| `arrival_refusals(state, subject) -> Dict[Tuple[str, RefusalPurpose], Optional[int]]` | same (widened) | `KnownPlacesPhase` |
| `sign_serves(subject, sign: PlaceSign) -> bool` | `engine/serves.py` | guild visit and join, the town rule |
| `building_sign(state, building) -> PlaceSign` (widened) | `engine/known_places.py` | perception, arrival, start knowledge |
| `PlaceRefusal(purpose: RefusalPurpose, tick: int)`; `RefusalPurpose` = TRADE_OR_WORK, BED, MEMBERSHIP | `core/cognition.py` | the above |

## The refusal carries a purpose (new typed field)

- One home: `KnownPlace.refusals: Tuple[PlaceRefusal, ...] = ()`, at most one entry per purpose (TRADE_OR_WORK, BED, MEMBERSHIP), sorted. `refused_tick` is read once at load into a TRADE_OR_WORK entry and is gone. One purpose never hides another. `PlaceRefusal` holds a purpose and a tick and nothing about doors, so failed targets can take the same shape later.
- **Two commits:** first only the shape (one purpose, same behaviour), then the new purposes.
- **Writer:** only `with_refusals`, from `arrival_refusals`, as today. BED: a fatigue project has reached the inn and `no_bed_for` is true. MEMBERSHIP: a join or visit project has reached a hall that does not serve the body.
- **End:** a later accepted arrival for that purpose clears it; after `place_recheck_ticks` it no longer counts (the one existing window); it goes with the record when the place is forgotten.
- **Old saves:** the load converts `refused_tick` and fills an empty tuple otherwise (`checkpoint_fields`). Canonical digests of bodies that hold a refusal move; accepted, and the moved pins are named before the job (rpg-planner decides pins).
- The refusal window stays the data value `place_recheck_ticks`. The 30-tile reach is a src constant today (`SLEEP_DEBT.bed_reach`); PR A moves it to data.
- After a bed refusal the selection skips that inn: the next remembered inn within 30 tiles, else rest in place. Meals and work there are unaffected.
- To confirm in code: the phase and the arrival both read the tick's starting state, so the refusal is written on the tick the project ends. Trace how a recover project is served at an inn first: `building_arrival_update` handles hunger and fatigue only.

## The sign remembers the holder (new typed field, PR B)

- `PlaceSign.holder: Optional[str] = None`: the faction that controls the building's tile (the region owner, what `serves` reads), as it was when the body saw it. The field's text says: none means not known or held by nobody, which give the same answer today.
- **Writer:** `building_sign`, so only perception, arrival and start knowledge. The holder is never read from afar.
- **Refreshed:** on the next sight of the place; confirm in code that a changed holder counts as a changed sign and does not wait for the refresh age.
- **Wrong memory:** a building taken over since it was seen is still walked to; the door teaches it (membership refusal), and the sight on arrival stores the new holder.
- **Old saves:** no holder reads as not known, so the body may set out. A fill row in `checkpoint_fields`; in the canonical form only when set. Bodies that see a held building get a new digest.
- **One rule, `sign_serves`:** the body keeps coin and its faction is not hostile to the sign's holder; holder not known or nobody -> yes, for a coin keeper. So wolves and other kinds without coin: never. Humans, goblins, orcs, elves, dwarves, lizardfolk: yes unless their faction is hostile to that holder (the faction table decides; not checked on compiled data).
- Inns keep today's rule (coin and payment; hostility does not refuse a meal or bed).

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

"Home settlement" is `strategic.home_region_id` when set. Nothing is written at compile and `properties["spawn_region"]` is not read, so a townsperson at the start takes the nearest serving settlement building, which is its own town's. "Own home position" is `navigation.home_position`.

A hall whose remembered sign does not serve the body is not set out for.

**Readers of `home_region_id` today** (for a later ticket if homes are ever written): `tactical_destinations` (the retreat destination), `routine`, `boss`, `displacement` (writes it only when empty), `births` (hands the mother's on, with `archetype_factory`), `patches` (keeps the first value) and `canonical_strata` (serialisation).

**Retreat and the threat:** no existing test answers "does the way lead past the threat", so it is left out (ruled).

## A place that is gone

The rule is about the objective, not the project kind: it names a building, the body has arrived, the building is not there -> the project ends, way closed. One branch in `tactical_objective` covers every project with such an objective, also later ones. No kind is left out. Memory already forgets the place. Today nothing on arrival releases the body: `pursue_objective` returns a bare idle update, the strategic pass resolves arrival only for `detour`, the projects aimed at buildings here have no completion that applies, and idle emits no rejected intent; only another goal beating it through interruption resistance replaces it.

**Removed but unseen:** `_resolve_target_position` uses the live position of an existing id (buildings do not move) and, for an absent id, the objective's `target_position`. So the scorer sets it from the remembered place: the body walks there, sees it empty, forgets, ends.

## Tests (real kernel, each with a control)

- Knows the place: walks to it. Does not know it: does not walk to it.
- Removed but unseen inn: walks to the remembered tile, forgets it, project ends.
- Full inn: no second walk for a bed inside the window; still goes there for a meal. After the window it tries again.
- A hurt goblin and a hurt wolf that remember only a human town do not retreat to it (C; the record is seeded, since neither knows one at the start).
- Old checkpoint with a refusal loads as trade or work; an old sign loads with no holder.
- A remembered hostile-held hall is not set out for; one taken over unseen is walked to once, refused and then skipped. Two kinds read the same seeded sign differently (a human and a wolf).
- "Told a wrong place" has no mechanism: the record is seeded.
- A and C: the hunger rows; gate-world digest moves named before the job.
- Unit tests that build a body never told the place will change (`test_recover_goes_only_to_a_bed_in_reach`, the guild scorer tests, `test_adventure_goal_scorer`, `test_expanded_goals`, `test_cognition_immediate_fixes`): found by reading; changed expectations are asked first.

A free bed is no longer read from afar: it is found at the door. Docs per PR: Bible chapter 04; ledger at the milestone.

## Not checked

PR #1365's diff; retreat, tactical, observability and perf tests; whether tactical flight walks to the retreat project's position; compiled tile positions; digest moves and cost.
