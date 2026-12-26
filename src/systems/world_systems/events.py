# Compliance IDs: STRAT-067
"""
Event Interpretation Pipeline for Strategic Cognition.

Translates world/combat/social events into strategic mutations:
- Directives (enduring intentions)
- Concerns (environmental pressures)
- Project pivots (interrupting current work)
- Source trust recalibration

Covers:
- LEG-RPG-117: Scar detection and investigation
- Part 1 §Strategic: Event interpretation can mutate directives, projects, concerns, and source trust
"""
from __future__ import annotations
from dataclasses import replace
from typing import Optional, List

from src.core.state import EntityState, RegionState
from src.core.strategic import (
    DirectiveState, DirectivePriority, ConcernState,
    ProjectState, ProjectStatus, ObjectiveState, ObjectiveStatus,
    CognitionProfile, suspend_record, ProjectKind
)
from src.core.updates import StrategicUpdate


class EventInterpreter:
    """
    Pure decision logic: reads entity + world state, returns StrategicUpdate.
    Does NOT mutate any state directly.
    """

    @staticmethod
    def interpret_scar_detection(
        entity: EntityState,
        region: RegionState,
        current_tick: int
    ) -> Optional[StrategicUpdate]:
        """
        LEG-RPG-117: Scar detection.

        If a nearby region has trauma_score > 0.5, the entity detects it
        and generates an INVESTIGATE objective.
        """
        if region.trauma_score <= 0.5:
            return None

        # Generate an investigation objective
        investigate_project = ProjectState(
            id=f"project_investigate_scar_{region.id}",
            kind=ProjectKind.EXPLORATION,
            status=ProjectStatus.ACTIVE,
            score=region.trauma_score * 50,
            objectives=[
                ObjectiveState(
                    id=f"obj_investigate_scar_{region.id}",
                    kind="investigate",
                    target=region.id,
                    status=ObjectiveStatus.ACTIVE
                )
            ],
            active_objective_id=f"obj_investigate_scar_{region.id}",
            created_tick=current_tick
        )

        return StrategicUpdate(
            projects_add_or_update=[investigate_project],
            concerns_add_or_update=[
                ConcernState(
                    id=f"concern_scar_{region.id}",
                    kind="opportunity",
                    source=region.id,
                    urgency=region.trauma_score * 0.5,
                    created_tick=current_tick
                )
            ]
        )

    @staticmethod
    def interpret_near_death(
        entity: EntityState,
        current_tick: int
    ) -> StrategicUpdate:
        """
        Near-death event: generates a survival concern and may suspend current project.
        """
        concern = ConcernState(
            id=f"concern_near_death_{current_tick}",
            kind="danger",
            source="self",
            urgency=0.9,
            created_tick=current_tick
        )

        # Always interrupts — near death is urgent
        updates = StrategicUpdate(
            concerns_add_or_update=[concern],
            overload_source_set="trauma",
            overload_tick_set=current_tick
        )

        if entity.strategic.current_project_id:
            current = entity.strategic.projects.get(entity.strategic.current_project_id)
            if current and current.status == ProjectStatus.ACTIVE:
                updates = replace(
                    updates,
                    projects_add_or_update=[suspend_record(current, current_tick)],
                    current_project_id_set="",
                    current_objective_id_set=""
                )

        return updates

    @staticmethod
    def interpret_directive_event(
        entity: EntityState,
        event_kind: str,
        target: Optional[str],
        salience: float,
        current_tick: int
    ) -> Optional[StrategicUpdate]:
        """
        Part 1 §Strategic: Event interpretation can mutate directives.

        Only high-salience events (> 0.5) create or strengthen directives.
        Repeated events of the same kind accumulate salience.
        """
        if salience <= 0.5:
            return None

        directive_id = f"directive_{event_kind}_{target or 'general'}"

        # Check if directive already exists
        existing = entity.strategic.directives.get(directive_id)
        if existing:
            # Strengthen existing directive
            new_salience = min(1.0, existing.salience + salience * 0.3)
            new_priority = existing.priority
            if new_salience > 0.8:
                new_priority = DirectivePriority.HIGH
            if new_salience > 0.95:
                new_priority = DirectivePriority.CRITICAL

            updated = replace(
                existing,
                salience=new_salience,
                priority=new_priority
            )
        else:
            # Create new directive
            priority = DirectivePriority.NORMAL
            if salience >= 0.8:
                priority = DirectivePriority.HIGH

            updated = DirectiveState(
                id=directive_id,
                kind=event_kind,
                target=target,
                priority=priority,
                salience=salience,
                created_tick=current_tick
            )

        return StrategicUpdate(directives_add_or_update=[updated])
