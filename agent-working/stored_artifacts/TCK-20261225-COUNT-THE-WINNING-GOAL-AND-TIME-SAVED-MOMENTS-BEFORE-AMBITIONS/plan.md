---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS
artifact_type: plan
tags: []
date: 2026-12-25
phase: open
---

# Plan: count the winning goal and time saved moments, before ambitions

No change in `src/`: the records exist. Tools only, in `tools/rpg_measure/`, with tests of their arithmetic.

**Pins.** Base: `316a69d82` (main before scored brain PR 2). New: PR 2's head, today `bd4e65434`; re-run on its merged commit.

**1. Winning goal and score, per kind.** Turn on the existing `goal_choice_trace` (`OBS_GOAL_CHOICE_TRACE`, off by default; tested to keep the state hash) in a driver run; join `entity_id` to the body's kind from the run's state. Report per kind: winner counts, its score, and the share of passes whose best candidate is under 25 and under 50, per pass and per body. The daily batch records no goals or scores, and is not changed. The driver also compares the final state hash with the trace on and off.

**2. How often bodies think.** Count goal passes per body and tick at the two entry points, including the early returns that write no trace row. On PR 2 also count `decide()` calls, as a separate number.

**3. Saved moments.** On the base, `sandbox_world` (town, wolves, a grazer) and `crowded_frontier` (fights), 30 ticks each drawn with a fixed seed over 7,200. Save with `dump_with_schema` + pickle (the RNG checkpoint is in the state). One script, run on both trees, loads a moment, builds the kernel as the gate harness does, warms up on a second copy and times one whole tick; 5 repeats, alternating trees, median; sum over moments. Each moment is labelled town, fight or open from its state, for the report only. First step: load one saved moment on PR 2. By reading, it loads (no persisted field added or removed); untried. If it does not, I tell you before anything else.

**4. Life stories.** One page each from the same driver run: what the body chose, where it went, what happened to it.

**5. 60 days.** Time 4,800 ticks of `sandbox_world` (24 bodies) and extrapolate to 144,000; run it whole only if that says under an hour.

**Host jobs:** (a) base: save moments, goal counts, life stories; (b) one load on PR 2; (c) timing, both trees; (d) the 60-day sample. Each through the queue.

**One question.** No townsperson hunter is placed in any world (`hunter` is an archetype no world uses). My proposal: the life story takes a town body that goes out to fight (a scout, guard or hero), said as such. Or do you want a body staged for it?
