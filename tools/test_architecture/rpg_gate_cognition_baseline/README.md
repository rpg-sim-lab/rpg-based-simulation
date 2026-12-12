# Stored goal-variety baseline of the daily rpg gate

`<world>.json` is the `cognition_metrics.json` of one gate run, byte for byte. The files carry no commit of their own, so it is recorded here.

| Field | Value |
|---|---|
| Gate run | `49039252896` (dispatch of `rpg-gate-report.yml`) |
| Head of that run | `95e56392d52cb727f4800c5e0c00f318bebf55a7` |
| Simulation code | main `f737a204dcf92b1b97d4dba4f6f33fe0fa4da4c8` (`src/`, `data/`, `config/` identical) |
| Seed | 42 (the lowest configured), one run per world |
| Ticks | 5000 |
| `--state` | not given: beliefs, known facts and the within-kind spread read "not available" |
| Provenance review | rpg-planner, accepted 2026-12-13 |

**A reference, not a target.** One seed per world and no band. The shares are survival-heavy, kept on purpose as the "before" picture.

## Refresh

Take the `rpg-gate-cognition-<world>` artifacts of a gate run on main (prefer the first scheduled run of the code you want as the reference), copy each `<world>/cognition_metrics.json` over `<world>.json` unchanged, and update the table above. A baseline is replaced only by a reviewed commit; rpg-planner reviews where it came from.
