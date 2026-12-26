"""
src/domains/cooperation/services.py
───────────────────────────────────────────────────────────────────────────────
Phase 7 — Cooperation Decision, Intent Bridge, Alignment/Cohesion and Learning Services.
"""

from __future__ import annotations
from dataclasses import dataclass, field, replace
from typing import Tuple, Dict, Any, List, Optional, Mapping
from src.content.ask_settings import ask_settings
from src.core.agreed_task import is_agreed_task_objective
from src.core.ask_memory import AskDropCounts, ask_key, task_key
from src.core.calendar import TICKS_PER_DAY
from src.core.state import EntityState, AuthoritativeState
from src.core.updates import EntityUpdate, StrategicUpdate, SocialUpdate, SocialBondUpdate
from src.core.strategic import (CONGESTION_BLOCKER_ID, ContractState, ContractKind, ContractStatus, ContractTask, ObjectiveState, RiskLevel,
                                contract_is_due, is_rest_here)
from src.engine.agreed_task_phase import objective_place
from src.domains.cooperation.postures import CooperationPosture
from src.domains.cooperation.evaluators import HelpNeed, PartnerFitReport
from src.domains.cooperation.providers import PartnerCandidate

@dataclass(frozen=True, slots=True)
class CooperationDecisionResult:
    entity_id: int
    selected_posture: CooperationPosture
    selected_partner_id: Optional[int]
    fit_score: float
    rejected_partners: Dict[int, str]
    trace: Dict[str, Any]
    task: Optional[ContractTask] = None  # what an offer asks for, with its told place; None on every other decision

PendingOfferIndex = Mapping[int, Tuple[int, str]]


def build_pending_offer_index(state: AuthoritativeState) -> PendingOfferIndex:
    """
    TCK-20261006-COOPERATION-PENDING-OFFER-SCAN-IS-QUADRATIC-PER-TICK: one pass over the world that maps a
    target entity id to the `(offering_entity_id, contract_id)` that `find_pending_incoming_offer` returns for it.

    Offerers are visited in ascending id order and each offerer's contracts in ascending contract-id order, and the
    first live offer seen for a target is kept, so the choice is the lowest offerer id and then the lowest contract
    id, exactly the order the per-entity scan used. An offerer must be active and alive; an offer must be a
    RECRUITMENT contract in OFFERED status that is not expired; an offerer's offer to itself is never indexed.

    Transient and derived: a read model of `state` for one tick, never stored. It is only valid while the contracts
    and the active/alive flags it read are unchanged, which holds for the whole of `CooperationPhase.execute`
    (every change there is deferred into the returned `StateUpdate`).
    """
    index: Dict[int, Tuple[int, str]] = {}
    tick = state.tick
    for offerer_id in sorted(state.entities.keys()):
        offerer = state.entities[offerer_id]
        contracts = offerer.strategic.contracts
        if not contracts or not offerer.lifecycle.active or not offerer.combat.alive:
            continue
        for c_id in sorted(contracts.keys()):
            contract = contracts[c_id]
            if (
                contract.kind == ContractKind.RECRUITMENT
                and contract.status == ContractStatus.OFFERED
                and (contract.expiry_tick <= 0 or contract.expiry_tick > tick)
                and contract.target_id != offerer_id
                and contract.target_id not in index
            ):
                index[contract.target_id] = (offerer_id, c_id)
    return index


def _active_objective(entity: EntityState) -> Optional[ObjectiveState]:
    """The active objective of the body's current project, or None."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if project is None:
        return None
    return next((o for o in project.objectives if o.id == project.active_objective_id), None)


def current_task(entity: EntityState) -> Optional[ContractTask]:
    """What the body is doing now, as a helper would be asked for it: its current project's active objective; None with none."""
    objective = _active_objective(entity)
    return None if objective is None else ContractTask(kind=objective.kind.value, target=objective.target or "")


def _told_place(entity: EntityState, help_needs: Tuple[HelpNeed, ...], state: AuthoritativeState) -> Optional[Tuple[float, float]]:
    """Where a helper would be told to go: the objective's place, else the first need's own. None for a body in a band, one working an agreed task itself, and a
    step that rests where the body is or waits out a crowd."""
    if entity.identity.group_id is not None:
        return None
    objective = _active_objective(entity)
    if objective is not None:
        if is_agreed_task_objective(objective) or is_rest_here(objective) or objective.target == CONGESTION_BLOCKER_ID:
            return None
        place = objective_place(state, entity, objective)
        if place is not None:
            return place
    return next((need.place for need in help_needs if need.place is not None), None)


def _task_to_tell(entity: EntityState, help_needs: Tuple[HelpNeed, ...], state: AuthoritativeState) -> Optional[ContractTask]:
    """The task with the place a helper would be told; None when the body has no task or no place to tell of."""
    task = current_task(entity)
    place = None if task is None else _told_place(entity, help_needs, state)
    return None if task is None or place is None else replace(task, place=place)


def _helpers_at_work(entity: EntityState, task: ContractTask, state: AuthoritativeState) -> int:
    """The body's open recruitment agreements for ``task`` (offered and not due, or active) whose helper is alive."""
    wanted, count = task_key(task), 0
    for contract in entity.strategic.contracts.values():
        if contract.kind != ContractKind.RECRUITMENT or contract.task is None or task_key(contract.task) != wanted:
            continue
        open_offer = contract.status == ContractStatus.OFFERED and not contract_is_due(contract, state.tick)
        helper = state.entities.get(contract.target_id)
        if (open_offer or contract.status == ContractStatus.ACTIVE) and helper is not None and helper.combat.alive:
            count += 1
    return count


def _offer_result(entity: EntityState, candidate: PartnerCandidate, report: PartnerFitReport, state: AuthoritativeState,
                  task: Optional[ContractTask]) -> CooperationDecisionResult:
    """A good partner is preferred: ask it, unless there is no task and place to tell or enough help is agreed for it. ``trace`` holds the reason of a refusal only."""
    if task is not None and _helpers_at_work(entity, task, state) < ask_settings().helpers_per_task:
        return CooperationDecisionResult(
            entity_id=entity.id,
            selected_posture=CooperationPosture.HIRE_SUPPORT if candidate.cost_gold > 0 else CooperationPosture.REQUEST_HELP,
            selected_partner_id=report.candidate_id,
            fit_score=report.fit_score,
            rejected_partners={},  # the caller sets it
            trace={},
            task=task
        )
    if task is not None:
        reason = "Enough help is agreed for this task."
    else:
        reason = "No task to ask for." if current_task(entity) is None else "No place to tell of."
    return CooperationDecisionResult(
        entity_id=entity.id,
        selected_posture=CooperationPosture.SOLO,
        selected_partner_id=None,
        fit_score=0.0,
        rejected_partners={},  # the caller sets it
        trace={"reason": reason}
    )


class CooperationDecisionService:
    @staticmethod
    def find_pending_incoming_offer(
        entity: EntityState,
        state: AuthoritativeState,
        pending_offers: Optional[PendingOfferIndex] = None,
    ) -> Optional[Tuple[int, str]]:
        """
        TCK-20260912-PARTY-FORMATION-REACHABILITY-INVESTIGATION: the accept-side counterpart to
        CooperationIntentBridge.map_decision()'s REQUEST_HELP/HIRE_SUPPORT offer creation.
        Contracts are only ever stored on the OFFERING entity's own strategic.contracts (never
        mirrored to the target), so the receiving entity has to scan for offers addressed to it.

        Returns (offering_entity_id, contract_id) for the first live, unexpired OFFERED
        RECRUITMENT contract targeting `entity`, deterministically ordered (by offering entity ID,
        then contract ID), or None. Minimal acceptance precondition per this ticket's own scope
        (a pending offer exists and there's no disqualifying reason) -- the offering entity must be
        alive and active, and `entity` itself must not already be in a group. Richer acceptance
        criteria (trust, need matching, faction, existing commitments) are explicitly deferred --
        see docs/plans/deferred_tuning_decisions_register.md.

        Cost: without `pending_offers` this builds the whole index, O(N log N) per call, so a caller that asks about many
        entities in one tick must build `build_pending_offer_index(state)` once and pass it, or the per-entity scan this
        index replaced (TCK-20261006-COOPERATION-PENDING-OFFER-SCAN-IS-QUADRATIC-PER-TICK) comes back as O(N^2).
        """
        if entity.identity.group_id is not None:
            return None
        if pending_offers is None:
            pending_offers = build_pending_offer_index(state)
        return pending_offers.get(entity.id)

    @staticmethod
    def accept_pending_offer(entity: EntityState, pending_offer: Tuple[int, str]) -> CooperationDecisionResult:
        """Step 0 of `select`: respond to another entity's recruitment offer (see `find_pending_incoming_offer`)."""
        offerer_id, contract_id = pending_offer
        return CooperationDecisionResult(
            entity_id=entity.id,
            selected_posture=CooperationPosture.JOIN_PARTY,
            selected_partner_id=offerer_id,
            fit_score=1.0,
            rejected_partners={},
            trace={"accepted_contract_id": contract_id, "reason": "Accepting pending recruitment offer"},
        )

    @staticmethod
    def select(
        entity: EntityState,
        help_needs: Tuple[HelpNeed, ...],
        candidates: Tuple[PartnerCandidate, ...],
        fit_reports: Tuple[PartnerFitReport, ...],
        state: AuthoritativeState,
    ) -> CooperationDecisionResult:
        # Cost: this lookup builds the pending-offer index on every call (O(N log N)). A per-entity caller in one tick
        # (CooperationPhase) must use accept_pending_offer / select_for_own_needs with the tick's own index instead.
        # 0. Pending incoming recruitment offer takes priority over pursuing (or deferring) this
        # entity's own help needs -- responding to another entity's request is a distinct decision
        # from "do I need help for my own objective."
        pending_offer = CooperationDecisionService.find_pending_incoming_offer(entity, state)
        if pending_offer is not None:
            return CooperationDecisionService.accept_pending_offer(entity, pending_offer)
        return CooperationDecisionService.select_for_own_needs(entity, help_needs, candidates, fit_reports, state)

    @staticmethod
    def _best_partner_report(
        entity: EntityState,
        candidates: Tuple[PartnerCandidate, ...],
        fit_reports: Tuple[PartnerFitReport, ...],
    ) -> Tuple[Optional[PartnerFitReport], Dict[int, str]]:
        """The highest-fit acceptable report, and the reason each other candidate was rejected."""
        rejected: Dict[int, str] = {}
        greed = entity.identity.personality.greed
        best_report = None
        for rep in fit_reports:
            # Check rejection bounds (e.g. low trust)
            if rep.trust_score < 0.2:
                rejected[rep.candidate_id] = f"low trust ({rep.trust_score:.2f}) from prior history"
                continue
            if rep.fit_score < 0.3:
                rejected[rep.candidate_id] = f"poor role fit or high risk ({rep.fit_score:.2f})"
                continue

            # If greedy entity, check if partner costs too much
            cand_cost = next((c.cost_gold for c in candidates if c.entity_id == rep.candidate_id), 0)
            if greed > 0.6 and cand_cost > entity.inventory.gold * 0.1:
                rejected[rep.candidate_id] = f"high partner cost ({cand_cost} gold)"
                continue

            if best_report is None or rep.fit_score > best_report.fit_score:
                best_report = rep
        return best_report, rejected

    @staticmethod
    def _has_live_recruitment_offer(entity: EntityState, tick: int) -> bool:
        """
        TCK-20260830-COOPERATION-OFFER-CONCURRENT-DUPLICATE-BURST: gate offer creation itself
        on an already-pending, unexpired RECRUITMENT offer — without this, the same entity can
        create several simultaneous duplicate offers on consecutive ticks before the first one
        ever expires.
        """
        return any(
            c.kind == ContractKind.RECRUITMENT
            and c.status == ContractStatus.OFFERED
            and (c.expiry_tick <= 0 or c.expiry_tick > tick)
            for c in entity.strategic.contracts.values()
        )

    @staticmethod
    def _waiting_result(entity_id: int, trace: Dict[str, Any]) -> CooperationDecisionResult:
        """An offer of its own is still open: the body waits. No new offer, and not "no partner"."""
        trace["reason"] = "Waiting for an offer already made."
        return CooperationDecisionResult(
            entity_id=entity_id,
            selected_posture=CooperationPosture.SOLO,
            selected_partner_id=None,
            fit_score=0.0,
            rejected_partners={},
            trace=trace
        )

    @staticmethod
    def select_for_own_needs(
        entity: EntityState,
        help_needs: Tuple[HelpNeed, ...],
        candidates: Tuple[PartnerCandidate, ...],
        fit_reports: Tuple[PartnerFitReport, ...],
        state: AuthoritativeState,
    ) -> CooperationDecisionResult:
        """Steps 1-3 of `select`: the decision for an entity that has no pending incoming offer to answer."""
        trace = {}

        # 1. Easy objective / no needs selects SOLO
        if not help_needs:
            return CooperationDecisionResult(
                entity_id=entity.id,
                selected_posture=CooperationPosture.SOLO,
                selected_partner_id=None,
                fit_score=1.0,
                rejected_partners={},
                trace={"reason": "No help needs detected."}
            )

        # personality effects
        pers = entity.identity.personality
        sociability = pers.sociability
        bravery = pers.bravery

        # Determine dominant help need severity
        max_sev_need = max(help_needs, key=lambda x: x.severity)
        trace["dominant_need"] = max_sev_need.key
        trace["need_severity"] = max_sev_need.severity

        # 2. Score cooperation vs going solo
        # Base solo score drops as need severity rises, boosted by bravery
        solo_score = max(0.0, 1.0 - max_sev_need.severity + bravery * 0.4)
        coop_score = max_sev_need.severity + sociability * 0.3

        trace["solo_score_base"] = solo_score
        trace["coop_score_base"] = coop_score

        if CooperationDecisionService._has_live_recruitment_offer(entity, state.tick):
            return CooperationDecisionService._waiting_result(entity.id, trace)

        # What there is to tell is settled before any partner is looked at.
        task = _task_to_tell(entity, help_needs, state)

        # Find best partner by fit report
        best_report, rejected = CooperationDecisionService._best_partner_report(entity, candidates, fit_reports)

        # 3. Select posture based on scores (weighted decision comparison)
        if best_report:
            trace["best_partner"] = best_report.candidate_id
            trace["partner_fit_score"] = best_report.fit_score
            if coop_score + best_report.fit_score * 0.5 > solo_score:
                best_cand = next(c for c in candidates if c.entity_id == best_report.candidate_id)
                offer = _offer_result(entity, best_cand, best_report, state, task)
                return replace(offer, rejected_partners=rejected, trace={**trace, **offer.trace})

        # No suitable partner or solo preferred. A need too severe to solo with no partner defers.
        return CooperationDecisionResult(
            entity_id=entity.id,
            selected_posture=CooperationPosture.SOLO if solo_score >= 0.5 else CooperationPosture.DEFER_NO_PARTNER,
            selected_partner_id=None,
            fit_score=0.0,
            rejected_partners=rejected,
            trace=trace
        )


class CooperationIntentBridge:
    @staticmethod
    def _ask_memory_changes(entity: EntityState, partner_id: int, tick: int) -> Tuple[Dict[str, int], Tuple[str, ...]]:
        """The ask memory after asking ``partner_id``: expired entries go; over the data cap the oldest live one goes too."""
        settings = ask_settings()
        key = ask_key(ContractKind.RECRUITMENT, partner_id)
        current = entity.strategic.ask_again_at
        expired = [k for k, due in current.items() if due <= tick]
        live = sorted((due, k) for k, due in current.items() if due > tick and k != key)
        dropped = [k for _, k in live[:max(0, len(live) - settings.max_entries + 1)]]
        for _ in dropped:
            AskDropCounts.note()
        return {key: tick + settings.wait_days * TICKS_PER_DAY}, tuple(sorted(expired + dropped))

    @staticmethod
    def map_decision(
        entity: EntityState,
        decision: CooperationDecisionResult,
        state: AuthoritativeState,
    ) -> EntityUpdate:
        prop_upd = {}
        strat_upd = StrategicUpdate()
        
        posture = decision.selected_posture
        partner_id = decision.selected_partner_id
        
        # 2. Map REQUEST_HELP or HIRE_SUPPORT to recruitment ContractState offer. DEFER_NO_PARTNER stores nothing.
        if posture in (CooperationPosture.REQUEST_HELP, CooperationPosture.HIRE_SUPPORT) and partner_id:
            c_id = f"cnt_recruit_{entity.id}_{partner_id}_{state.tick}"
            cost = 20 if posture == CooperationPosture.HIRE_SUPPORT else 0
            
            from src.systems.social_systems.contracts import ContractService
            contract = ContractService.create_recruitment_contract(
                contract_id=c_id,
                source_id=entity.id,
                target_id=partner_id,
                daily_pay=cost,
                duration_ticks=100,
                risk_level=RiskLevel.NORMAL,
                tick=state.tick,
                task=decision.task
            )
            
            # The offer and the memory of having asked are one update.
            ask_add, ask_remove = CooperationIntentBridge._ask_memory_changes(entity, partner_id, state.tick)
            strat_upd = StrategicUpdate(
                contracts_add_or_update=[contract],
                ask_again_at_add=ask_add,
                ask_again_at_remove=ask_remove,
            )
            prop_upd["proposed_cooperation_contract"] = c_id

        # 3. Handle FOLLOW_LEADER and active recruitment contract
        elif posture == CooperationPosture.FOLLOW_LEADER and partner_id:
            # Active leader influences scorer weights
            prop_upd["leader_influence_boost"] = 0.4
            
        return EntityUpdate(
            entity_id=entity.id,
            strategic=strat_upd,
            property_updates=prop_upd
        )


@dataclass(frozen=True, slots=True)
class PartyAlignmentReport:
    aligned_member_ids: Tuple[int, ...]
    drifting_member_ids: Tuple[int, ...]
    blocked_member_ids: Tuple[int, ...]
    reasons: Mapping[int, str]

class PartyObjectiveAlignmentService:
    @staticmethod
    def evaluate(
        leader: EntityState,
        members: Tuple[EntityState, ...],
        state: AuthoritativeState,
    ) -> PartyAlignmentReport:
        aligned = []
        drifting = []
        blocked = []
        reasons = {}
        
        lead_target = leader.navigation.target
        lead_obj = leader.strategic.current_objective_id
        
        for mb in members:
            # Survival priority check: Critical health overrides
            if mb.combat.hp < mb.combat.max_hp * 0.35:
                blocked.append(mb.id)
                reasons[mb.id] = "Low HP survival override of leader objective"
                continue
                
            # Trust check: low trust leads to drift
            trust = mb.social.trust_history.get(leader.id, 0.5)
            if trust < 0.35:
                drifting.append(mb.id)
                reasons[mb.id] = "Low trust in leader objective target"
                continue
                
            # Distance regroup check
            l_pos = leader.navigation.position
            m_pos = mb.navigation.position
            dist = ((l_pos[0] - m_pos[0])**2 + (l_pos[1] - m_pos[1])**2)**0.5
            if dist > 20.0:
                drifting.append(mb.id)
                reasons[mb.id] = "Regroup required (distance too high)"
                continue
                
            aligned.append(mb.id)
            reasons[mb.id] = "Aligned with leader active objective"
            
        return PartyAlignmentReport(
            aligned_member_ids=tuple(aligned),
            drifting_member_ids=tuple(drifting),
            blocked_member_ids=tuple(blocked),
            reasons=reasons
        )


@dataclass(frozen=True, slots=True)
class PartyCohesionReport:
    status: str  # "STABLE", "NEEDS_REGROUP", "MEMBER_DRIFTING", "MEMBER_ABANDONING", "LEADER_LOST"
    issue_member_ids: Tuple[int, ...]
    issue_reasons: Tuple[str, ...]

class PartyCohesionService:
    @staticmethod
    def evaluate(
        group_id: int,
        state: AuthoritativeState,
    ) -> PartyCohesionReport:
        group_rec = state.groups.get(group_id)
        if not group_rec:
            return PartyCohesionReport("LEADER_LOST", (), ("Group record missing",))
            
        leader = state.entities.get(group_rec.leader_id)
        if not leader or not leader.combat.alive or not leader.lifecycle.active:
            return PartyCohesionReport("LEADER_LOST", (group_rec.leader_id,), ("Leader dead or inactive",))
            
        drifting_members = []
        abandoning_members = []
        reasons = []
        
        l_pos = leader.navigation.position
        
        for m_id in group_rec.member_ids:
            if m_id == leader.id:
                continue
            mb = state.entities.get(m_id)
            if not mb or not mb.combat.alive:
                continue
                
            # HP check for retreat abandonment
            if mb.combat.hp < mb.combat.max_hp * 0.25:
                abandoning_members.append(m_id)
                reasons.append(f"Member {m_id} critical low HP triggers abandonment")
                continue
                
            # Trust collapse
            trust = mb.social.trust_history.get(leader.id, 0.5)
            if trust < 0.2:
                abandoning_members.append(m_id)
                reasons.append(f"Member {m_id} trust collapsed under threshold")
                continue

            # Distance drift
            m_pos = mb.navigation.position
            dist = ((l_pos[0] - m_pos[0])**2 + (l_pos[1] - m_pos[1])**2)**0.5
            if dist > 15.0:
                drifting_members.append(m_id)
                reasons.append(f"Member {m_id} drifted far from leader")
                
        if abandoning_members:
            return PartyCohesionReport("MEMBER_ABANDONING", tuple(abandoning_members), tuple(reasons))
        if drifting_members:
            return PartyCohesionReport("NEEDS_REGROUP", tuple(drifting_members), tuple(reasons))
            
        return PartyCohesionReport("STABLE", (), ("Party remains stable and cohesive",))


@dataclass(frozen=True, slots=True)
class CooperationOutcomeEvent:
    tick: int
    partner_id: int
    outcome_type: str  # "success" | "rescue" | "abandoned" | "betrayal"
    description: str

@dataclass(frozen=True, slots=True)
class CooperationLearningResult:
    trust_delta: float
    grudge_delta: float
    future_preference_modifier: float

class CooperationLearningService:
    @staticmethod
    def learn(
        entity: EntityState,
        outcome: CooperationOutcomeEvent,
        state: AuthoritativeState,
    ) -> CooperationLearningResult:
        # One learning event is bounded; does not swing trust extremely unless betrayal
        trust_delta = 0.0
        grudge_delta = 0.0
        pref_mod = 1.0
        
        out_type = outcome.outcome_type
        if out_type == "success":
            trust_delta = 0.08
            pref_mod = 1.2
        elif out_type == "rescue":
            trust_delta = 0.22
            pref_mod = 1.5
        elif out_type == "abandoned":
            trust_delta = -0.25
            grudge_delta = 0.3
            pref_mod = 0.4
        elif out_type == "betrayal":
            trust_delta = -0.75
            grudge_delta = 0.9
            pref_mod = 0.0
            
        # Bounds checking: ensure delta is strictly capped
        return CooperationLearningResult(
            trust_delta=trust_delta,
            grudge_delta=grudge_delta,
            future_preference_modifier=pref_mod
        )
