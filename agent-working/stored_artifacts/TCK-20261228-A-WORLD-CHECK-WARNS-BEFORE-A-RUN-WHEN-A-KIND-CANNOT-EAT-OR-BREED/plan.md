---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

Extend the report that exists. Read-only; no state, no world, no number changes. No design-fit review needed: no durable record, no shared mechanism, no seam between domains.

1. **A walking area.** In a new small module `src/engine/walking_areas.py`: `walking_areas(state)` gives a mapping tile -> area number for all tiles that can be stood on, four neighbours, by flood fill over the world extent. A world with no extent gives an empty mapping, and then nothing is called unreachable. If a helper of this kind exists already, use that one and say so.
2. **Food a kind can walk to.** Each row of `need_path_report` gains `cut_off`: the number of hungry bodies of the kind that can walk to none of these: a tile beside an inn that would serve the kind, a tile on or beside a food node it can eat, a body of another kind it can eat (`can_eat`) in the same area. Food another body carries does not count.
3. **A pair.** Each row gains `pair`: "not_needed" for a species without a reproduction profile, True when at least two grown or growing bodies of the species stand in one area, else False. A child counts: it grows up.
4. **The warning.** `advisory` stays one string. New sentences, joined with "; " to the old ones: "N of M bodies can walk to no food" and "no pair that could have young". The two old sentences stay word for word.
5. **Prey changes `hunger_path`** for a hunter: a kind with prey in the world has a path. The old sentence "hungers but the world has no inn and no food node" then reads "... no inn, no food node and no prey"; change its test with it, that is the point of the ticket.
6. **The tool** prints the rows as before and, last, on stderr, one line per world with a warning: world, kind, sentence. Exit code stays 0. Its JSON on stdout stays valid.
7. **Documents.** The line of SURV-06 that describes the advisory report: what it now checks. No parity file.

About 6 files. One run.

Built as above, with one difference: two existing report tests hold one human, a kind that breeds, so their expected `advisory` also gained the "no pair" sentence.
