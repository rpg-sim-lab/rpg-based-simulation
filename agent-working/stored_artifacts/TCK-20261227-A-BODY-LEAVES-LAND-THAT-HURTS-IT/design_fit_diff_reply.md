---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
date: 2027-01-02
tags: []
---
# Design-fit reply on the finished diff (architecture-reviewer, head ffa354028, 2027-01-02)

Verdict: FIT_WITH_NOTES. The code follows the plan and the Bible. Finding 1 is a real fault in play and belongs in this PR; 2 and 3 need a line of text at least. Step 3 is not built and was left out.

No test suite and no simulation was run. Findings 1 to 3 were executed on small hand-made states; the rest was read.

## Findings, worst first

1. **A paused walk off harmful land is taken up again with its old tile.** `src/ai/goals/live_record_route.py`, `_resting_at_candidate` (called by `_resumed_at_candidate` and `_route`) moves the tile only for `RESTING_TARGET_IDS`, not for `LEAVE_SPOT_TARGET_ID`. Then `_walked_to` (`src/engine/rest_tile.py:124`) reads that old tile as "the one it already walks to" and keeps it for as long as it is allowed, at any distance. So it is never corrected.
   Executed: harmful land from y 19 to 40, body at (5, 39), a leave record paused for 50 ticks with its tile at (5, 18). `harmless_tile_near` says (5, 41), two tiles away. The pass resumes the record with (5, 18) and keeps it in the next two passes: 21 tiles through the harm. The same for a live record that is not current. Hunger or a retreat over 29 pauses the walk, so this is ordinary play.
   Fix: let `_resting_at_candidate` move a leave step too (same id, other position). Row: a paused and a not current leave record, body elsewhere, take the nearest tile.

2. **A detour holds a body on killing land, and ch04 says the opposite.** `src/systems/strategic_systems/intelligence.py:1207-1226` opens a `detour` before the goal scoring, with `score=best.score + 50.0`. No goal scores it, so it is not priced and not refreshed, and leaving (20) never beats it. Executed: a running unlocked detour at 52 on level 2 land, full pass: nothing changes. ch04 "Limits of both rules" says an unscored project "gives way to leaving at once, since its stored score is small".
   Fix: name the detour in that limit (not priced, holds until it ends), and correct "at once". Pricing it is another ticket.

3. **A paused leave record takes a project place after the body is safe.** `_purpose_is_met` is asked of the current project only. A body that gets off under another goal keeps the paused record until it expires, `has_project_capacity` (`src/core/strategic.py`) counts it, and a new goal can be left out meanwhile (executed with one place). There is also no `left_harmful_land`. ch04 says only that it stands outside the trims.
   Fix: one line in ch04, or end a paused leave record once the land takes nothing.

4. **The generator's wild has no hazard kind.** `src/worldgeneration/generator.py:111-124`: both wild regions have a level above 0 and no `hazard_kind`, so PHYSICAL, which no kind endures. The harm is old; new is that the wild kinds placed there now walk out, toward the town. Shipped worlds are not touched.
   Fix: `hazard_kind="NATURAL_TERRAIN"` on both, or a follow-up ticket with the population numbers.

5. **Hazard names have two lists.** `HAZARD_KINDS` (`src/content/schema.py:81`) says it is what a region can carry. ch05:116 and `src/worldbuilding/schema.py:92`, `recipe.py:71` also name `TOXIC_GAS`, and a region's name is not checked at load, so a typing error there still means full damage without a word. ch05 "Hazard names ... are checked when the content loads" is true of species rows only.
   Fix: take TOXIC_GAS out of ch05 and both descriptions, or into the list; say "in a species row".

6. **Three small text or data remains.** `docs/world_rules/space-environment/environment.md:303-306` still says "Endurance is declared per faction": add "until divergence 2.370". `m1_kernel_spec_items_2_6.md:153` still says CONFLICTING for tolerance. `tools/rpg_measure/goal_classes.json` has no `goal:leave_land`, so its ticks count as unclassified (curiosity and own_land are missing there already): add it to "survival".

7. **Cost, no fault.** `goal_land_rows()` builds and checks the whole table for every body at every goal pass (`src/engine/land_cost.py:29`), as `activity_settings()` does. Leave it, or keep it once per catalog.

## The seven changes of the first read

| change | in the code |
|---|---|
| 1 no modifiers on `leave_land` | yes, by `last_resort`, not by kind |
| 2 never refused a place, trims | yes, with rows; see finding 3 |
| 3 the real line of 11, margin test | yes, in ch04; the test reads the default profile only, and no code calls `derive_profile` |
| 4 ends ON the tile, own id | yes; the resume path was missed (finding 1) |
| 5 ticks still to come | yes, by the action record |
| 6 signature, typed stay, one row per kind | yes; the check is made at the first goal pass, not at catalog load |
| 7 adventure route and own land | yes |

## Checked and right

- One rule in one place: `hazard_rate` is the only rate (drain, rest tile, price); `land_cost` the only price; `harmless_tile_near` shares the rest search. The weight 80 is read from the recover settings.
- Price: before the modifiers, once, never below 0, escalation cut last; the running goal reads the same list. A retreat and a goal without a place are not priced. Table and ch04 agree with the plan.
- Layers, durable state and determinism: scorers read only; the project is the only record; the trim loops over a set of kinds but only collects ids, so the order does not matter. No kind, role or hazard is named in the choice. Values are data.
- `hazard_immunities`: no reader left in src, data, tools, frontend or registries. In the docs only records of the past and the two lines of finding 6.
- Trace: `land_price` is in the record and its contract. The event is in the ledger, the coverage page and the unscored list.
- ch05 table equals `species.yaml`; the drain formula carries the share.

## Watch in play

- Goals that pay the way only (search, curiosity, own-land rounds) cost little per leg, so a body can go in, be sent off by `leave_land`, and go in again. Named for stays without an act, not for these.
- Trauma above 50 raises a region's hazard with no way down. A town with that kind of land is now left by its people, where before they stayed and died.

Identity: one `leave_land` project per body. Coupling: none. Seams as planned, plus `GoalScore.land_pos`, `land_price` and `Way.stay_ticks`, all neutral.
