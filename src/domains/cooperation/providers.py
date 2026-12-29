"""
src/domains/cooperation/providers.py
───────────────────────────────────────────────────────────────────────────────
Phase 7 — Partner Candidate Provider.
"""

from __future__ import annotations
from dataclasses import dataclass
from math import floor
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Tuple
from src.core.ask_memory import ask_key
from src.core.state import EntityState, AuthoritativeState
from src.core.strategic import ContractKind, ContractStatus, ObjectiveState, contract_is_due, contract_is_live
from src.core.trust import known_ids, trust_share_in
from src.domains.cooperation.evaluators import HelpNeed
from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext

@dataclass(frozen=True, slots=True)
class AskingView:
    """The state of one tick, with the two answers about it that this package cannot give itself. The caller in the engine hands them in, since perception and
    target places live there: whether the first body can tell the second, and where a body can say its objective is."""
    state: AuthoritativeState
    can_be_told: Callable[[EntityState, EntityState], bool]
    objective_place: Callable[[EntityState, ObjectiveState], Optional[Tuple[float, float]]]


@dataclass(frozen=True, slots=True)
class PartnerCandidate:
    entity_id: int
    relationship_score: float
    trust_score: float
    role_fit_score: float
    availability_score: float
    cost_gold: int = 0
    risk_penalty: float = 0.0
    reason: str | None = None

@dataclass(frozen=True, slots=True)
class CandidateBudget:
    max_candidates: int = 5
    spatial_radius: float = 15.0

class PartnerCandidateIndex:
    """Per-tick candidate source for ``PartnerCandidateProvider`` (TCK-20261023-COOPERATION-CANDIDATES-ENUMERATED-PER-ENTITY-PER-TICK).

    Holds the active, alive entities in ``state.entities`` iteration order (``rank``) and a spatial grid with a cell
    size equal to the spatial radius, so a requester's nearby candidates are the 3x3 neighbouring cells instead of every
    entity. Read-only over the state: it is valid only while positions, liveness and activity do not change, which is
    true for the whole cooperation phase (every change is deferred into the returned update).
    """

    __slots__ = ("radius", "rank", "entities", "cells")

    def __init__(self, state: AuthoritativeState, radius: float) -> None:
        self.radius = radius
        self.rank: Dict[int, int] = {}
        self.entities: Dict[int, EntityState] = {}
        self.cells: Dict[Tuple[int, int], List[int]] = {}
        for i, (eid, ent) in enumerate(state.entities.items()):
            if not ent.lifecycle.active or not ent.combat.alive:
                continue
            self.rank[eid] = i
            self.entities[eid] = ent
            pos = ent.navigation.position
            self.cells.setdefault(self._cell(pos[0], pos[1]), []).append(eid)

    def _cell(self, x: float, y: float) -> Tuple[int, int]:
        return (floor(x / self.radius), floor(y / self.radius))

    def candidate_ids(self, entity: EntityState) -> List[int]:
        """Ids the exhaustive scan could keep (within radius, or trust > 0.7), in ``state.entities`` order."""
        my_pos = entity.navigation.position
        cx, cy = self._cell(my_pos[0], my_pos[1])
        ids = set()
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                bucket = self.cells.get((gx, gy))
                if bucket:
                    ids.update(bucket)
        for cand_id in known_ids(entity):
            if trust_share_in(entity, cand_id) > 0.7 and cand_id in self.rank:
                ids.add(cand_id)
        ids.discard(entity.id)
        return sorted(ids, key=self.rank.__getitem__)


def _due_candidate_ids(candidate_ids: Iterable[int], asked: Mapping[str, int], tick: int) -> Iterable[int]:
    """``candidate_ids`` without the bodies ``asked`` says may not be asked again yet at ``tick``."""
    if not asked:
        return candidate_ids
    return (c for c in candidate_ids if asked.get(ask_key(ContractKind.RECRUITMENT, c), 0) <= tick)


def _holds_live_record(holder: EntityState, other_id: int, tick: int) -> bool:
    """True when ``holder`` keeps an open offer to ``other_id``, or a recruitment agreement with it that still holds."""
    return any(
        c.kind == ContractKind.RECRUITMENT and c.target_id == other_id
        and (contract_is_live(c, tick) or (c.status == ContractStatus.OFFERED and not contract_is_due(c, tick)))
        for c in holder.strategic.contracts.values()
    )


def _hold_an_open_record(one: EntityState, other: EntityState, tick: int) -> bool:
    """One open record between the two, in either direction."""
    return _holds_live_record(one, other.id, tick) or _holds_live_record(other, one.id, tick)


def _availability(cand: EntityState, dist: float, radius: float) -> float:
    """Nearer is more available; a body with contracts or an agreed task of its own is less so."""
    availability = max(0.1, min(1.0 - (dist / radius) if dist > 0.0 else 1.0, 1.0))
    if cand.strategic.contracts or cand.strategic.agreed_tasks:
        return max(0.05, availability - 0.3)
    return availability


class PartnerCandidateProvider:
    @staticmethod
    def build_index(state: AuthoritativeState, budget: CandidateBudget = CandidateBudget()) -> PartnerCandidateIndex:
        """Build the spatial partner-candidate index over ``state`` within ``budget.spatial_radius``; it lives for one tick."""
        return PartnerCandidateIndex(state, budget.spatial_radius)

    @staticmethod
    def get_candidates(
        entity: EntityState,
        view: AskingView,
        help_needs: Tuple[HelpNeed, ...],
        budget: CandidateBudget = CandidateBudget(),
        index: Optional[PartnerCandidateIndex] = None,
    ) -> Tuple[PartnerCandidate, ...]:
        state = view.state
        if index is None or index.radius != budget.spatial_radius:
            index = PartnerCandidateIndex(state, budget.spatial_radius)
        candidates = []
        my_pos = entity.navigation.position

        # A body asked and not yet due is left out before the cap, so the next body in range is considered.
        for cand_id in _due_candidate_ids(index.candidate_ids(entity), entity.strategic.ask_again_at, state.tick):
            cand = index.entities[cand_id]

            # Keep if nearby or highly trusted (checked before hostility: hostility only removes, so the order of
            # the two filters does not change the result, and it spares the per-pair catalog call for far entities).
            c_pos = cand.navigation.position
            dx = my_pos[0] - c_pos[0]
            dy = my_pos[1] - c_pos[1]
            dist = (dx**2 + dy**2)**0.5
            trust = trust_share_in(entity, cand_id)
            if not (dist <= budget.spatial_radius or trust > 0.7):
                continue
            familiarity = entity.social.familiarity_history.get(cand_id, 0.0)

            # One open record is enough, a hostile is never asked, and last, the dearest: only a body that can be told is worth asking.
            relation = RelationContext(distance=float(abs(dx) + abs(dy)), combat_engaged=True)
            if (_hold_an_open_record(entity, cand, state.tick) or are_entities_hostile(entity, cand, relation)
                    or not view.can_be_told(entity, cand)):
                continue

            # Score compatibility components
            availability = _availability(cand, dist, budget.spatial_radius)

            role_fit = 0.5
            if cand.combat.tactical_role == "SUPPORT":
                role_fit = 0.8
            elif cand.combat.tactical_role == "VANGUARD":
                role_fit = 0.7

            # Grudge penalty
            grudge = entity.social.grudge_history.get(cand_id, 0.0)
            risk_pen = grudge * 0.5

            reason_str = "Within spatial radius" if dist <= budget.spatial_radius else "Highly trusted ally"

            candidates.append(PartnerCandidate(
                entity_id=cand_id,
                relationship_score=familiarity,
                trust_score=trust,
                role_fit_score=role_fit,
                availability_score=availability,
                risk_penalty=risk_pen,
                reason=reason_str
            ))

        # Sort candidates deterministically: prefer highest trust + role fit + availability
        candidates.sort(key=lambda x: (x.trust_score * 0.4 + x.role_fit_score * 0.3 + x.availability_score * 0.3 - x.risk_penalty), reverse=True)

        # Cap candidate count
        return tuple(candidates[:budget.max_candidates])
