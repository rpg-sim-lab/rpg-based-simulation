---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL
date: 2027-01-02
tags: []
---

# Plan: a hungry body that cannot eat here goes on

Six tickets, one branch (`rpg-ubuntu-hungry-body-goes-on`, on top of the land batch), one commit per ticket. The rules are rpg-designer's (answers of 2027-01-02 below). No new record, saved field, number in code, random draw, and no kind or faction named in `src`.

**In one sentence:** a way to food that cannot help this body now ends, and the body does the next thing that can.

## Step 1 (one worker run)

1. **Who uses a town** (TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT). `_uses_town` in `src/ai/goals/scorers.py`: a body uses a town when it keeps coin and the town is not held against it. Where its home lies says nothing. The unit row `test_a_body_homed_in_a_settlement_is_scored_without_coin` is turned round (rpg-designer, 2027-01-02) and renamed. Rows: a wild body placed on town ground is not scored; a resident with coin is.
2. **A plant eaten bare ends the visit** (TCK-20270101-A-PLANT-EATER-STARVES-BESIDE-A-BARE-PLANT, TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS). In the end checks of the running project (`_evaluate_strategic_intent`, `src/systems/strategic_systems/intelligence.py`, where an errand's end and a met purpose are read), a current hunger project also ends when its target is a node the body itself remembers as not open. End: `ABANDONED`, `PLACE_GONE`. No wait-or-go comparison: a body does not know the wait. (Corrected after the review: the grown-again plant cover waits 1,200 ticks and more, a berry thicket about 100; a walk of 15 tiles costs about 20, so leaving is right for both.)
   - The body's own memory (`KnownPlace.seen_state.open`) keeps it from choosing the same plant again; no new memory.
   - The check is one small function with the two answers of this item and the next, beside `errand_record_closed`, in a file without a cognitive-complexity excess.
   - Scene (real kernel), small plant eater and a goblin on berries: the plant empties while hunger is above its end; a second known plant at 15 tiles: the body goes there, eats, and does not turn back to the same bare plant. For TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS: the other thicket is 3 tiles off, and the goblin eats within 60 ticks. Control: the plant has enough charges, the body stays and eats there.
3. **A search that cannot see ends** (TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL). The same check: a current hunger search (`SEARCH_TARGET_ID`) ends when `search_probe`, asked with the same classes as the search step asks, says `PROBE_TOO_DARK`. Only searching blind is barred: a walk to a remembered place that can feed the body goes on in the dark. If that turns out not to be so on today's code, stop and report.
   - `_can_help_now` in `src/ai/goals/opening_steps.py`: for a body that can already pay for a meal, only a place that serves a meal (or whose sign is unread) helps; a sale or a shift does not.
   - Scene (real kernel), human and orc, coin in hand, a shop known, no inn known, start at dusk: never over 100 ticks awake on one tile; sleeps or rests away from the door; finds the inn in the morning and eats. Controls: the same start in the morning; a goblin, which sees at night, searches on and eats in the night. The body sleeps through: the closed search does not wake it every few ticks (count its wakings). Write down the health it has by morning.
   - The words of `test_at_dawn_the_probe_passes_and_search_reopens_on_the_same_project_from_where_it_held` follow the new rule.

## Step 2 (one worker run)

4. **Near before far, and a town last for a body it cannot feed** (TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST). `src/engine/search_cells.py` only. For a body that does not keep coin, inside each distance ring the cells that any settlement region holds (`settings.settlement_region_types`) come after the others; how the rings widen and the order inside the two groups do not change. The rings of such a body start from every wild region that holds its tile (a homed body: its home's tile), and from the one region that wins the tile, as today, only where no wild region holds it. A cell counts as held by a town also where wild land lies over it. For a body that keeps coin nothing changes. It holds for a homed body inside its range too.
   - The xfail row `test_night_graze_a_grazer_with_cover_fifteen_tiles_off_holds_too_dark_until_dawn_and_then_finds_it` loses its marker. Its night check follows the night rule: measured, the body holds in the dark until it is starving (hunger 95, tick 270), then searches at the short night reach and takes the cover at tick 468. So: the cover is not taken before the body has reached `search_night_hunger_line`, and is taken within 900 ticks. Rows: a wolf without prey in sight takes the town cells of a ring last; a human with coin at the same tile looks as today; a body without coin in a region that is only town still gets a cell.
   - Check the two other readers of the tiers: curious walks (`ground_walk.next_leg`) and `look_open`.
5. **A paused search past its time ends** (TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING, item 1). `expire_suspended` (`src/core/strategic.py`) also ends a suspended record whose active objective has an `errand_search` with `until_tick` reached: `ABANDONED`, `TIME_SPENT`, before any goal is scored. An ask has the same shape and the same end if its own rule ends it at that tick; else leave the ask alone and say so. Rows: past its time it ends and the running goal stays; inside its time it is taken up again by the margin of divergence 2.322.

## Step 3 (planner)

Docs: Bible ch04 (search at night, search order, town return, ends of a hunger goal), divergences from 2.375, parity ledger, notes for the mechanism entries to rpg-planner. Wide tests; one fresh review; PR.

## rpg-designer's answers, 2027-01-02
Night search stays barred for a body that is blind in the dark (the control is a goblin). A bare plant ends the visit. Cells held by any town are last inside their ring, overlap included; this replaces "overlap counts as wild" in the ticket. A hungry body in the dark that is not yet tired may stand without a goal until sleep bids: a known gap, named in the PR, as the daily world report counts long stands. Who uses a town is decided by keeping coin.

## SimQ
No new event: an ended goal and a started one are recorded today. SimQ cannot see why a body left a plant or a search; the daily world report shows long stands and starvation.

## Wrong if
More bodies starve because they now sleep hungry; a body jumps between two bare plants; a searcher in a town finds no cell.

## After the review (rpg-designer, 2027-01-02)

- A body that keeps no coin is helped by no building, also one whose sign shows no service.
- A body that can pay and knows no place with meals takes one look at a town through any place it knows there, with or without goods; this replaces "only a place that serves a meal or whose sign is unread" above.
- A search that has swept every cell ends like one that cannot see.
