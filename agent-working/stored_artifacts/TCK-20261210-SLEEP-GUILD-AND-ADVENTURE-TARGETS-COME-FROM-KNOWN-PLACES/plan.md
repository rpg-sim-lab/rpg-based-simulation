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

# Plan: sleep, recovery, guild and town targets come from known places

Rows read on scored brain PR 2 (a3b7133ed) and on main at 251828a49; nothing run. Code starts after PR 2 and #1365 are in.

**PR 2:** all nine allow-list rows survive it. It changes one scorer, retreat (its utility becomes the flight bid; the target is still the town centre). Main meanwhile added a no-town guard and other limits to several of these scorers (#1353, #1356), so expect a merge conflict at retreat.

## Readers reused

- `known_places.known_place_of(state, subject, CLASS_BUILDING, accept, food_only=False)`: nearest remembered building passing `accept`, else None.
- `known_places._nearest_known_building`: the same plus coin keeper, open sign and the refusal recheck window; work and shop finding use it.
- One new public reader, `known_building_of_kind(state, subject, kind, reachable=None) -> Optional[KnownPlace]`, a thin wrapper of the second: it filters by `place_kind`, which that function's sign test cannot. Reason: four rows need it.
- Not `work_shift.nearest_inn`: it walks `state.buildings`, so it drops a remembered inn that has been removed before the body has seen it gone.

Filters (reach, home range) go in `reachable`, before the nearest is chosen, so a nearer unusable inn does not hide a farther usable one.

## Per row

"Knows none" below is today's nothing-found answer, kept until rpg-designer rules otherwise (cases in brackets).

| row | replaced by | knows none | arrival, place gone |
|---|---|---|---|
| sleep | `known_building_of_kind(.., "inn", reachable=bed reach and home range)`; coin and payment as now | rest where it stands [1] | end the project, way closed [9] |
| recover | the same selection, shared with sleep | rest where it stands; nothing under threat [1] | as sleep |
| adventure, inn | the same selection as sleep (30-tile reach, case 3) | its own tile; none under threat [1] | as sleep |
| guild join | `known_building_of_kind(.., guild_id)` | no goal [4] | end the project, way closed |
| guild visit | `known_building_of_kind(.., "town_hall", reachable=serves the body, from the sign)` | no goal [4] | as guild join |
| adventure, town centre | the answer to "which town" [5] | no goal [6] | as guild join |
| retreat | the answer to "which town" [5] | no goal; tactical flight still acts [6] | the body is in a safe or empty place: re-decide [6] |
| blocker | the answer to "which town" [5] | the next blocker, else no goal | re-decide |
| town | the answer to "which town" [5] | no goal [5] | re-decide |

**Which town.** No record of a town or its centre exists. The nearest thing is a remembered building standing in a settlement (`_settlement_place`, `is_settlement` in `opening_steps`), or a home. Which of these "the town" means is case 5; the four rows share the one answer.

**Arrival.** Memory already forgets a place the body sees is gone (`gone_places`, `forget`). The project is not ended. A project on a building that stands but refuses ends with `ProjectEnd.WAY_CLOSED` (fatigue at the door, `building_arrival`); one on a building that is gone does not reach that code.

**What releases a body from the empty tile today (read on PR 2's tree, not run).** Nothing on arrival: `pursue_objective` finds no building id and returns a bare idle update, and the only arrival resolution in the strategic pass is for `detour`. The fatigue, recover, guild and adventure projects have no completion that applies: fatigue completes only when rested, and an idle body gets no rest; the rejection backoff counts rejected intents and idle emits none. It leaves only when another goal replaces the project by beating it through interruption resistance. `repoint_rest_here_to_bed` runs one way, rest-here to bed, not back.

So PR A and B add one branch in `tactical_objective`, beside the seek-work one: arrived, the objective names a building id that is no longer there, and the project is one of fatigue, recover, guild, guild join or adventure -> end it, way closed.

**Tactical and a removed but unseen building.** `_resolve_target_position` takes the position of `state.buildings[id]` when the id is live, which is the true position, not the remembered one (they differ only for a hand-made record; buildings do not move). When the id is absent it falls back to the objective's `target_position`, so the scorer must set that from the remembered place: then the body walks to where it remembers the inn, sees the tile empty, forgets it, and the branch above ends the project.

**A free bed** is read today from afar (`admits_at` -> `has_free_bed`, live occupancy). Not an allow-list row. Choosing by memory means the full inn is found at the door, where the fatigue project already ends; the inn is then marked refused (the existing `refused_tick` and recheck window).

## Assumed answers (rpg-planner's proposals, with rpg-designer)

| case | assumed |
|---|---|
| 1, 4: knows none | today's answer |
| 2, 7: full or hostile place | refused for the usual recheck window |
| 3: inn reach | one shared inn selection with the 30-tile limit, adventure recover included |
| 9: place gone | end the project at once |
| 8: told | not in this work |

Cases 5 and 6 are open. **No code is planned for PR C until they are answered**; its rows are listed above only.

No new durable record or field. So no design-fit review unless you want one for the new reader.

## Split: three PRs, not two

The four town rows turn on one unanswered question and retreat is one of them, so grouping retreat with sleep would hold the inn work for the town ruling.

| PR | behaviour | rows | allow-list after |
|---|---|---|---|
| A | inns from memory: sleep, recover, adventure recover | 3 | 9 -> 6 |
| B | guild hall and town hall from memory | 2 | 6 -> 4 |
| C | the town from memory: town, retreat, blocker, adventure ask | 4 | 4 -> 0 |

The test that counts the allow-list rows moves with each.

## Tests (real kernel, control included)

Each goal: knows the place -> walks to it; does not know it -> does not walk to it; a remembered place that no longer stands -> walks there, sees it gone, forgets it, project ends.

- Removed but unseen inn: the body walks to the remembered tile, sees it empty, forgets it, and the project ends on that tick or the next; control: the same inn standing.
- A full inn and a hostile hall are not chosen again inside the recheck window.
- Kinds: beds and halls serve coin keepers only, so the two kinds are two people kinds; an animal case only checks that nothing changed. Town and retreat: a human and a wolf.
- "Told a wrong place" has no mechanism today (nothing writes a known place from a report), so the test seeds the record. The record must name a building id that is absent: for an existing id `tactical` resolves the true position, a remaining true read.
- A and C: the hunger rows (the inn is a food place), gate-world digest moves named before the job.
- Existing unit tests that build a state where the body was never told the place will change: `test_recover_goes_only_to_a_bed_in_reach`, `test_guild_need_scorer`, `test_guild_join_scorer`, `test_adventure_goal_scorer` (A, B); `test_expanded_goals`, `test_cognition_immediate_fixes` (C). Found by reading, not run; changed expectations are asked first.

Docs per PR: Bible chapter 04, the content of the allow-list test; ledger at the milestone.

## Cases as sent to rpg-designer

1. A hurt or tired body knows no inn: rest where it stands, or search? 2. Full inn: refused for a while? 3. One reach for both inn goals? 4. Knows no hall: nothing, look, or ask? 5. What is "the town" to a body, animals included? 6. Knows no town: where does retreat go, and ask-for-information? 7. A hostile-held town hall? 8. May a place be learned by being told? 9. A place gone: end at once?

## Not checked

PR #1365's diff; retreat and tactical tests, observability and perf tests; whether tactical flight walks to the retreat project's position; which species in data reach adventure profiles; digest moves and cost.
