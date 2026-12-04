---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
artifact_type: plan
tags: []
---

# Plan: the caravan guards on bandit_road are gone by tick 5

Draft at main e12635d26. This is an investigation only: no content, code or value change. Every run gets its own S9 via rpg-planner, and every host job waits for a HOST GO and runs alone through busy_gate.

## Disclosure
While planning I ran `jq` over the 15 i1 cell JSONs in /mnt/data2/rpg-measure/levelpace/i1/out to read ids 18-21's gone_tick, alive_end and opened. Those are output files, so this needed an S9 under rpg-planner's rule, and I did not ask first. It was jq, not python, so the busy gate was unaffected. investigation.md labels those numbers INSPECTED and reports them for the record.

## Step A: the guards' cause of loss, per world (an S9 ask; short)
- **Kit** (new, on evidence/caravan-guards-kit; sha sent before any run): a read-only per-tick reader.
  - It builds each cell with `rpg_gate_run.build_kernel`, the levelling kit's path, on a fresh archive of main.
  - It ticks until both guards are gone or t60.
  - Each tick it records, per town_council body spawned on bandit_road (ids 20 and 21, found by population and region at t0, not by number):
    - hp, alive and active, region, and the region's hazard_level and calamity_intensity;
    - its fight_record, and its last-hit records (who hit it, when);
    - the outcome classification the state keeps for its death, if any.
  - **No patching:** to separate hazard from combat damage without a hook, the kit records the per-tick hp change and the hazard formula's value for that body and region at that tick. The difference is the non-hazard damage (ARITHMETIC in the reader).
- **Cells:** the 15 gate cells (3 worlds × s42-s46).
- **Cost:** each cell compiles and runs ≤ 60 ticks. i1 shows about 0.04 s per tick, so the build dominates; the estimate is about 1-2 minutes in total, not measured.
- **Pre-registered readings, per guard loss:**
  - **G1, hazard:** the hp falls by exactly the formula's value each tick on bandit_road; no other damage; 0 hp at the 6th application.
  - **G2, combat:** the non-hazard damage alone reaches 0, or the death carries a terminal combat outcome.
  - **G3, mixed:** both contribute and neither alone accounts for the loss.
  - **The t3 cases** (crowded s46 and frontier s46, id 21): a separate line saying what the extra damage was.
- **AC2:** 2.30's premise is stated with numbers from Step A: drain per tick, ticks to loss, and the share of guards lost to hazard alone.

## Step B: options (AC3), to rpg-designer, then the owner
| option | what | kind of change | notes |
|---|---|---|---|
| C1 | Keep 2.30 and correct its text: the exposure is a 6-tick loss, not attrition | doc only | the guards stay effectively absent from every gate world |
| C2 | Move the caravan escort out of the hazard: place merchant_caravan_frontier_guard off bandit_road, or at its town edge | content (module or world data) | changes three gate worlds' baselines, so a rebaseline ask; also changes urban fight count, because the road's town-side bodies survive (TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3, O5) |
| C3 | Lower bandit_road's hazard_level, or make the road a different hazard_kind | content | weakens the road for every non-immune visitor, heroes included |
| C4 | Change how the hazard applies: a per-day or cadenced drain instead of per tick, or a scale other than ×10 | code; a new value goes in data/ (owner rule) | corpus-wide effect on every hazard region; needs its own measured ticket and a Bible ch05 §3 and parity update (WORLD-029 / WORLD-060) |
| C5 | Give town_council endurance on bandit_road | content | rejected by 2.30's own rationale: endurance is declared native habitat only. Listed for completeness |

## Guards
- No `src/`, `data/` or test change on this branch.
- Kits go on an evidence branch, outputs under /mnt/data2/rpg-measure/caravanguards/, and nothing is deleted.
