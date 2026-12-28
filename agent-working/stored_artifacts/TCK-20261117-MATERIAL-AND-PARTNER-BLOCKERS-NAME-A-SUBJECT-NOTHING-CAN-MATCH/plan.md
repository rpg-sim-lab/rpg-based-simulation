---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: open
artifact_type: plan
date: 2026-12-25
tags: []
---

# Plan: partner and material (version 4, final: design-fit FIT in design_fit_review.md, the rpg-planner and rpg-designer rulings of 2026-12-25)

No code until scored brain PR 2 merges. The count comes first and may change the order. Design-fit review before code (rpg-planner-ubuntu).

## Partner (full detail)
Behaviour: finding no partner stores nothing; the other goals decide what the body does; it asks again on meeting somebody not yet asked, or the same person after one day.

Three commits. views/readiness.py is not one of them.

### Commit 1: no partner blocker, ask memory
Functions changed in cooperation/services.py (the help plan builds on these):
- `CooperationIntentBridge.map_decision`: DEFER_NO_PARTNER writes no blocker and no `cooperation_blocker` property; the offer branch writes the ask memory in the same `StrategicUpdate` as the offer, and only when an offer is created.
- `CooperationDecisionService.select_for_own_needs`: a live own offer is "waiting" (no offer, trace reason), never DEFER; the retry cooldown read goes.

Candidate filter: one, in `PartnerCandidateProvider.get_candidates`, applied BEFORE the cap of five, so a sixth body in range is considered once the five are asked. The help plan's live-record check (reverse direction) and the understanding filter of TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER go into this same filter. Order with the help plan: the place is decided before a partner is chosen.

Record (design-fit trigger): `StrategicComponent.ask_again_at: Dict[str, int]`, key `"<ContractKind value>:<target id>"`, value the tick the body may be asked again. Only RECRUITMENT is written now; a later kind of ask adds a key.
- Home: last field of `StrategicComponent`, with a `FIELD_RULES` row that fills `{}`.
- One writer: `map_decision`. Typed update: add and remove fields on `StrategicUpdate`, in `merge` and `is_noop`, with its own small merge in the strategic patch.
- Expiry: readers compare ticks; the writer drops expired entries whenever it writes; a full map never blocks an ask, the oldest entry goes. No death or gone-body cleanup: a dead body's entries do nothing, an entry about a gone body expires within the day.
- Bound: a safety cap, well above the measured maximum of different bodies asked in a day; a drop is counted and visible (the `GiveUpDropCounts` pattern). Cap and wait are data; the wait is in days times `TICKS_PER_DAY`.
- Seen by: canonical dict and replay fingerprint (only while non-empty), state presenter, inspector.
- Not users: recruitment fatigue (TCK-20261109-RECRUITMENT-FATIGUE-HAS-NO-RECENT-WINDOW, a window on the asked body), births, skill cooldowns.
- Why no existing record: reproduction cooldowns mean the birth interval; identity cooldowns are skill keys and outside the canonical dict; `cognition.subjective.time.cooldowns` has side effects through the urgency service; `social.last_offer_tick` sits on the asked body, one per body; the social bond's tick has a wider meaning.

Replaces `cooperation_offer_retry`: its writer in `reap_expired_offers`, its reader, `COOPERATION_OFFER_COOLDOWN_TICKS` and that constant's rows in the tuning-literal allowlist and baseline (tests/architecture, routed to testing-planner). An old checkpoint's entry becomes unread.

### Commit 2: no town-centre walk
`ResolveBlockerScorer` loses the fallback for ALL blocker kinds and takes the first blocker that has a place; none: utility 0. A full bag is drawn to town by `TOWN_RETURN` (utility rises with bag fill, bag ratio x 40 plus hunger and sleep debt; no half-full threshold; 0 for a body with no use for the town or one it is held against).

### Commit 3: one live agreement per task (rpg-planner; rpg-designer agrees)
A live agreement for a task stops further asking for that task; asking starts again when it ends (done, given up, death, run out). Per task, not per body: a different task may ask. Helpers per task is data, value 1.
- Task key (settled with rpg-implementer-ubuntu; the contract holds no task today): a typed record, not `terms`. Frozen `ContractTask(kind: str, target: str)`: the asker's active `ObjectiveKind` value and that objective's target, "" if none. Appended last as `ContractState.task: Optional[ContractTask] = None`, with its serialiser, canonical strata, fingerprint and `FIELD_RULES` rows. Tasks are compared by an explicit key (kind, target), never by record equality, so a later field cannot change what counts as the same task; it survives a project being re-made. `task` is left out of the canonical dict and the replay fingerprint while None. No task (the objective record is not found): no offer; a contract without a task (old checkpoint) matches nothing. The generic goal branch can give a node and a building the same bare id, so the docstring says one ask may be missed while that agreement lives. The help plan later appends `place`, never part of the key.
- `create_recruitment_contract` sets it; `select_for_own_needs` counts the asker's OFFERED and ACTIVE recruitment contracts with an equal task and a living helper; at the limit: no offer.
- Done or given up: the current task's key no longer matches. Run out: the contract leaves ACTIVE. Death: a dead helper is not counted (the help plan's CANCELLED lands later).
- The existing one-pending-offer gate is unchanged.

Readiness (views/readiness.py) is NOT changed: it has no caller in src. It is named in the ticket as unused code.

### Same PR
Correct the reader sentence in docs/simulation/domains/cooperation_contract.md; mechanics 04 for the changed rules.

Old checkpoints: the old partner blockers are left, with no drop on load. After commit 2 they make no goal; they still show as open in the inspector and keep the two fast paths in intelligence.py skipped. Said in the PR.

Revert: revert the PR; the field is omitted while empty.

### Seams
| Added or changed, called from outside its module | Signature |
|---|---|
| `StrategicUpdate` new fields | `ask_again_at_add: Dict[str, int]`, `ask_again_at_remove: tuple[str, ...]` |
| candidate filter | inside `PartnerCandidateProvider.get_candidates(entity, state, help_needs, budget, index) -> Tuple[PartnerCandidate, ...]`; signature unchanged |
| ask key | `src/core/ask_memory.py`: `ask_key(kind: ContractKind, target_id: int) -> str` |
| task key | `src/core/ask_memory.py`: `task_key(task: ContractTask) -> tuple[str, str]`; both plans compare tasks only through it |
| settings reader | `src/content/ask_settings.py` (data/content/strategy/ask_settings.yaml): `ask_settings(catalog: Optional[Any] = None) -> AskSettings` (wait_days, max_entries, helpers_per_task) |
| task key on the offer | `create_recruitment_contract(..., task: Optional[ContractTask] = None)` |
| new record | `ContractTask(kind: str, target: str)`; `ContractState.task: Optional[ContractTask]` |
| drop count | `src/core/ask_memory.py`: `AskDropCounts.note() -> None`, `.dropped() -> int`, `.reset() -> None` |
| presenter and inspector | a new read-only field `ask_again_at`; no new function |

The count also watches whether a fight against several opponents gathers one helper per opponent (a new opponent is a new task).

Checks when coded: the new files in src need tests/unit/tools (mechanism pins); the new data file needs tests/visual_assets and tests/api.

## Need
No change to the need levels and no need PR (rpg-designer, on the count of 2026-12-25). Two PRs: partner, then material. The partner PR's branch carries the follow-up ticket TCK-20261225-THE-LONG-ASKERS-NEED-IS-COMPARED-WITH-A-THREAT-IN-VIEW-OR-LOW-HEALTH (starts after that PR). No rerun for asks per body.

## PR body
Do not name the partner blocker as the cause of the share of "remove an obstacle" wins: in sandbox_world only 2 bodies wrote one and it still won 17 to 21 %. Congestion as the cause is a guess. The trace holds the winning blocker id, so give the share per blocker kind before and after.

## Material
- `infer_blockers`: no `blocker_node_<id>` with subject `resource`; out_of_stock and liquidity become failed errands to that shop.
- Its own step: a failed harvest. `GiveUpRecord` is anchored to a tile that could not be reached and written by movement, so a failed harvest is a different cause and gets its own design.
- A blocker only when the item is known and the current task needs it, one per item.
- Own commit: blacksmith.py assigns the crafting blockers as the entity's whole strategic update; merge instead. Row: a blocker staged earlier in the same tick survives. Named in that PR body; no separate ticket.
- Own commit (clean-up): the near-death branch in `HelpNeedEvaluator.evaluate` is never true; remove it. No behaviour change in a live run. Left named in the ticket if it does not fit.
- Own commit: the congestion blocker (rpg-designer's rule). It ends as soon as the body has made a free step or no longer wants to go that way; it never sends the body anywhere. If it grows beyond the blocker files, stop and tell rpg-planner-ubuntu: then it is its own PR.
  - "A free step", from recorded fields: `navigation.last_moved_tick > blocker.last_seen_tick` and `wait_count == 0` and `oscillation_count == 0` (a normal step, a swap and a way-round step reset both counts; a blocked step and a step back onto the last tile do not).
  - "No longer wants to go": `navigation.target is None`. The blocker stores no direction. A body that turns to another target and moves makes a free step; one that is blocked again is filed again.
  - `infer_blockers` files it only while `navigation.target` is set, so a stale count on a body that wants nothing does not file it again.
  - `quiet_spell_update` applies the rule (a private helper in `blocker_lifecycle`); `quiet_blockers` no longer lists the congestion id and keeps the 200-tick spell for service refusals. It ends at the body's next strategic pass, not in the tick of the step.
  - A live (ACTIVE or SUSPENDED) resolve_blocker project naming it (an old save, or started before commit 2): today the blocker is never removed under one. Now the blocker goes and the same update ends the project (`end_record`, COMPLETED, `BLOCKER_CLEARED`, clearing the current project and objective if it is the current one). Never a project whose blocker is gone. If this needs a change outside the blocker files, stop and tell.
  - Removal reason: not `QUIET_SPELL`. New values `BlockerRemoval.FREE_STEP` and `BlockerRemoval.NO_WALK_TARGET`, so the record tells them apart; the only reader is the `blocker_removed` event payload (observability/extraction/strategy.py), which writes the string. `QUIET_SPELL` stays for service refusals.
  - Old save with no `last_seen_tick`: stamp it on first sight (as today) and compare only after the stamp.
  - A body that makes one free step and is blocked on the next tick may file a new blocker; it wins no choice and starts no errand (it names no place).
  - No new saved field and no new function another module calls, so no new design-fit review.
  - "No errand while it stands" comes from commit 2: the blocker names no place, so it gets no town fallback.
  - Changes divergence 2.214 for congestion (name it in the PR body) and the 200-tick expectations in tests/unit/strategic/test_blocker_lifecycle.py, test_service_refusal_blocker.py and tests/unit/observability/test_cognition_update_events.py where they use the congestion blocker.
- Owner of the blocker records: the strategic pass (`blocker_lifecycle`), unchanged.

## Reading behind the congestion commit (one moment per world, tick 1612, main e5ba1823e)
- Living holders: sandbox_world 17, crowded_frontier 19. All but 3 had the blocker inferred again within 200 ticks; 3 wait on a suppression or project end. 2 and 1 also had a live resolve_blocker project, but were inferred recently too.
- So the town walk or a live project is not what keeps it: `infer_blockers` sees the condition (`wait_count >= 5` or `oscillation_count >= 3`, blocker_lifecycle.py:97) again within every spell, and `quiet_blockers` (core/strategic.py:369-377) counts the 200 ticks from that last sight. Commit 2 alone does not cure it.
- Limit: one saved moment per world. The count table's "resolved 0" does not mean it stayed: a quiet-spell removal deletes the blocker. It was present in every tick to the end for 8 of 24 and 11 of 34.

## Note on scored brain PR 2 (from rpg-planner; re-read the code when it merges)
The fight decision is one comparison; a chosen foe in view is weighed as near; a COMBAT_RETREAT project starts only from a real flight, not from keeping away.

## Partner PR against PR 1394 (read at head e5c4f534a, not run)
Its targets are intact: no diff in cooperation, contracts, strategic state, state, updates, blocker lifecycle or `ResolveBlockerScorer`; no new ask, blocker or contract writer and no new strategic or contract field.

- Before and after shares are taken on a base that holds PR 1394: COMBAT_RETREAT is its flee bid, and engaging picks a worth-engaging foe.
- A fight in sight adds strategic passes, so pass and win counts are measured again, not reused.
- Tests that call `get_all_scores` or `evaluate_strategic_intent[_with_expiry]` use the added optional argument.
- The divergence row is numbered from 2.299 (2.295 to 2.298 are taken).
- Mechanics 04 is heavily rewritten there: find the sentences for commits 2 and 3 again before editing.
- Read the TCK-20261223 recruitment ticket's new case (a goblin recruits a hunting wolf) before the candidate filter.

Main moved, not PR 1394: the separate regroup-to-town is gone, so TOWN_RETURN carries the full bag; `quiet_blockers` moved within core/strategic.py; the `cognition_update_events` caller is in the strategy shaper.

Test list, added: test_cooperation_pipeline_phase.py, test_contract_offer_appraisal_and_expiry.py and the replay fixture chunk_0000.json (all hold `cooperation_offer_retry`).

"A full bag is drawn to town by TOWN_RETURN" (commit 2) holds when the material PR lands. The later sell goal takes the bag part out of TOWN_RETURN and rewrites that test row in its own PR.
