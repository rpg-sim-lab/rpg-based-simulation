---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK
artifact_type: test_plan
phase: inprogress
date: 2026-12-20
tags: []
---

# test_plan for TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK

- Per method (4): with a catalog whose species has a dangling sense profile, the spawn raises `SenseProfileError` naming `EntityGenerator.<method>`.
- A profiled species builds the same body as before (existing spawn tests unchanged).
- An unknown kind still spawns (option B).
- Content load: a dangling profile on a non-breeding species is refused; committed content loads.
- The species literals src spawners name (human, goblin, dragonkin) are in content and resolve a profile.
- Source scan passes with the `generator.py` row removed (the one intended edit to an existing test).
- Kit: the usual verify shape with OUT_WANT, plus a short gate-world run reading logging_errors. @slow in touched test domains.
- Risk to check first: a test that loads a catalog with a dangling profile and expects success.

## Added by rpg-planner's GO (2026-12-20)
- Real build path: compiling a world with the classic compiler over a catalog that has an unprofiled content species raises `SenseProfileError` before tick 0, not a WARNING. If it is swallowed, stop and report to rpg-planner; `kernel.py` is not edited here.
- Mutant: putting a direct `V2EntityBuilder(` back into `generator.py` fails the source scan.
- Kit: EQUAL required in both cells; logging_errors on the three gate worlds.
