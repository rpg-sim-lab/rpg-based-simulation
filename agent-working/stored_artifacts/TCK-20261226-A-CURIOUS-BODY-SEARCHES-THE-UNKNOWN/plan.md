---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
artifact_type: plan
tags: [cognition]
---

# Implementation Plan — TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN

## Summary
A second option of the `CURIOSITY` scorer: an errand whose target is the ground, not a known place. It walks the existing cells, ends when a place the body did not know appears or its time is spent, and bids on the same scale as everything else. First the step's settings are split from curiosity's, then the two follow-up gaps in the shared step are closed.

**Two pull requests, both only after #1424 is on main:**
- **PR A** = steps 1-3 (settings split, no rest on a refused way, typed backoff end).
- **PR B** = steps 4-8 (the search). PR B stacks on PR A.

**Design-fit review on this plan is required before code** (new durable record, shared mechanism). The ticket's estimate (6 files) is low: about 16.

## Steps (one commit each)

**PR A: steps 1-3. PR B: steps 4-8.**

### 1 — Split the settings (no behaviour change)
- `errand_settings` keeps only the step's numbers: `look_ticks`, `rest_ticks`.
- New one-record family `strategy/curiosity_settings.yaml` / `CuriositySettingsDefinition` / `src/content/curiosity_settings.py`: `bid_base`, `bid_per_pull`, `bid_cap`, `options` (`ErrandOptionRow` renamed `CuriosityOptionRow`). Same values.
- Also: settings_schema.py, repository.py (family spec, index, export), matrix_settings.py, content_usage_matrix.md, curiosity_scorer.py, the tests that patch `errand_settings` for rows. `strategy/errand.py` imports nothing of curiosity's.
- Say in the commit that the catalog fingerprint changes.
- Do not change any number, the scorer's choice, or the step.

### 2 — A refused way does not rest the place
- Remove `WAY_CLOSED` from `_RESTING_ENDS`. The navigation give-up and experience records are already the memory of a closed way, with their own review time.
- curiosity_scorer `_candidates`: skip a place for which `propose_target(entity, position, tick, objective_walk_purpose(GoalKind.CURIOSITY))` is None, so it is not re-bid and ended at once.
- The end itself stays `WAY_CLOSED`; `DESTINATION_GIVEN_UP` still rests 2400 ticks.
- Update ch04 §16 and divergence 2.303.

### 3 — A rejection-backoff abandon is typed
- New `ProjectEnd.REJECTED_OUT`; intelligence.py:1119 ends through `end_record(project, ABANDONED, REJECTED_OUT, current_tick)`, for every project kind (no kind test).
- World hashes may move wherever the backoff fires: say so in the commit.
- Add REJECTED_OUT to `_RESTING_ENDS`.
- **Do not add `ended_blocker_stamps` here.** It changes how blockers come back, which is another behaviour; it goes in one ticket with the shopping abandon (draft: `ticket_draft_untyped_ends.md`). Until then a resolve_blocker ended by REJECTED_OUT stamps no blocker, as today, so the "any typed end" comment on `BlockerState.last_project_end_tick` gets a line citing that ticket.
- Other writers of `ended_by` are unaffected: `end_record` raises on a second end, and this site sees an ACTIVE record only.
- Do not touch the shopping abandon at :1229 (same draft ticket).

### 4 — A second target form, declared by the act
- `ERRAND_ACTS` becomes act id -> `ErrandActSpec` (frozen, code): `present(state, body, objective)`, `at_place(...)`, `on_the_way(...)`, `moving: bool` (the position changes under one target id, so the errand has no one way that can close), `marks_cells: bool` (walking it sweeps the ground it passes; set only by the ground act). Contract: a `moving` act never ends `WAY_CLOSED` on arrival, so its `on_the_way` must bound it itself (the ground act does so with `until_tick`).
- `errand_end` order: not `present` -> `PLACE_GONE`; `on_the_way` answer; arrived -> `at_place`; else `WAY_CLOSED` only when not `moving`.
- `look`: present = `known_place(...) is not None`, moving False. Behaviour as now.
- A ground act: target `UNEXPLORED_TARGET_ID = "unexplored"`; present = the current cell is unswept or another cell remains (so searched out ends `PLACE_GONE`); moving True. The step still names no goal.
- `_target_position_moves` also returns True when the active objective's act spec is `moving` (no new row per goal kind). A suspended search resumes within its time like any other record; no special case (`until_tick` is absolute, so suspended ticks count).

### 5 — The search brief and its end
- New frozen `ErrandSearch(classes, known_before, until_tick)`; `ObjectiveState.errand_search: Optional[ErrandSearch]`, last field, omitted from the canonical dict while None; same path as `errand_act` (GoalScore -> generic project branch at intelligence.py ~1430). `known_before` = sorted ids of the known places of `classes` when it set out.
- Checkpoint `FieldRule` (fill None); confirm the nested record restores as a record, not a dict.
- Act `explore`, on_the_way: a known place of `classes` not in `known_before` -> `ARRIVED` (done); else `tick >= until_tick` -> new `ProjectEnd.TIME_SPENT` (ABANDONED, rests). at_place: None.
- The rest is keyed (act, "unexplored"), so any resting end holds the next search for `rest_ticks`.

### 6 — A searching body marks the cells it walks
- One predicate `walks_cells(body)`: hunger project active, or the current active project's errand act has `marks_cells` (not `moving`: a walk to a moving listener would otherwise mark cells and hide them from the hunger search). Use it for the proximity mark (search_cells.py:422, known_places.py `_search_sight`). Settlement and town arrival marks stay hunger-only.
- The mark needs sight of the food search AND of the brief's classes (the classes alone when the diet has nothing searchable), so a mark still means the food was looked for. Night without that sight: no mark and no bid (same test in the scorer).
- `swept_cells` has one writer (`with_marks`, in `KnownPlacesPhase`); this adds marks through it only. Hunger will skip cells a curious walk swept: intended.
- The hunger step (`_search_step`) is not changed.

### 7 — The option
- `next_search_target` gets an optional cell ranking; default = today's order. Curiosity ranks, inside the nearest tier with an unswept cell, by (number of unexpired marks plus known places in the cell's compass sector from the body, distance, cy, cx). Cells with a refused way are skipped.
- A leg is held until its cell is swept or its way refused, then the next is picked, so the direction does not flicker. **The held leg is read from the `target_position` of the active objective of the live curiosity record** (`same_kind_record` + `errand_objective`, as `_held_bid` reads today): the leg's cell is `cell_of(target_position)` (`snapped_target` stays inside its cell), swept is read from `swept_cells`, refused from `propose_target`. Nothing new is stored for it.
- Row `search_unknown`: `act: explore`, `drive: curiosity`, `places: [building]`, `give_up_ticks: 1200`, `bid_per_bravery` (0 on the visit row). Row validation: `explore` needs `give_up_ticks`; visit-only fields are optional for it.
- Scorer: best bid per option, highest wins, ties by row order. Dullness is the existing one. No rule says "search only when nothing to visit"; the numbers weigh it (search wins when brave or when visit bids are absent). First values unmeasured, `min(bid_cap, ...)` kept.
- The held bid matches an option by act, and for a moving act supplies the held or next leg position.

### 8 — Scene and docs
- Kernel scene (test_plan.md); ch04 §16, with one line stating the limit: a homed body searches only inside its leash, so it may soon be searched out; one divergence entry (next free number at the time); `errand_step` in registries/mechanisms.yaml; `make knowledge-index-update`. Parity ledger at the milestone.

## Scope guards
No asking or telling; no `KnownPlace` change; no hunger step, own land or hunt reach; no new drive rows; no preemption rule or reflex (hunger and danger win by their bids); no tuning run; no new drive-profile data row.

## Dependencies
PR A: 1 first; 2 and 3 independent. PR B (on PR A, after #1424 is on main): 4 -> 5 -> 6 -> 7 -> 8.

## Acceptance
"Two kinds or more: a curious fed body finds a place it did not know and stops; without the drive it does not set out; hunger or danger ends the walk": steps 4-7, proven by the step 8 scene. "Finds" means: afterwards the place is in its known places and can be the target of a visit. "Without the drive" means: the control never leaves.

## Seams for design review
1. **Act registry** (`ERRAND_ACTS` -> `ErrandActSpec`): `present`, `at_place`, `on_the_way`, `moving`, `marks_cells`. Read by `errand_end`, `_target_position_moves` and `walks_cells`. Is it free of one-use coupling?
2. **New durable record** `ErrandSearch` on `ObjectiveState`: carried from `GoalScore` through the generic project branch; canonical dict and checkpoint rule.
3. **Cell marks**: `walks_cells` adds a second writer condition to `swept_cells`, which the hunger search, `look_open`, told regions and run_ledger read.
4. **Cell ranking**: an optional ranking on `next_search_target` (cognition bid -> engine walk).
5. **Held leg**: the scorer reads it back from the objective's `target_position`; `retarget_search_objective` moves it.
6. **Typed end** `REJECTED_OUT`: a generic pass change that every project kind sees.
7. **Settings split**: two one-record catalog families; the step imports nothing of curiosity's.

## Planner rulings (2026-12-26)
1. What it knew before is kept on the objective; no `first_seen_tick` now.
2. No rest on a refused way; the way's own memory with its review time is enough.
3. The backoff end is typed for every kind; hashes may move. No `ended_blocker_stamps` here (other ticket).
4. Direction is the sector ranking, leg held.
5. Suspend and resume within its time; no special case.
6. Two kinds: the existing curious profiles (cautious_commoner, profit_seeker) on two different species.
7. The leash is a limit: one line in the ticket and in ch04.
- One flag (`moving`), not `fixed_way` and `moving`; `marks_cells` is a different fact (design-fit COUPLED on 50c329da3).

## Open for the planner
- Ruling 6 also says "Raiders and heroes get curiosity in PR B; no data row here". This is ambiguous beside the split above, where PR B is the search: it can mean another piece of work's PR B, or rows added in this PR B (`opportunistic_raider`, `disciplined_protector`; both profiles are shared by several species and archetypes). This plan adds no data row. By default only `human` maps to a curious profile, so the scene sets the profile on its second species' body.
- PR A and PR B share one ticket, and each PR must close a completed ticket: PR A needs its own ticket, or the two land under another arrangement.

## Deviations (steps 4-8, implementation)
- `strategy` is below `engine` in the layer contract, so `strategy.errand` cannot import the cell walk: `errand_closed` / `errand_end` take `ground` (`GroundRemains`), passed by the strategic pass from `engine/ground_walk.py`. `present` takes (state, body, project, objective, ground).
- The ranking, next leg and held leg are in the new `engine/ground_walk.py`; `walks_cells` is in `search_cells.py`.
- `bid_per_bravery` applies to (bravery - 0.5): a term on bravery itself would outbid the visit for every body with any bravery.
- `stale_ticks` and `nearby_tiles` stay required for the explore row (the dullness reads them); reach and fear fields are visit-only.
- Divergence 2.308. `make knowledge-index-update` not run.
- A goal scored 0 is not carried on (`may_carry_on` False at score 0), for every goal kind (approved by rpg-planner).
- The curiosity utility is 0 under a present threat (approved by rpg-planner).
- The guild visit still bids at full project capacity when it has its own live record, current or suspended: that record already holds its slot (approved by rpg-planner).
- `town/quest_offer.quest_budget` rule: the body's own live hall visit does not count against the project limit (approved by rpg-planner).
- Two events, `search_started` and `search_ended` (approved by rpg-planner).
- A walk ends `PLACE_GONE` once the body cannot see to search (`ground_walk.can_see_to_search`, shared with the bid); a search objective with no brief or option row raises `ValueError`.
- The cell ranking is by eight compass sectors; scorer options are tried from the highest bid (ties by row order); neutral bravery is `neutral_bravery` in `curiosity_settings` data.
- PR A (steps 1-3) reached main before PR B; this ticket closes with PR B.
- The kernel scene uses a merchant and a wolf given a curious drive profile, unhomed; the danger arm is the merchant only.
- Design-fit verdict on the plan: COUPLED at 50c329da3 (`moving` also decided which cells are marked); fixed in b038dbe87 by a separate field `marks_cells`; recheck FIT. Finished code: FOLLOWS THE DESIGN; the three later rules and two events are listed in this section.
