---
status: active
layer: ai
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
date: 2026-12-26
tags: [cognition, combat]
---

# Plan: town defence step B (closes the "winning defender" ticket too)

Status: v3, the own-side company PR approved by rpg-planner 2026-12-26. Two PRs: (1) own-side company, its own ticket `TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT`; (2) defender term, wait and renewal ("PR 3" below, this ticket). Design-fit on v1: COUPLED; v2 took its four points.

## Rulings (rpg-planner, 2026-12-26)
1. Companions are centred on the observer, radius 4, two or more. The companion test stays in ONE function (a designer ruling may change it).
2. Young bodies count exactly as in the other side's company term; no life stage is named in code.
3. Mixed-kind parties do not count.
4. A strike by the attacker that the holder sees or feels renews the holder's report. Checked by source (INSPECTED, not run): **today's code does not do this when the victim is the holder** (`danger_reports._learnt` returns None for the victim, so no held report moves). A seen strike on the same victim refreshes that victim's report; a strike on another body adds a separate report and renews no other. So PR 3 needs code, not only a test row: see PR 3 step 1.
5. Keep `cannot_win_factor` 0.5; disclose that a far guard may not come.
6. The old PR 1 (WAIT member and numbers) is folded into PR 3: no `HeldAction` value and no unused data row before it.
7. PR 3 goes after the help-values change, and not in the same daily run.

## Design
1. `judge_power` counts the observer's own companions: 2 or more within 4 tiles **of the observer** raise its band by one. Centre on the observer: a waiter stays more than 4 from the attacker, so centring there could never count.
2. A new scored proposal **WAIT** in `choose`, for a target the caller names that the body sees, cannot win against alone and has fewer than 2 companions for. The first caller is the report answer, which offers WAIT in place of its own carry-on. Flee, keep away, strike and eat compete with it unchanged.
3. The goal layer keeps the answer while WAIT applies or the body would strike; otherwise the report objective ends (no goal it will not act on).
4. A defender's resolve is raised by its `defend_weight` toward the reported attacker.
5. A damaging hit on the named attacker renews the striker's own report (time only).

## Mechanism and seams (for design-fit)
- Shared mechanism: the "waiting for company" predicate. It takes its target from the caller and reads no report, project or goal.
- Who decides what: the **report answer** supplies the target, whether it is still wanted, and that WAIT replaces carry-on. The predicate answers only "should this body wait before going at this target".
- Seams (called from outside their module):
  - `company_wait.waiting_on(entity, state, target_id, perceived) -> Optional[EntityState]` (tactical, goal layer)
  - `company_wait.wants_brain(entity, state, target_id) -> bool` (scheduler)
  - `danger_reports.answered_source(entity, state) -> Optional[int]`: the attacker of the report the current step answers, only while that answer is still wanted (tactical, goal layer, scheduler)
  - `danger_reports.stake_toward(entity, state, other_id) -> float`, filling `StrikeInputs.duty` (`decide`)
  - `observed_acts.drew_away(body, other, tick) -> bool` (`power_judgement`)
  - `decide.wait_proposal(target_id) -> Proposal` (tactical)
  - `judge_power` keeps its signature; `PowerJudgement.own_company_count` and `own_company_delta` are new transient fields (`company_wait`)
  - `decision_bids`: `BidRules` three new fields, `StrikeInputs.duty`; `HeldAction.WAIT` (`decide`, `tactical`)
  - `tactical_avoid.flight_from`: existing, one more caller path

## Text for the ticket's "Durable state, lifecycle and clocks"
> No new field or record. One new value of the stored held intent, `HeldAction.WAIT`, subject the body waited on; key: the holding body. Written and cleared only by `with_intent`, as every held action: set when WAIT wins the comparison, replaced or cleared by the next comparison, and not about a body that is no longer perceived. It is saved and in the state hash with the held intent. A landed hit on a reported attacker moves only `DangerReport.last_tick` of the striker's own reports, and a hit by the named attacker on the holder moves it too (ruling of 2026-12-26); `DangerReportPhase` stays the one writer. Clocks: the existing 300-tick report memory and `since_tick` of the held intent; no new timer. The company count is worked out each time and not stored.

## Data rows
| File | Key | First value | Meaning |
|---|---|---|---|
| `strategy/power_settings.yaml` | `company_min_bodies`, `company_radius_tiles` | 2, 4 (unchanged) | read for both sides |
| `strategy/decision_settings.yaml` | `wait_bid` | 30 | WAIT's bid. Check: floor <= value <= near_danger - head_start, so a badly wounded waiter may still leave |
| same | `wait_hold_tiles` | 6 | walk until this near the attacker, then wait |
| same | `defender_resolve_weight` | 0.6 | resolve x (1 + value x defend_weight x life-stage factor) |

All three new values are first guesses from paper arithmetic, not measured.

## Steps (two PRs)

### PR 2: own-side company (its own measured arm; ticket `TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT`)
- `src/engine/power_judgement.py`: the whole companion test is **one function**: alive, perceived, within the radius of the observer, same faction or species as the observer, same `can_eat` answer and faction verdict about `other`, not moving away from `other`. Not required: fighting, holding a report, any `defend_weight`. Counted only when `other` is perceived, as the other side's term.
- **Limit:** a mixed-kind party does not count as company. Group or contract membership is not read; a member of another faction and species adds nothing.
- `src/engine/observed_acts.py`: `drew_away(body, other, tick)`, the mirror of `closed_the_distance` with the same recency bound.
- `src/domains/combat_engagement/schema.py`: `own_company_count`, `own_company_delta`.
- `src/engine/body_verdicts.py`: a public faction-only verdict, so a companion's verdict does not depend on what the companion perceives.
- Law text: the company rule in chapter 04 section 13.2 with a pointer in chapter 02; a divergence entry.

### PR 3: defender term, wait, renewal (this ticket)
0. Folded from the old PR 1: `HeldAction.WAIT` (`src/core/held_intent.py`; no attack, rank after EAT_HERE); `src/core/decision_bids.py` (`BidRules` three fields, `StrikeInputs.duty`, `_resolve` in `answer_bids`, checks in `broken_checks`: wait band, a defender two bands weaker still does not out-weigh the least caution); `src/content/schema.py`, `src/content/decision_settings.py`, `data/content/strategy/decision_settings.yaml`.
1. `src/engine/danger_reports.py`: `answered_source`; `stake_toward` (0 unless a held report names the body and its victim is one the holder would defend); in `_reports_after`, a hit by the holder on a report's `source_id` sets `last_tick` on those reports **before** the end check. Place, sense and `first_tick` unchanged. Ruling 4: a damaging hit on the holder by a report's `source_id` also sets `last_tick` on the reports naming that source.
2. `src/engine/decision/company_wait.py` (new, imports no report code): `waiting_on` (target alive and perceived, within `wait_hold_tiles`, not engaged with or closing on the body, `own_band - own_company_delta <= perceived_band`, companions < minimum) and `wants_brain` (the same, for a held walk).
3. `src/engine/decision/decide.py`: `wait_proposal`; pass `duty` in `_strike_inputs`. Nothing about reports or carry-on.
4. `src/engine/tactical.py` (the report answer's side): take `answered_source`, ask `waiting_on`; if it holds, run the comparison and offer WAIT instead of carry-on. Carry out WAIT: within `company_radius_tiles`, one step back by `flight_from` (keep-distance reason); else a one-decision `HOLD` task, the shape of `await_quarry_update`. `src/core/reflex_id.py`: a trace id.
5. `src/engine/scheduler.py`: wake a held walk when `answered_source` gives a target and `company_wait.wants_brain` holds for it.
6. `src/ai/goals/scorers.py`, `src/ai/goals/report_answer.py`: an in-view reported source keeps the answer while `waiting_on` holds for it or it is worth engaging; else `report_outcome` abandons it.
7. Docs, registry, tickets (below).

## Scope guards
- No new reflex, no forced target, no kind, role, name or faction-pair test.
- No attack on sight: WAIT never permits a strike; strikes keep `may_start_on` and `pair_permitted`.
- Renewal needs a landed hit: on the named attacker by the holder, or by the named attacker on the holder (ruling 4). Missing, chasing, threatening renew nothing.
- No change to hostility data, `defend_weight` values, `cannot_win_factor`, the 300 ticks, or step C groups.

## Acceptance criteria map
| Criterion | Where | Proof |
|---|---|---|
| Guard strikes what it can beat with companions | company PR (`TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT`) | scenario A with control |
| More combatants per hostile engagement | all | daily batch / milestone, not before merge |
| Three helpers at different times strike together; one never; two kinds | PR 3 | scenario B |
| Own hits at 250 and 500 keep it at 700; forgotten after 550; low health flees at 400 | PR 3 step 1 | unit + scenario C |
| Heroes meet a town-killing hostile as a group | PR 3 | scenario B with hero + guards; measured runs |
| Re-anchor urban s42 1000t ECONOMY | after PR 3 | ONE re-anchor cell 3, labelled with this ticket |

## Docs, divergence, ledger
- Chapter 04: section 14 (company, waiting, renewal; delete the limit citing the winning-defender ticket and "a body that judges it cannot win gets no target" as far as it changes); "One comparison" (WAIT bid, defender term; delete the "second slice gives the defender" limits that this meets).
- Divergences (next free numbers): own-side company for every kind; wait-for-company; report renewed by own hits.
- World rules: evidence lines only, AGENCY-07 standing for another and CONFLICT-03. CONFLICT-03's "after its last known strike" already fits.
- `registries/mechanisms.yaml`: one entry. Parity ledger waits for the milestone. `docs/engine/` unchanged.
- Disclose in PR bodies: packs of three now judge lone people beatable (more raids and wolf attacks); group judgements change in every "can I win" reader; SimQ pillars may move (sample anchors); perception cost per judgement.

## Revert
Revert PR 3, then PR 2. Reverting PR 3 alone removes `HeldAction.WAIT`, so a save that holds WAIT no longer loads.

## Estimate
This ticket (PR 3): about 15 files, 3 layers. The company PR: about 10 files, on its own ticket.

## Notes for PR 3 (rpg-planner, 2026-12-26)
- The required row "a lone guard one band weaker: bravery decides" is dropped. New row: a lone guard one band weaker waits in view whatever its bravery (required only: cornered it fights; badly wounded it may leave).
- Keep the approved 4 tiles; disclose that helpers on opposite sides of the attacker do not count each other.
- The own-side company rule as landed: same faction, or same species when neither body has a faction, plus the `can_eat` answer (supersedes "faction or species" and the faction verdict in the PR 2 text).

## Open questions left
- None.
