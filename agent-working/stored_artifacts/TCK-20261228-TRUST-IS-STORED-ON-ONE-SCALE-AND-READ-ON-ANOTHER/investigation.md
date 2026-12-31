---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER
artifact_type: investigation
date: 2026-12-29
tags: [social, cooperation]
---

# Investigation

Read from source on branch `rpg-planner-after-the-plan` at b3dd0233d6. Nothing was run. Line numbers move when the tickets ahead of this one land: find the code by its symbol.

"Stored scale" is -1 to 1 with a stranger at 0. "Share" is 0 to 1, `(stored + 1) / 2`, with a stranger at 0.5.

## 1. Writers

| Writer | What it writes | Scale | Reached under default flags |
|---|---|---|---|
| `src/systems/social_systems/relationships.py:40-42` `RelationshipService.process_update` | start at 0.0, add the delta, clamp to -1..1. The authoritative writer. | stored | yes |
| `src/domains/campaigns/social_memory.py:515-532` `SocialMemoryImporter.apply` | last episode's decayed score added to the present value. **Not clamped.** Written by `dc_replace`, not by `process_update`. | stored | only a campaign with several episodes |
| `src/core/builder.py:541,562` `V2EntityBuilder.social(trust_history=...)` | the given dict, as it is | the caller's | no src caller passes it; tests only |
| `relationships.py:148` `prune_low_salience` | drops entries, changes no value | stored | no src caller found |

Producers of the delta (all go through `process_update`):

| Producer | Delta | Reached |
|---|---|---|
| `src/domains/cooperation/phase.py` through `CooperationLearningService.learn(... "abandoned")` (`services.py:528-560`) | -0.25 trust and +0.3 grudge toward the leader, repeated each tick until the group dissolves (S2) | yes |
| `appraisal.py` `process_betrayal`, from `src/engine/domain/combat_actions.py:95` (a blow between members of one group, salience 0.8) | -0.62 trust, bond sentiment -1.24 (clamped to -1.0) | yes |
| `learn(...)` "success" +0.08, "rescue" +0.22, "betrayal" -0.75 | as named | not wired |
| `appraisal.py` `recalibrate_trust`, only from `intelligence.py` `process_outcome` | up or down | `process_outcome` has no src caller |

`src/core/update_models/social.py:87-89` adds two deltas, `new_trust.get(k, 0.0) + v`. That 0.0 is "no change", not a stranger's trust. It is no reader.

## 2. Readers that decide something

"Before" and "after" give the result for a **stored** -1 / 0 / 0.1 / 1, with no bond and no grudge. A body with no entry read 0.5 before, and reads 0.5 after: nothing changes for a stranger. After the change the inputs are 0 / 0.5 / 0.55 / 1.

| Reader | Scale assumed, stranger | Threshold and decision | Reached under default flags | Before | After |
|---|---|---|---|---|---|
| `src/ai/goals/agreed_task.py:21-26` `_trust_in` (bond first) | share, 0.5 | bid for the walk to a told place: 25 + 15 x trust (`ask_settings.yaml`) | yes | 10 / 25 / 26.5 / 40 | 25 / 32.5 / 33.25 / 40 |
| `src/ai/goals/social_contract_scorer.py:97-102` (bond first) | share, 0.5 | adds trust to the score of an active LOAN | no: `create_loan_contract` has no src caller | adds -1 / 0 / 0.1 / 1 | adds 0 / 0.5 / 0.55 / 1 |
| `src/domains/cooperation/evaluators.py:138-153` (the larger of trust and **raw** bond sentiment, then minus grudge) | share, 0.5 | weight 0.35 in the fit; below 0.3 adds risk; `services.py` `_best_partner_report` refuses below 0.2 | yes (`ENABLE_SOCIAL_COOPERATION` is ON) | refused / refused / refused / best | refused / as a stranger / slightly better / best |
| `src/domains/cooperation/providers.py:80-82` and `:146-147` | share, 0.5 | above 0.7 keeps a body beyond the 15-tile radius; weight 0.4 in the order | yes | far body dropped / dropped / dropped / kept | same four; weight in the order rises to the share |
| `services.py:428` `PartyObjectiveAlignmentService` | share, 0.5 | below 0.35 the member drifts | no src caller | drifts / drifts / drifts / follows | drifts / follows / follows / follows |
| `services.py:494` `PartyCohesionService` | share, 0.5 | below 0.2 the member abandons and the group ends | yes, `phase.py` | leaves / leaves / leaves / stays | leaves / stays / stays / stays |
| `src/systems/social_systems/appraisal.py:53` `appraise_contract` (bond first) | share, 0.5 | public x 0.7 + history x 0.3 + clan. Below 0.2 total distrust; below 0.4 with a past betrayal refused; team-up needs 0.6 | called from the core actions and from `paid_information.py`; both phases run, but whether any default world proposes such an action was not traced | with a neutral public name: 0.05 refused / 0.35 / 0.38 / 0.65 | 0.35 / 0.5 / 0.515 / 0.65 |
| `appraisal.py:526` `calculate_recruitment_cost` (bond first) | share, 0.5 | price x (1.5 - trust), floor 50 | no src caller | 250 / 150 / 140 / 50 | 150 / 100 / about 95 / 50 |
| `src/systems/world_systems/groups.py:257-260` (bond first) | share, 0.5 | from 0.3 the member takes over the leader's objective | yes | no / no / no / yes | no / yes / yes / yes |
| `src/engine/tactical.py:266-275` `target_score` (bond first) | share, 0.5 | from 0.2 the member prefers the leader's target, factor 1 - trust | yes | ignores / ignores / ignores / 0.0 | ignores / 0.5 / 0.45 / 0.0 |
| `src/core/grief_triggers.py:34` | **stored, 0.0** | from 0.30 it grieves, strength trust x 0.8 | yes, but no value gets there today (S1) | no / no / no / 0.8 | unchanged |
| `src/domains/campaigns/orchestrator.py:347` (the exported record) | **stored, 0.0** | the same 0.30 and x 0.8 | campaigns only | no / no / no / 0.8 | unchanged |
| `src/systems/social_systems/party_composition.py:127` (bond first) | **stored, 0.0** | mean over the candidates x 0.15, added to the party score | no: only adventure routing calls it, and `ENABLE_ADVENTURE_ROUTING` is OFF | -0.15 / 0 / +0.015 / +0.15 for one candidate | unchanged |

### Rulings for the readers that take 0.0
- **Grief (`grief_triggers.py`, and the same rule in `orchestrator.py`): stored scale, keep.** 0.30 asks for real liking above "no opinion". As a share a stranger would read 0.5, and everybody would grieve for everybody.
- **`party_composition.py`: stored scale, keep.** Its docstring names -1..1, and the term is centred: liking adds, dislike subtracts, a stranger does nothing. As a share a stranger would add a bonus.

Both still go through the shared module, so their 0.0 is no longer their own.

## 3. Places that copy or show the number (no decision, or no stranger value)

| Place | What it does | Change |
|---|---|---|
| `social_memory.py:453` exporter | copies the dict into `relationship_scores` | none |
| `social_memory.py:396` decay | walks the record | none |
| `src/domains/campaigns/plan_revision.py:164` | walks `relationship_scores`, `score > 0` and that body dead | none: stored scale, no default |
| `src/systems/social_systems/consequence_events.py:158` | walks `relationship_scores`, `score >= 0.5` (`OLD_DEBT_SCORE_THRESHOLD`) | none: stored scale, no default |
| `src/observability/extraction/social.py:65-90`, `src/observability/shapers/social.py:111-133` | event `social_memory_created`; asks "known before?", the shaper also adds a delta to `prior or 0.0` | reads through the module, same output |
| `src/core/canonical_strata.py:74` | state hash | none |
| `src/api/presenters/state_presenter.py:246`, `frontend/src/types/api.ts`, `InspectPanel.tsx` `BondStat` | shows the stored value; the bar already runs from -1 to 1 | none |
| `tools/gate_checks/architecture_reviewer_static.py:91` | names the field only | none |

## 4. Other numbers called trust (do not share this one, not touched)
`SourceTrustEntry.trust` (trust in an information source, 0..1), the `trust` words of the faction catalog, `FactionSentiment`, `clan_reputation`, `public_reputation` (0..2), `private_trust` in `src/core/cognition.py`, `TrustBoundaryPhase`. There is no group or faction trust that reads or writes `trust_history`.

Two rules read bond sentiment alone and never trust: `src/systems/lifecycle_systems/lifecycle.py:200` and `world/mate_gate.py`. They have no stranger default for trust and stay as they are.

## 5. Values that come from data
- No data file and no src seed writes `trust_history` (searched `src` and `data`). Bodies start with an empty record, and so do group members.
- Parents and children start with a **bond** (`builder.py:680-733`, `:943-975`): sentiment 0.8, on -1..1. This is the stored scale, so nothing has to be converted in data.
- `relationships:` in `data/content/world_modules/*.yaml` looks like faction words. Those files were not opened one by one; no code found puts them into `trust_history`.

## 6. What a player would see
Only negative values exist today, so the visible change is that a wronged body stops overreacting to the first cut. After **one** abandonment (stored -0.25, share 0.375):
- The band no longer falls apart from that cut alone. Trust must fall below -0.6 (three cuts) before the member leaves for that reason. S2 still repeats the cut each tick, so a band whose leader is lost still ends.
- The member takes over the leader's objective and leans toward the leader's target again. Before, it ignored both.
- Its bid to walk for that leader is 30.6, just under a stranger's 32.5. Before, it was 21.25.
- It still does not **ask** that leader for help: the grudge takes 0.3 off, 0.375 - 0.3 = 0.075, below 0.2.
- An offer from a body trusted at the very bottom (-1, no bond, neutral public name) is no longer turned down as total distrust: 0.35 instead of 0.05. The documented formula always meant this, because history is worth 0.3 of the score at most. Such an offer can now pass for the kinds that only need the first gate (teaching, marriage, clan, paid information). S2 makes -1 reachable without a betrayal: repeated abandonment cuts trust and writes no bond, so that leader's offer can pass the first gate. A team-up with it still fails.

After a **betrayal** the readers that ask the bond first do not change, because the bond stands at -1.0. The trust-only readers see 0.19, still under 0.2: the victim leaves the band and does not ask the betrayer.

When something raises trust later, the first good deed counts as a gain. Before, it counted as a loss.

Thresholds are not retuned. On the stored scale they now mean: below 0.2 is below -0.6; 0.3 is -0.4; 0.35 is -0.3; 0.4 is -0.2; above 0.7 is above 0.4.

## 7. Constraints
- Import contracts (`codebase/structure/importlinter.toml`): `src/core` is the lowest layer beside config, logging and platform, and may be imported by every reader above; it may import none of them. A pure module there needs no contract change. A home in `src/systems` would not work: `src/core/grief_triggers.py` and `src/domains` could not import it.
- `tests/architecture/test_no_new_tuning_literals_in_decision_paths.py` holds a row per (file, symbol, number). Every threshold must stay in its present file and function. The scan includes `src/core` and flags an upper-case number constant at module level; it does not look at numbers in arithmetic or call arguments.
- `tests/architecture/test_social_write_paths.py` guards reputation writes only; it does not name trust.
- `docs/plans/systemic_world/memory_foundation_design.md`: one door in and one door out per store. `TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS` replaces the record, so functions that take the **holder** survive it and functions that take the dict do not. The deciding readers therefore stay; the writers, the campaign record, the state hash, the presenter and `prune_low_salience` change with the card.

## 8. Risks
- Many tests pin a stored value that was meant as 0..1 (list in `test_plan.md`).
- `evaluators.py` mixes trust with raw bond sentiment. Converting trust alone would keep two scales in one line (decided in `plan.md`: both are converted).
- Behaviour changes under default flags wherever a band abandons its leader, so state hashes and simulation-quality anchors can move.
