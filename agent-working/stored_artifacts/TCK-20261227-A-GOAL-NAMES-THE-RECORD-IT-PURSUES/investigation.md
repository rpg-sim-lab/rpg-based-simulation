---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES
artifact_type: investigation
tags: [cognition]
date: 2026-12-27
---

# Investigation: a goal names the record it pursues

Read at commit a702cf33b (main 99015241e plus quests PR 2). Files read only; nothing was run. "Inferred" marks what was not read directly.

**Note written at close:** main later ended the rejection backoff with `REJECTED_OUT` (divergence 2.307), so no `INTENTS_REJECTED` value was added. Only the blocker stamp was missing at that end; the text below about that reason is as read at a702cf33b. Short names: `route` = `src/ai/goals/live_record_route.py`, `intel` = `src/systems/strategic_systems/intelligence.py`, `core` = `src/core/strategic.py`.

## How a record is named today: four half-answers
| Piece | Where | What it says | Fate |
|---|---|---|---|
| `identity_target` | `core:521` (None), `src/core/models/quests.py:61` (the quest id) | a record may be its own target | replaced by the boolean `named_only` |
| `_named_or_kind_record` | `route:251` | compares `target_id` with `identity_target`, else looks by kind | replaced by a lookup on `project_id` |
| `walk_at`, `_walking` | `route:221`, `:230` | such a record's walk moves to the bid's place | kept; runs when the bid carries a `project_id` |
| `runs_own_clock` | `core:516`, `quests.py:56` | the 200-tick suspension limit does not apply | kept unchanged; it answers another question |

## Callers
| Function | Callers | Change |
|---|---|---|
| `same_kind_record` (`core:554`) | `route:205` (`needs_a_new_place`), `route:256`, `curiosity_scorer.py:72` | skips `named_only` records; the first two go through the new lookup; curiosity needs no edit |
| `project_target_matches` (`core:570`) | `route:283`, `goal_end.py:82` | loses its identity branch (`:573-574`) and compares targets only |
| `route_live_record` (`route:245`) | `intel:1316` | signature unchanged |
| `resume_project` (`intel:830`) | `:1062` (detour), `:1316` (passed to the route) | unchanged; the detour passes another id |
| `live_current_score` (`core:699`) | `intel:1007`, and `:1439` through `with_live_current_score` | must follow the name too: it takes the first score of the kind (`core:711`), so a body with two quests gives the current one the other quest's score |

The `project_id` survives the passes between scorer and route: both rebuild steps use `replace` (`intel:49`, `src/ai/score_modifiers.py:55`). `party.py:75` builds a fresh score for the party's goal, which names nothing. Scorer and route read the same entity (`intel:1244`, `:1316`).

## The detour
- It is made only while the current project is ACTIVE (`intel:1213-1233`), with `created_tick=current_tick`. The switch it goes through suspends the current project in the same pass with `suspend_record(current, current_tick)` (`intel:820`).
- So **the interrupted project is the one whose `suspended_since` equals the detour's `created_tick`**. No new field is needed. The other callers of `suspend_record` (a present threat, `src/engine/tactical.py:110`; near death, `events.py:108`) also suspend the project that is current on that tick, so two suspended projects do not share a tick (inferred).
- The return (`intel:1037-1072`) takes the first SUSPENDED project in storage order (`:1060`). With no current project it takes the first COMPLETED detour ever stored (`:1045`), so an old detour can bring back a project it never interrupted.
- A save from before the suspension clock holds None there (`checkpoint_fields.py:214`); such a project is not resumed by a detour.

## Ends without a typed reason
| Place | Today | Name |
|---|---|---|
| `intel:1094`, too many rejected acts in a row (**20**, `_MAX_CONSECUTIVE_REJECTIONS`; the ticket says five) | ABANDONED, no reason, no tick | new `INTENTS_REJECTED` |
| `intel:1203`, the shop is gone or closed | the same | existing `PLACE_GONE` |

- **Nothing in src makes a "shopping" project** (the only mention is the test at `intel:1196`), so the second end is reached by tests only.
- **More untyped ABANDONED ends stay:** `entity_target_objective.py:60, 64, 104, 155` and `src/ai/goals/report_answer.py:19`. `process_project_outcome` (`intel:885`) writes one too, but has no caller in src. The review's statement that an untyped ABANDONED means one of these two ends, or a trim, is wrong.
- **A blocker rule applies.** Every site that can end a `resolve_blocker` project with a typed reason stamps the blocker's `last_project_end_tick` in the same update (`core:349`, divergence 2.214, `tests/unit/strategic/test_project_end_sites.py`). The rejection end can end such a project, so it must stamp.

Readers of the reason:
| Reader | Effect of the new names |
|---|---|
| `core` canonical entries (`:504`) | `ended_by` and `ended_tick` appear on those records, so the state hash changes from the first such end |
| `cognition_export.py:73` | shows the reason |
| `errand.py:33, 78` (resting places) | `INTENTS_REJECTED` is not a resting end, so nothing changes; `PLACE_GONE` is, but a shopping record has no errand act |
| `own_land.py:77`, `lodging.py`, `blocker_lifecycle.py:191` | read ARRIVED, or current projects only; no change |
| `goal_end.py:24`, `work_queue.py:114`, the observability shapers | read the status only; no change |

## CommittedIntention
- `CommittedIntention(` occurs in src only at its class (`core:799`). The one writer of an update (`intel:1448`) rewrites an entry that already exists. So nothing makes one.
- Reader to remove: `intel:88-92`, `:144-152`, `:1246-1276`, `:1442-1448`, `:1464`.
- Storage that stays, so the hash keeps its empty entry: `patches.py:564-612`, `capacity_enforcement.py:128-161`, `canonical_strata.py:50`, `replay/fingerprint.py:253`, `entity_inspector.py:98`, `update_models/strategic.py`, `builder.py`.
- The trace row field `from_committed_intention` (`goal_choice_trace.py:47`) is part of a written format with a version. It stays and is always false; `docs/observability/goal_choice_trace_contract.md` says so.

## The `goal_queue` bonus
- `scoring.py:300-306` needs `progression_plan`. The only src caller, `src/domains/adventure/service.py:93`, does not pass one, so the term is always 0.0 and removing it changes no score.
- The campaign code (`progression_plan.py`, `plan_revision.py`, `orchestrator.py`, `state.py`) writes and reads the queue itself and stays.

## Guards that react
- `evaluate_project_switch` is pinned by a source hash (`test_committed_intention_arbiter_byte_identical_guard.py`): do not touch it.
- `tuning_literal_allowlist.yaml:367` names the removed constant: delete that row. The baseline file is frozen by its sha256.
- `test_detour_completion_and_resumption` stages a suspended project without its suspension tick, a state the code never writes.
- Ledger rows PROG-112 and the committed-intention row (`strategic_cognition.yaml:3733-3795`) name tests that go away.
- No dataclass field is added to a stored record, so the checkpoint needs no `FieldRule`; its schema lists field names only (`checkpoint_schema.py:59`).
