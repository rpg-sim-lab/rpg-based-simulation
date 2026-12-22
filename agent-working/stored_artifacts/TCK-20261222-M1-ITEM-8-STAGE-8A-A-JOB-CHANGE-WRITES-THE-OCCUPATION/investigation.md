---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
artifact_type: investigation
tags: []
---

# Investigation

Field list accepted by rpg-planner-ubuntu 2026-12-22. Read at eb066f923 (8b head 4ae02ff06 merged into this branch). Reading and grep only; nothing was run.

## Where an IdentityUpdate field must be listed
By hand:
- `src/core/updates.py`: the field (last), `is_noop` (a missing line drops the update before the patch), `merge` (later write wins).
- `src/engine/patches.py`, `IdentityPatch.apply`: the local, the read, and the final `replace(...)`.
Generic, no line needed, round-trip test only:
- Replay: `replay_sink._clean_for_json` walks `dataclasses.fields`; `replay_manager` uses `asdict`.
- Worker: `WorkerResult.update` carries the `EntityUpdate` object; `worker_manager.py:93` uses a process pool, so its wire form is a pickle. No field-by-field codec was found in `src/`.
- Checkpoint: it pickles the state, not updates. `IdentityComponent.occupation` already has its `FieldRule` (`checkpoint_fields.py`), canonical dict line (`state.py:647`), readonly copy (`state.py:979`) and apply copy (`apply.py:725`).
Not needed: `stats_dirty` in `apply.py` (occupation feeds no derived stat).
Optional: `tools/rpg_measure/replay_reader.py:273` prints role/class changes.

## The path of a job change today
`OccupationChangeGoalScorer` puts an int in `metadata["dest_role"]`; `intelligence.py:1457-1463` stores objective target `role_<int>`; `adventure/resolver.py:80` makes the intent; `action_intent.py:283-305` writes `role_set`. Coming of age: `choose_archetype` returns an int; `lifecycle.py:298` writes `role_set`.

## Blocking question
Destinations are only SHOPKEEPER, WORKER and GUARD. In `data/content/social/roles.yaml` each has several content roles:

| legacy role | content roles |
|---|---|
| SHOPKEEPER | shopkeeper, merchant |
| WORKER | worker, blacksmith, miner |
| GUARD | guard, scout, ranger, guardian |

So a content id cannot be derived from `role_<int>`. The spec, the accepted-v2 rule text and the ticket name no choice. Options:
- A (recommended): declare it in content. A new optional boolean on `RoleDefinition` marks the role a job change or coming of age leads to; a load check allows at most one per legacy role. Both write sites look it up in the warmed catalog, as `guild_affinity_of` does. Choosers and the intent shape do not change.
- B: the choosers pick content ids and the intent carries the id. Changes `intelligence.py`, the stored objective target and both choosers.
- C: the first role listed in the catalog. No schema change, but file order becomes a hidden rule.

Status 2026-12-22: a semantics ruling, sent by rpg-planner-ubuntu to rpg-planner (u24). Until it arrives only plan step 1 is allowed.

## The id chosen changes behaviour
`PartyCompositionScorer.infer_party_role` (`party_composition.py:51-68`) reads the label:
- guard gives TANK; worker and merchant give SUPPORT; shopkeeper is not listed, so it falls to the personality fallback.
- a citizen (SUPPORT today) or a newborn (no label, fallback today) can therefore change party role when it changes job.
- the accepted text calls this reader dead because it assumed a kind was compared; it now reads `occupation_of`, so it is live.
`SPAWN_CADENCE_EXCLUDED_OCCUPATIONS` (reporting) excludes None, so a grown newborn with a label may start to count; not traced yet.
`guild_affinity` is declared only by hero, mage, hunter and shaman, so none of the three destinations is drawn to a guild. A hero-type body cannot take this path (the scorer needs role CITIZEN).

## Guard test
`tests/architecture/test_role_set_identity_patch_only_guard.py` pins the two `role_set` producers by regex; both call shapes must keep matching. The path is routed to testing-planner, so this ticket does not edit it.

## Answers and later findings (2026-12-22)
- The blocking question is answered: option A. See the ticket.
- `SPAWN_CADENCE_EXCLUDED_OCCUPATIONS` is not affected: both readers look only at `update.entities_add`, and a job change or coming of age adds no body.
