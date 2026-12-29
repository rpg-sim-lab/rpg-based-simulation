---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

- The report exists: `src/engine/need_paths.py::need_path_report`, one row per kind of a compiled world, read by `tools/need_path_report.py`. It is advisory: it never raises and never blocks (SURV-06). It counts inns and food nodes anywhere in the world and measures straight distance. It knows nothing about water or walls, prey, or pairs.
- A tile a body can ever stand on: `src/core/standable_tile.py::static_obstruction` is None. An inn and a food node are used from an orthogonal neighbour, a node also from its own tile when that can be stood on.
- Whether one body can eat another: `can_eat(entity, other)` in the hostility rules (diet, own species, taboos). Whether it could beat it is another question and is left out: it depends on the day.
- Births (`src/world/births.py`): two grown bodies of one species whose species declares a reproduction profile. Sex is not modelled, so the ticket's "two of the same sex" has nothing to check. Some profiles also ask for friendship or marriage, which only a run can bring; a pair is counted without it.
- The worlds of the daily runs are the ones named in the nightly batch workflow.
