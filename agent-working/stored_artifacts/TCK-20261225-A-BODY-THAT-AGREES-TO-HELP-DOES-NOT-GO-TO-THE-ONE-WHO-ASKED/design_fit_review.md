---
status: active
layer: world
authority: P1
audience: agent
artifact_type: design_fit_review
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: open
date: 2026-12-25
tags: []
---

# Design-fit review (of plan 9ee007ecf)

```
DESIGN-FIT TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
Identity: agreement_id (the asker's RECRUITMENT ContractState id), on the helper's StrategicComponent
Lifecycle: created at acceptance; ends at until, on arrival without the asker, or on seeing it dead; WRITER OF THE REMOVALS NOT NAMED
Consumers: guild/paid work at a place: yes, once `need` is dropped; second: none found in the M1 epic scope. Plan's own list: guard at a post yes, escort no (its place is a moving body)
Coupling: `need` carries HelpNeed keys (combat_support_needed...); the only writer sits inside JOIN_PARTY
Accepted coupling: none
Seams: not listed in the plan
Principles: P1, P2 met in intent; P6 concern (`need`, writer); P7 half met (the 25-40 utility moves to data only in a possible PR B)
Verdict: NOT REVIEWABLE: no seam list. Planner: add each added function or seam called from outside its module, with its signature, and rerun.
Reason: the guide requires the seam list, and the project lifecycle below cannot work as written.
```

NOT REVIEWABLE is not a pass. If the seam list existed, my verdict today would be a narrow COUPLED. It becomes FIT once changes 1-9 are made. Nothing here needs the owner; changes 6 and 7 need a line from rpg-planner. Code was read on origin/main eb8ae68fd; no simulation or test was run. No ticket file with this id exists at 9ee007ecf or on origin/main, so I judged plan, investigation and test_plan only.

## Your five questions
1. **Record.** Agreement on the asker plus a told-task entry on the helper is the right shape.
   - A copy on both sides settles twice: `ContractLifecyclePhase.resolve_expirations` walks every body's contracts and applies the outcome to both parties.
   - An installed project skips goal choice (P1).
   - No existing record fits:
     - `LeadState`: evicted by `max_leads`, decays, no end tick, and vague leads lose their coordinate.
     - `DangerReport`: single writer, attacks only.
     - `AreaSearch`: documented as fixed things only.
   - `DangerReport` is the pattern to copy: typed, one writer phase, named end causes, a stable objective target. Drift cases are in changes 3, 5 and 6.
2. **Coupling.** Small and fixable: drop `need` and put the write behind a named seam.
3. **Hidden effects.** Changes 1, 2, 4 and 8. The rest:
   - GROUP_OBJECTIVE: written by `GroupSystem.update_groups`. I found no goal scorer reading `strategic.directives`, so it is inert here.
   - Worker packets: no problem found, if the upkeep runs in a pipeline phase.
4. **Knowledge the helper could not have.** Yes, in two places: changes 6 and 7.
5. **One PR.** Yes, with separate commits. See the last section.

## Required changes
1. **Do not put the typed body on the helper's project.** The plan says "keep the told tile with the body". That project dies at once:
   - `entity_target_outcome` (`src/systems/strategic_systems/entity_target_objective.py`) returns FAILED / ABANDONED when `target_entity_id` is over 10 tiles away or not perceived.
   - `StrategicWorkQueue.build` tier 3 then re-evaluates the body immediately, so the helper would propose, fail and re-propose.
   - `objective_outcome` tests the entity target before the contract, so the agreement's end would never be checked.
   - `pursue_objective` gives no step for DEFEAT_ENEMY or for an unperceived body.
   Fix: every helper objective is a walk to the told tile with no `target_entity_id`. Once there, its own engage scoring decides. This also removes most of the plan's "Keeping the objective kind" table. If no reader is left for the typed target, do not store it.

2. **Choose one project path; the plan names two that exclude each other.** Item 5 uses the generic branch of `evaluate_strategic_intent`, whose id is `proj_{kind}_{tick}`. The lifecycle section relies on a contract project id, which only the SOCIAL_CONTRACT branch builds.
   - The SOCIAL_CONTRACT branch is a poor choice: 50-tick lock, 2.9 score scale, and a `ProjectKind.COMBAT` record that `same_kind_record` (class-strict) never matches to its GoalKind.
   - Use the generic branch with its own GoalKind. Recognise the end from the objective, as `is_report_objective` / `report_outcome` do, not from the project id.
   - Leave `contract_objective_outcome` reading contracts: LOAN still needs it. Redirecting it to `agreed_tasks`, as written, would abandon every LOAN project.
   - Normal expiry must not look like failure. "Entry gone" maps to FAILED / ABANDONED today, while the agreement is FULFILLED. Name the terminal status for each end cause.

3. **Name one writer for updates and removals, and run it every tick.** The scorer cannot mutate state, and the strategic pass is budgeted, so an entry left to it can outlive `until`. `CooperationPhase` is behind ENABLE_SOCIAL_COOPERATION, so it cannot be the only remover. Use one always-on step and count ends by cause (as `DangerReportPhase` does). It must also clear entries on a dead or inactive helper; the table has no row for that.

4. **A changed place must reach a running project.** `route_live_record` continues a project whose target matches and keeps its old `target_position`. Only the cases in `_target_position_moves` are re-pointed. With a stable target id the helper keeps walking to the old tile, and test 9 "in sight" fails. Add this case to `retarget_search_objective`.
   - The target must not be a bare number: `_resolve_target_position` casts it to a node or building id. That rules out `str(asker_id)`.

5. **Add the missing lifecycle rows:**
   - The asker finished its objective, or its new one has no place, and the helper perceives it. This is probably the common case.
   - The helper arrives and does perceive the asker. Nothing ends the entry, so the scorer re-proposes the same tile until +100.
   - The helper arrives first and drops the task. The agreement stays ACTIVE, the pair gate (item 2) blocks a new request to that helper, and at +100 both get the FULFILLED reward (`resolve_contract_outcome`: sentiment +0.2, heroism +0.05). Fix it, or state it as an accepted limit.
   - A party is missing from `state.entities`: treat as dead.
   - A death and the expiry fall in the same pass: death is checked before FULFILLED.

6. **State how the task is told, and bound it.** `PartnerCandidateIndex.candidate_ids` admits any body with trust above 0.7 at any distance, and `accept_pending_offer` has no range check. A helper across the map would receive an exact tile, against KNOW-05 and the ruling that it acts on what it was told or perceives. Until now the far offer changed only the asker's record; this plan gives it an effect. Write the entry only where the asker can reach the helper: perceived, or heard under a declared range in data. The plan's own scenario uses 13 tiles, beyond the 10-tile perception radius, so it needs the hearing case.

7. **Say what "updated when it perceives the asker" means.** AGENCY-05: a motive is never read off a body by sight. The ruling stands if this is the asker telling again. Require the asker alive and awake, and use the same channel as change 6.
   - Rule on relayed tasks. `HelpNeedEvaluator` raises `combat_support_needed` for any body with a near-death turning point and a current objective, so a helper on a told task can ask others for that same task. A to B to C to A can renew itself with no original owner; the pair gate stops only direct pairs. Simplest rule: no offer from an objective that is itself an agreed task.

8. **Correct item 7 and measure it.** The method does fire only on the asker today: the one live producer stores the contract on the asker alone, and RECRUIT is never issued.
   - It is not "a bonus on its own objective". It adds a separate candidate with `kind` = the objective's kind and `target_id` = its target string, but no `target_pos`, at about 32.5 (self-trust 0.5).
   - If it wins, the generic branch opens a second project of kind `reach_location`, which can displace the asker's real project with one that has no place.
   - Removal is right, but it changes askers' choices. Add to the count: how often this candidate wins, before removal. It also affects the "asker still has an objective with a place" figure.

9. **Type the task and fix the save/load list.**
   - The plan does not say where the offer keeps kind and place. `ContractState.terms` is `Dict[str, Any]`, which the Durable State Rule excludes. Use one small typed value on both the offer and the helper's entry.
   - Add the accept tick to the entry. The plan orders by it but does not store it.
   - Drop `need`: nothing in the plan reads it on the helper.
   - Append the new fields last, with `FIELD_RULES` rows in `src/engine/checkpoint_fields.py`; without a row the schema check refuses older checkpoints. The plan lists the serialiser, strata and fingerprint but not this.
   - Cover the `StrategicUpdate` add/remove fields, their merge, `src/engine/patches.py`, and an inspection view.

10. **Items 4 and 8 need more than stated.**
    - Item 4: `SocialContractSystem._is_valid_transition` does not allow ACTIVE to CANCELLED, and an illegal transition returns an empty update silently. Add the transition and a test.
    - Item 8: `_formation_partner` rejects any grouped partner, so joining the asker's band is a new path. A `GroupRecord` is bound once to one contract and never rebound. State what keeps the joined helper in, and what happens when its own agreement ends before or after the band's binding contract.

11. **Add the seam list with signatures.** At least: the take-on function (called by `CooperationPhase`; it takes the agreement id, the other party and the task, and no help-need type), the upkeep phase function, the reader used by the scorer, the outcome predicate used by `objective_outcome`, and the band-join function.

## Optional notes
- Omit `agreed_tasks` from the canonical dict and fingerprint while empty (precedents: `area_searches`, `LeadState.canonical_dict`). Hashes then move only where a task is taken on or behaviour changes.
- Put the new scorer's utility numbers in data in PR A, not in a possible B (P7). They are being rewritten anyway.
- "CANCELLED at once" (test 4) means the next tick: the contracts phase runs before combat.
- "Trust unchanged on death": test it with a formed band too. `CooperationPhase` applies trust -0.25 and grudge +0.3 on LEADER_LOST. The groups phase normally dissolves the band in the death tick first, but I did not run it.
- Add one line on why leads, danger reports and area searches were not reused.
- `PartnerCandidateProvider` lowers availability by 0.3 for any body with contracts. A helper now holds none, so a busy helper looks free. Accept it, or count agreed tasks there.
- Recheck changes 1, 2 and 4 after scored brain PR 2 merges; it may move these functions.

## One PR
Yes. The offer's place, the helper's entry, the upkeep, the scorer and the removal of the old influence make one behaviour.
- Do not land item 1 alone. It stops healer and carry offers, and the bands they form, before anything replaces them.
- Items 2 and 4 are safe alone but gain little from it.
- Make the removal of `apply_leadership_influence` its own commit so its effect can be measured.
- Joining an existing band (item 8) is the one part that could split off, if its binding rule needs more design.

## Rerun (plan at 35984552d, partner plan at 4aef95ba2, source on origin/main c87e57cbf; read only, nothing run)

```
DESIGN-FIT TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
Identity: agreement_id on the helper's StrategicComponent.agreed_tasks; neutral
Lifecycle: created at acceptance; ends on arrival, at until, on being told it is over, or on learning of the death; AgreedTaskPhase clears it
Consumers: guild/paid work at a place no (refresh reads the asker's own objective); guard at a post no (same). Both yes after change 1. Neither has a planned ticket I could confirm
Coupling: the refresh policy inside the shared upkeep phase
Accepted coupling: none
Seams: told_place: its `needs` argument names the help use, and AgreedTaskPhase calls it; the other five are neutral
Principles: P1, P2, P7 met; P6 broken by told_place only
Verdict: COUPLED
Reason: one seam ties the upkeep to help needs; change 1 fixes it and makes this FIT.
```

**Earlier changes 1-11.** Met: 1, 3, 4, 5, 6, 8, 9, 10 and 11. Change 6 leaves the speech range open, as ruled. Change 10's band join is split off as PR B. Partly met: 2 (see change 3 below) and 7 (see change 1 below).

## Remaining required changes
1. **Give the upkeep one neutral read of the task, and define "finished".**
   - `AgreedTaskPhase` calls `told_place(state, asker, needs)`, so the shared lifecycle must compute help needs and assumes the task is the asker's own current objective. For paid work, an employer finishing an errand of its own would end the job.
   - `told_place` returns only a place, so the phase cannot tell "same task, new place" from "different task". By the partner plan's key, a different (kind, target) is a new task that may ask a new helper. If the old helper is re-pointed to it as well, that task has two helpers, against one live agreement per task.
   - Fix: the phase calls something like `task_as_told(state, asker, agreement: ContractState) -> Optional[ContractTask]`. Same key: update the place. None: the task is over. `told_place` with `needs` stays private to cooperation, for making the offer. No policy table is needed now.
   - State the case where the asker only pauses the task (it eats, and its project is SUSPENDED). I suggest that is not finished: the entry and the told place stay. Otherwise the helper drops the task while the ACTIVE agreement stops the asker from asking anyone else for it until +100.

2. **Compare tasks by key, not by record equality.** The partner plan counts contracts "with an equal task". Once `place` is appended to the frozen `ContractTask`, `==` includes it, so a moved place would look like a new task and allow a second helper. Use one key function returning (kind, target) in both PRs, best added in the partner PR. `ContractTask.place` also needs its own `FIELD_RULES` row, because checkpoints from between the two PRs hold a `ContractTask` without it.

3. **Make the end status derivable.** The table gives RESOLVED for most ends and ABANDONED when the asker is dead. `agreed_task_outcome(hero, state, project, objective)` runs after the phase has removed the entry, so the cause is gone; `report_outcome` avoids this by having a single result. Either use one status for every removed entry (simplest: RESOLVED / COMPLETED, with the cause in the phase's counters), or have the phase close the project in the update that removes the entry.

## Notes
- Take-on: say what happens when the helper can no longer be told at acceptance. The offer should stay OFFERED and lapse, never become ACTIVE without an entry.
- `can_be_told`: require the told body to be awake too. The plan requires it only of the asker; danger reports treat a sleeper as perceiving nothing.
- If the speech range is ruled out, the bound is perception (10 tiles), and scenario row 1 must start inside it.
- Name the module of `AgreedTaskPhase` and `can_be_told`. They need `perceives` from the engine layer, and `src/systems` may import the engine only through pinned exceptions.
- My earlier change 7 cited the near-death turning point as a cause of relayed requests. The partner plan reports that nothing writes it, so that example is weak; I did not recheck it. The relay ruling stands on its own.
- Recheck the generic branch and `_target_position_moves` after scored brain PR 2, as the plan already says.
- One PR for A with PR B split off is right.

## Rerun 2 (plan at c39400144, source on origin/main c87e57cbf; read only, nothing run)

```
DESIGN-FIT TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
Identity: agreement_id on the helper's StrategicComponent.agreed_tasks; neutral
Lifecycle: created at acceptance; ends on arrival, at until, on being told it is over, or on learning of the death; AgreedTaskPhase clears it
Consumers: guild/paid work at a place unchanged yes; guard at a post unchanged yes (no planned ticket confirmed for either)
Coupling: none
Accepted coupling: none
Seams: none (all neutral; told_place is private to cooperation)
Principles: P1, P2, P6, P7 met
Verdict: FIT
Reason: the upkeep reads the task through the agreement, and all three remaining changes are met.
```

- **My three changes:** met. **The two rulings** (sight only; no offer from an asker in a band): in the plan and in test rows 1, 8 and 15.
- **Keeping the told place (guide case):** right. The same key means the same task, nothing new was told, and arrival or `until` ends it. Add a test row for it.
- **Correct before code, no new review needed:**
  1. **Modules.** The plan says `src/domains` already imports `src/ai/goals`. It does not, and neither does `src/engine`; only `src/systems` and `src/observability` do. As placed, `AgreedTaskPhase` and `CooperationPhase` would add two new upward imports. Put `can_be_told` and `task_as_told` in `src/engine`, beside the phase. Keep the scorer and `agreed_task_outcome` in `src/ai/goals`, reading the engine, as `report_answer.py` does with `danger_reports.py`.
  2. **"Paused" against "another task".** While the asker eats, its current key also differs, so rows 13 and 14 can both match. Use one test: the task is paused while any live project of the asker (ACTIVE or SUSPENDED, `LIVE_PROJECT_STATUSES`) still holds the key, and over when none does. Row 13 then needs the old project ended, not only suspended.
- **Note:** sight reaches 10 tiles and a band forms under 10, so in row 1 the band will usually form at once. Assert the walk separately from the band.
