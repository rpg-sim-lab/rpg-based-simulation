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

# Plan: partner, need, material (version 2, after the design-fit reply in design_fit_review.md)

No code until scored brain PR 2 merges. The count comes first and may change the order. Design-fit review before code (rpg-planner-ubuntu).

## Partner (full detail)
Behaviour: finding no partner stores nothing; the other goals decide what the body does; it asks again on meeting somebody not yet asked, or the same person after one day.

Three commits.

### Commit 1: no partner blocker, ask memory
Functions changed in cooperation/services.py (the help plan builds on these):
- `CooperationIntentBridge.map_decision`: DEFER_NO_PARTNER writes no blocker and no `cooperation_blocker` property; the offer branch writes the ask memory in the same `StrategicUpdate` as the offer, and only when an offer is created.
- `CooperationDecisionService.select_for_own_needs`: a live own offer is "waiting" (no offer, trace reason), never DEFER; the retry cooldown read goes.

Candidate filter: one, in `PartnerCandidateProvider.get_candidates`, applied BEFORE the cap of five, so a sixth body in range is considered once the five are asked. The help plan's live-record check (reverse direction) and the understanding filter of TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER go into this same filter. Order with the help plan: the place is decided before a partner is chosen.

Record (design-fit trigger): `StrategicComponent.ask_again_at: Dict[str, int]`, key `"<ContractKind value>:<target id>"`, value the tick the body may be asked again. Only RECRUITMENT is written now; a later kind of ask adds a key.
- Home: last field of `StrategicComponent`, with a `FIELD_RULES` row that fills `{}`.
- One writer: `map_decision`. Typed update: add and remove fields on `StrategicUpdate`, in `merge` and `is_noop`, with its own small merge in the strategic patch.
- Expiry: readers compare ticks; the writer prunes past entries at its next write. No death or gone-body cleanup: a dead body's entries do nothing, an entry about a gone body expires within the day.
- Bound: a safety cap, well above the measured maximum of different bodies asked in a day; a drop is counted and visible (the `GiveUpDropCounts` pattern). Cap and wait are data; the wait is in days times `TICKS_PER_DAY`.
- Seen by: canonical dict and replay fingerprint (only while non-empty), state presenter, inspector.
- Not users: recruitment fatigue (TCK-20261109-RECRUITMENT-FATIGUE-HAS-NO-RECENT-WINDOW, a window on the asked body), births, skill cooldowns.
- Why no existing record: reproduction cooldowns mean the birth interval; identity cooldowns are skill keys and outside the canonical dict; `cognition.subjective.time.cooldowns` has side effects through the urgency service; `social.last_offer_tick` sits on the asked body, one per body; the social bond's tick has a wider meaning.

Replaces `cooperation_offer_retry`: its writer in `reap_expired_offers`, its reader, `COOPERATION_OFFER_COOLDOWN_TICKS` and that constant's rows in the tuning-literal allowlist and baseline (tests/architecture, routed to testing-planner). An old checkpoint's entry becomes unread.

Open (rpg-planner): does a live agreement for this need stop further asking? Without it one need could recruit everybody nearby. Answer: ______

### Commit 2: no town-centre walk
`ResolveBlockerScorer` loses the fallback for ALL blocker kinds and takes the first blocker that has a place; none: utility 0. A full bag is drawn to town by `TOWN_RETURN` (utility rises with bag fill, bag ratio x 40 plus hunger and sleep debt; no half-full threshold; 0 for a body with no use for the town or one it is held against).

### Commit 3: readiness counts open blockers only
views/readiness.py. It has no caller in src (a unit test only), so no live score moves.

### Same PR
Correct the reader sentence in docs/simulation/domains/cooperation_contract.md; mechanics 04 for the changed rules.

Old checkpoints: the old partner blockers are left, with no drop on load. After commit 2 they make no goal; they still show as open in the inspector and keep the two fast paths in intelligence.py skipped. Said in the PR.

Revert: revert the PR; the field is omitted while empty.

### Seams
| Added or changed, called from outside its module | Signature |
|---|---|
| `StrategicUpdate` new fields | `ask_again_at_add: Dict[str, int]`, `ask_again_at_remove: tuple[str, ...]` |
| candidate filter | inside `PartnerCandidateProvider.get_candidates(entity, state, help_needs, budget, index) -> Tuple[PartnerCandidate, ...]`; signature unchanged |
| ask key | `ask_key(kind: ContractKind, target_id: int) -> str` |
| settings reader | `ask_settings(catalog: Optional[Any] = None) -> AskSettings` (wait_days, max_entries) |
| drop count | `AskDropCounts.note() -> None`, `.dropped() -> int` |
| presenter and inspector | a new read-only field `ask_again_at`; no new function |

## Need
The source shows no writer for the near-death memory, so the ruled change may have no live effect. Wait for the count. If it stands: in `HelpNeedEvaluator.evaluate`, a near-death memory adds to a need already raised while the current aim is a fight or a hunt, never creates one; the 0.15 moves to data.

## Material
- `infer_blockers`: no `blocker_node_<id>` with subject `resource`; out_of_stock and liquidity become failed errands to that shop.
- Its own step: a failed harvest. `GiveUpRecord` is anchored to a tile that could not be reached and written by movement, so a failed harvest is a different cause and gets its own design.
- A blocker only when the item is known and the current task needs it, one per item.
- Own commit: blacksmith.py assigns the crafting blockers as the entity's whole strategic update; merge instead. Row: a blocker staged earlier in the same tick survives. Named in that PR body; no separate ticket.
- Owner of the blocker records: the strategic pass (`blocker_lifecycle`), unchanged.
