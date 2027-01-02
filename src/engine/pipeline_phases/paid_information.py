"""
src/engine/pipeline_phases/paid_information.py
───────────────────────────────────────────────────────────────────────────────
Epic 4.2C — Paid Information Transaction System.

When an entity with an active INFORMATION_SEEKING project is present alongside
a registered InformationProvider, this system emits a ResourceTransferIntent
(source_kind="INFORMATION_PURCHASE") that:
  - deducts gold proportional to provider reliability
  - carries a contingent StrategicUpdate delivering a LeadState and the project's ANSWERED end

All gold deductions flow through the authoritative ResourceTransactionResolver
(conservation law: Chapter 03). No durable state is mutated here.

Logic ID: E42C-001
"""
from __future__ import annotations

import logging
from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.creature_cards import people_to_ask
from src.core.strategic import (
    SUSPENSION_TTL_TICKS,
    ContractKind,
    ContractState,
    ContractStatus,
    LeadCertainty,
    LeadState,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    asked_subject,
    end_record,
    is_live_project,
)
from src.core.updates import EntityUpdate, StrategicUpdate
from src.core.update_models.resources import ResourceTransferIntent
from src.engine.killed_this_tick import killed_this_tick
from src.systems.social_systems.appraisal import SocialAppraisalSystem

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate

_log = logging.getLogger(__name__)

# Cost formula constant: base_cost / reliability_score
_INFO_BASE_COST: int = 10
_MIN_RELIABILITY: float = 0.1


def _lead_certainty_for_reliability(reliability: float) -> LeadCertainty:
    """Map reliability score to LeadCertainty tier.

    reliability >= 0.8  → PRECISE    (high-quality provider)
    0.5 <= rel < 0.8    → APPROXIMATE (mid-range provider)
    rel < 0.5           → VAGUE       (low-reliability provider)
    """
    if reliability >= 0.8:
        return LeadCertainty.PRECISE
    if reliability >= 0.5:
        return LeadCertainty.APPROXIMATE
    return LeadCertainty.VAGUE


def _transaction_cost(reliability: float) -> int:
    """Compute gold cost: 10 / max(0.1, reliability), rounded down to int."""
    return int(_INFO_BASE_COST * (1.0 / max(_MIN_RELIABILITY, reliability)))


def _ending_update(entity: "EntityState", project: ProjectState, status: ProjectStatus, ended_by: ProjectEnd, tick: int) -> StrategicUpdate:
    """``project`` and every other live asking project about the same thing ended with this typed end; the current project and objective are cleared when it is one of them."""
    ending = [p for p in entity.strategic.projects.values()
              if p.id == project.id or (p.kind == ProjectKind.INFORMATION_SEEKING and is_live_project(p) and asked_subject(p) == asked_subject(project))]
    cleared = "" if entity.strategic.current_project_id in {p.id for p in ending} else None
    return StrategicUpdate(
        projects_add_or_update=[end_record(p, status, ended_by, tick) for p in ending],
        current_project_id_set=cleared,
        current_objective_id_set=cleared,
    )


class PaidInformationTransactionSystem:
    """
    Decision-only phase: detects seeker-provider pairs and injects
    ResourceTransferIntents for downstream authoritative resolution.

    Called in pipeline Phase 6 (Economy & Evolution), before
    ResourceTransactionPhase so the resolver can enforce conservation law.

    VERIFIED v2: paid_information_conservation
    """

    @staticmethod
    def enforce(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
        """
        For every alive entity with an active INFORMATION_SEEKING project:
          1. Take the first of the people it knows to ask (`people_to_ask`, lowest id).
          2. If that one does not accept, end the project ABANDONED / REFUSED.
          3. Compute cost from provider.reliability_score and derive LeadState certainty.
          4. Emit ResourceTransferIntent with contingent StrategicUpdate (the lead and the project ended COMPLETED / ANSWERED).

        Returns the StateUpdate with intents appended to entity updates. A project already ended or removed by this tick's update is left alone.
        """
        providers = getattr(state, "information_providers", {})
        if not providers:
            return update

        entity_updates = dict(update.entity_updates)

        # Iterate seekers in sorted order for determinism
        for entity in sorted(state.entities.values(), key=lambda e: e.id):
            if not entity.combat.alive or not entity.lifecycle.active or killed_this_tick(entity, entity_updates.get(entity.id)):
                continue

            # Find the active INFORMATION_SEEKING project that this tick's update has not ended or removed
            staged_upd = entity_updates.get(entity.id)
            staged = staged_upd.strategic if staged_upd is not None else None
            closed = set() if staged is None else set(staged.projects_remove) | {p.id for p in staged.projects_add_or_update if not is_live_project(p)}
            seeking_project = None
            for proj in entity.strategic.projects.values():
                if (
                    proj.kind == ProjectKind.INFORMATION_SEEKING
                    and proj.status == ProjectStatus.ACTIVE
                    and proj.id not in closed
                    and state.tick - proj.created_tick < SUSPENSION_TTL_TICKS  # an older one is the expiry pass's to end
                ):
                    seeking_project = proj
                    break

            if seeking_project is None:
                continue

            known = people_to_ask(entity, state)
            if not known:
                continue   # the expiry pass ends it: nobody to ask

            provider_record = providers[known[0]]
            provider_id = provider_record.entity_id
            reliability = provider_record.reliability_score

            temp_contract = ContractState(
                id=f"temp_info_gate_{entity.id}_{provider_id}",
                kind=ContractKind.PAID_INFORMATION,
                source_id=provider_id,
                target_id=entity.id,
                terms={},
                status=ContractStatus.OFFERED,
                created_tick=state.tick,
            )
            gate_status, _gate_reason, _gate_terms = SocialAppraisalSystem.appraise_contract(
                entity, temp_contract, state
            )
            if gate_status != ContractStatus.ACCEPTED:
                refused = _ending_update(entity, seeking_project, ProjectStatus.ABANDONED, ProjectEnd.REFUSED, state.tick)
                existing_upd = entity_updates.get(entity.id, EntityUpdate(entity_id=entity.id))
                entity_updates[entity.id] = replace(
                    existing_upd,
                    strategic=refused if existing_upd.strategic is None else existing_upd.strategic.merge(refused),
                )
                continue

            cost = _transaction_cost(reliability)
            certainty = _lead_certainty_for_reliability(reliability)

            # Determine the subject being sought from the project's objective
            seeking_subject = asked_subject(seeking_project)
            if not seeking_subject or seeking_subject == "unknown":
                # Fallback: derive from project id
                seeking_subject = seeking_project.id

            lead = LeadState(
                id=f"lead_info_{entity.id}_{provider_id}_{state.tick}",
                kind="information",
                subject=seeking_subject,
                certainty=certainty,
                source_entity_id=provider_id,
                discovered_tick=state.tick,
            )

            strategic_upd = replace(
                _ending_update(entity, seeking_project, ProjectStatus.COMPLETED, ProjectEnd.ANSWERED, state.tick),
                leads_add_or_update=[lead],
            )

            intent = ResourceTransferIntent(
                source_id=provider_id,
                source_kind="INFORMATION_PURCHASE",
                gold_delta=0,
                gold_cost=cost,
                transfer_kind="INFORMATION_PURCHASE",
                strategic_upd=strategic_upd,
            )

            existing_upd = entity_updates.get(
                entity.id, EntityUpdate(entity_id=entity.id)
            )
            entity_updates[entity.id] = replace(
                existing_upd,
                resource_transfers=list(existing_upd.resource_transfers) + [intent],
            )

            _log.debug(
                "PaidInformationTransactionSystem: seeker=%d provider=%d "
                "reliability=%.2f cost=%d certainty=%s subject=%s tick=%d",
                entity.id,
                provider_id,
                reliability,
                cost,
                certainty.value,
                seeking_subject,
                state.tick,
            )

        if entity_updates == dict(update.entity_updates):
            return update

        return replace(update, entity_updates=entity_updates)
