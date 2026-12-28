---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
artifact_type: investigation
date: 2026-12-29
tags: [cognition, feature-flags]
---

# Design-fit reply (plan before code, at 0e7122d14d; source searched, no game code run, the reader tried on stand-in classes)

```
DESIGN-FIT TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
Identity: a removed name, <module>.<qualname> plus field; no new record
Lifecycle: declared in the commit that deletes the name; stays while old checkpoints must load
Consumers: later pure removals unchanged yes; trust records becoming the card (2a) unchanged no (note 3)
Coupling: none
Accepted coupling: none
Seams: load_payload(payload, schema): neutral
Principles: P6, P8 met; the others are not touched
Verdict: FIT_WITH_NOTES
Reason: the reader is neutral and the smallest form that works; it needs two guards, and the run order misses the trust ticket.
```

## Notes, each with the change to make

1. **A class with a removed field and a renamed one passes the check and then crashes.** `check_schema` maps old names through `replaces`; the reader sets the old name and raises AttributeError (seen on stand-ins). No class in this PR has both (`KnownPlace` has the only rename). Change: pass the saved list through `_renamed` before `_reader_of`, and add one test.
2. **The reader is right only for frozen, slotted dataclasses.** Others save a dict or a pair, and the loop fills in wrong values without an error (seen on stand-ins). All classes cut here are frozen and slotted. Change: `zip(saved, values, strict=True)`, and raise CheckpointSchemaError when `values` is not a list.
3. **The reader drops values; it does not convert them.** The card must carry trust and grudge over from the old fields, and a `fill` rule sees only the loaded state, where they are gone. Change: say so in the comment on the tables. Step 2a adds its converter in `set_state`, where every old value is at hand by name. Build nothing for it now.
4. **The cache reset covers bodies only.** Components, groups and guilds have a `_canonical_cache` too. None of them loses a field here. Change: one docstring line: "a removal inside such a record must reset its cache as well".
5. **The trust ticket is missing from the run order.** Its plan edits `relationships.py` (`process_update`), `update_models/social.py`, `social_systems/appraisal.py` and `tactical.py`. These are files of steps 6, 7 and 8. Change: start steps 6 to 8 after it merges. Its guard may list `prune_low_salience` as an allowed reader of trust; step 7 then deletes that row. Correct "Only run 5 touches files of the two tickets".
6. **Three tool files name the registry rows to be removed.** `tools/mechanism_registry/mechanism_atlas_card_mapping.py:57-68`, `mechanism_capabilities_card_mapping.py:185-200` and `mechanism_wiring_map_classdef.py:47,50,70`. Change: add them to the step that removes each row, and the ids to the final name search. Also not in the docs list: `docs/engine/capability_registry.yaml:76` calls this perception model OFFICIAL; correct it in step 9.

## (a) Is step 1 the simplest form?
Yes.
- **Two-stage read into plain dicts:** needs a second step that rebuilds every typed record and restores shared references. More code.
- **`__setstate__` on the classes:** it sees only positions, not the saved names, so it must guess from the length, and it puts file history into the domain classes.

Tried on stand-ins: a shared object stays one object, and the type after the switch is exactly the real class. By reading: `isinstance` holds during the load, since the reader is a subclass. A class that lost a field and gained one at the end loads with the new slot unset, and `fill_missing_fields` fills it as today.

## (b) Live readers
Searched `src`, `tools`, `data`, `config`, `frontend/src` and `registries` for `reserved_detour_depth`, `married_tick`, `last_outcome`, `place_attachment`, `HabitMemory`, `visited_regions`, `known_resource_sites`, `home_base`, the three histories, `betrayal_records`, `private_trust`, `known_partners`, `hypotheses` and `candidate_zones`. **The plan misses no reader of a real value.** No constructor call in `src` or `tools` passes these classes' fields by position on one line; mypy covers the rest.

## (c) Needed later?
Nothing. Familiarity, sworn enemies, defeat counts, bonds, known places and turning points stay. The planned ambitions have their own record in `StrategicComponent`.

## (d) Fewer runs
Four instead of five: 1 (steps 1, 2); 2 (steps 3 to 5); 3 (steps 6, 7: both edit `canonical_strata.py`, `builder.py` and `canonical_reference.py`); 4 (steps 8, 9). Keep one commit per step. If run 3 nears 90 minutes, stop after the commit of step 6. Do not fold runs 1 and 2: the new reader should be checked before more cuts rest on it.
