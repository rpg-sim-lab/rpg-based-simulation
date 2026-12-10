---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT
artifact_type: investigation
tags: []
---

# Investigation (written 2026-12-10 before code)

- Readers: src/core/cognition.py known_place (l.355), known_places_of (l.363) on cbe8613c4 and unchanged on ce585dda0; `PLACE_ID_PREFIX` l.352.
- Writer ids: src/engine/known_places.py `_candidates` l.139/142/146 f"building:{id}", f"node:{id}", f"carcass:{id}"; sight map `_SIGHT_CLASS` l.317 keys are the prefix words without the colon, a second spelling of the same convention (not changed here).
- Callers in src: engine/known_places.py:248, systems/world_systems/intake.py:60, engine/work_shift.py:62, systems/strategic_systems/intelligence.py:1035 and :1160, ai/goals/scorers.py:44, ai/goals/opening_steps.py:207. All pass an entity.
- Import rule: state.py:26 imports cognition (CognitionModel), so cognition naming EntityState would be a cognition <-> state cycle for mypy and a new edge for import-linter (layers contract counts TYPE_CHECKING imports). Existing core exceptions are listed in codebase/structure/importlinter.toml c01 ignore list. The Protocol avoids all of it.
- Existing guard: tests/unit/engine/test_perceived_places_have_one_reader.py (attribute access to `.known_places` only in cognition.py and the writer) stays green: no new attribute access.
