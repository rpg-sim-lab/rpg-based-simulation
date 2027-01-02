---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, three casters:** apprentice, druid and spirit through the production paths, each with a wolf walking up from 8 tiles. Final result: the attack rows of the first two name `spark` and `thorn_shot`, magical, the first one before the wolf is beside them; the spirit's names `cold_touch` with the wolf beside it. Control: a test catalog that gives all three `basic_melee`: first blow physical, beside the wolf.
- **Two casters, one body:** the same stat profile with `arcane_bolt` and `moon_ray`: reach 4 and 5, and time between blows 1 to 1.5 in a test catalog with those paces (also when the shipped paces are still 1.0). A blow is never held longer than the largest pace allows.
- **Nobody else changes:** the table of the ticket before is unchanged for every archetype that got no special attack, except the staff as a club (reach 1).
- **The weapon type decides, one body, four hands:** an arcane mage with a staff casts the bolt at reach 4; with a sword he gives the basic sword blow and wears the sword; with empty hands his fists. A guard with a staff clubs at reach 1; with a sword he slashes.
- **A warrior who has learned magic:** a guard given Fireball, who meets its requirement: Fireball when it is ready, slashes in between; with a staff in the hand he clubs and still casts Fireball.
- **Gear choice:** a mage offered an iron sword keeps the staff; a guard offered a staff keeps the sword.
- **Fireball:** an arcane mage has it from the start and lands it from 4 tiles; an apprentice and a healer do not have it.
- **Judgement:** a druid with his staff judges himself stronger than a farmer with the same body and the same staff.
- **Refusals at load,** each naming file and row: a starting skill whose requirement is not met. Control: the shipped content loads.
- **Fresh and restored:** a body just made, and one restored from a checkpoint older than the change, have the row's reach (and pace) before anything recomputes their stats; the restored mage casts at 4.
- **Fireball stays above the normal attack** for each archetype that knows it, by the formula.
- **Newborn:** the child of two arcane mages has the ordinary attack of its newborn archetype.
- **Checks:** `tests/unit/content`, `tests/unit/combat`, `tests/unit/entities`, `tests/unit/progression`, `tests/unit/worldassembly`, `tests/unit/core`, `tests/unit/domains`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
