"""
src/engine/domain/cognition_extras.py
───────────────────────────────────────────────────────────────────────────────
Epic 4.2A — InformationNeed detector.

Converts high-priority UnknownFact entries (priority > SEEKING_THRESHOLD) into a
StrategicUpdate that creates an INFORMATION_SEEKING ProjectState with an
ASK_INFORMATION objective, when the body knows somebody it could ask and has no
asking project about the same thing (live, or ended within the quiet spell).

Design:
  - Pure static class: reads state, returns Optional[StrategicUpdate].
  - No direct state writes; all durable changes go through StrategicUpdate.
  - Deterministic: depends only on the state and its tick (no randomness).

Wire-up: call detect_and_generate() in CognitionDomain.execute_brain() after
existing project evaluation and before route scoring.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Set

from src.core.creature_cards import people_to_ask
from src.core.strategic import (
    BLOCKER_QUIET_SPELL_TICKS,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    asked_subject,
    is_live_project,
)
from src.core.updates import StrategicUpdate

if TYPE_CHECKING:
    from src.core.self_model import UnknownFact
    from src.core.state import AuthoritativeState, EntityState


def _asked_or_resting(entity: "EntityState", tick: int) -> Set[str]:
    """The subjects this body is asking about now, or stopped asking about less than the quiet spell ago."""
    return {
        subject for p in entity.strategic.projects.values()
        if p.kind == ProjectKind.INFORMATION_SEEKING
        and (is_live_project(p) or (p.ended_tick is not None and tick - p.ended_tick < BLOCKER_QUIET_SPELL_TICKS))
        and (subject := asked_subject(p)) is not None
    }


def _is_answered(entity: "EntityState", question: "UnknownFact") -> bool:
    """Whether somebody gave this body a lead on ``question`` after it noted it, and that lead has not proved wrong since (growing old is not wrong)."""
    return any(
        lead.source_entity_id is not None and lead.subject == question.subject
        and lead.test_outcome != "FAILURE" and lead.discovered_tick > question.recorded_tick
        for lead in entity.strategic.leads.values()
    )


class InformationNeedDetector:
    """
    Detects high-priority UnknownFact entries and generates an
    INFORMATION_SEEKING project for the most urgent one.

    Logic ID: E42A-001
    """

    SEEKING_THRESHOLD: float = 0.5

    @staticmethod
    def detect_and_generate(
        entity: "EntityState",
        state: "AuthoritativeState",
    ) -> Optional[StrategicUpdate]:
        """
        Scan entity.self_model.knowledge.unknowns for candidates.

        A candidate is an UnknownFact where:
          - priority > SEEKING_THRESHOLD (strictly greater)
          - the body is not asking about it, and did not stop within the quiet spell
          - the body holds no answer to it that is newer than the question

        Returns a StrategicUpdate with one INFORMATION_SEEKING ProjectState
        (highest-priority candidate), or None if there is no candidate or nobody to ask.
        """
        knowledge = entity.self_model.knowledge
        if not knowledge.unknowns:
            return None

        tick = state.tick
        taken = _asked_or_resting(entity, tick)
        candidates = [
            uf
            for uf in knowledge.unknowns.values()
            if uf.priority > InformationNeedDetector.SEEKING_THRESHOLD
            and uf.subject not in taken
            and not _is_answered(entity, uf)
        ]

        if not candidates or not people_to_ask(entity, state):
            return None

        # Pick the highest-priority unknown; break ties by subject for determinism.
        best = max(candidates, key=lambda uf: (uf.priority, uf.subject))

        proj_id = f"info_seek_{best.subject}_{tick}"
        obj_id = f"ask_{best.subject}_{tick}"

        objective = ObjectiveState(
            id=obj_id,
            kind=ObjectiveKind.ASK_INFORMATION,
            target=best.subject,
            status=ObjectiveStatus.ACTIVE,
        )

        project = ProjectState(
            id=proj_id,
            kind=ProjectKind.INFORMATION_SEEKING,
            status=ProjectStatus.ACTIVE,
            objectives=[objective],
            active_objective_id=obj_id,
            created_tick=tick,
            score=best.priority * 100.0,  # scale to be comparable with goal scorer utilities
        )

        return StrategicUpdate(projects_add_or_update=[project])
