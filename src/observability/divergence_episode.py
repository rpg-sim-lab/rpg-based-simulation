"""When an entity's belief and its choice diverge, and which updates start an episode of it (the INFORMATION pillar's ``decision_diverged_by_belief``).

An entity is DIVERGED when it holds a VAGUE or EXHAUSTED lead while pursuing a project that is not an information project. The event used to fire on
every update the entity stayed diverged (30 pillar points each), so the INFORMATION score counted entity-updates held, not divergences: it swung
from 15 to 279 events between two worlds' runs. It now fires on the update that moves an entity INTO the diverged state: one per episode. The
per-entity record of "was it diverged at its last update" is run-scoped observer state (cleared at run start), like the extractor's other emitted sets.
Both event paths (the live shaper and the extractor's rollback path) call this one module, so they cannot disagree.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Set

INFORMATION_PROJECT_KINDS = ("information", "information_seeking")
_VAGUE = ("VAGUE", "EXHAUSTED")
# Project kinds inconsistent with a high-urgency DANGER concern (decision_divergence_detected)
NON_SURVIVAL_PROJECT_KINDS = frozenset(("harvesting", "exploration", "social", "crafting"))
_DANGER_URGENCY = 0.7


def _kind(obj: Any) -> str:
    return getattr(getattr(obj, "kind", None), "value", str(getattr(obj, "kind", ""))) if obj is not None else ""


def against_top_danger(current_project_id: Any, projects: Mapping[Any, Any], concerns: Mapping[Any, Any]) -> Optional[Dict[str, Any]]:
    """The ``decision_divergence_detected`` payload when the entity keeps a non-survival project while its top-urgency concern is a DANGER above
    0.7, else None. ``concern_id`` is information only: it does not split an episode (rpg-designer ruling #1045 7438152935)."""
    if not current_project_id or not concerns:
        return None
    top = max(concerns.values(), key=lambda c: getattr(c, "urgency", 0.0), default=None)
    urgency = getattr(top, "urgency", 0.0)
    if top is None or urgency <= _DANGER_URGENCY or _kind(top) != "danger":
        return None
    project_kind = _kind(projects.get(current_project_id))
    if project_kind not in NON_SURVIVAL_PROJECT_KINDS:
        return None
    return {"project_kind": project_kind, "concern_kind": "danger", "concern_urgency": round(urgency, 4), "concern_id": getattr(top, "id", None)}


class DivergenceEpisodes:
    """The entities whose last update left them diverged, per divergence kind (not durable state).

    ``_diverged`` is the belief kind (``decision_diverged_by_belief``). ``_against_danger`` is the COGNITION kind (``decision_divergence_detected``):
    the entity keeps a non-survival project while its top concern is a DANGER above the threshold. That event also fires once per episode, on the
    update that moves the entity into the state; a change of the top concern's id while the entity stays in it is the same episode
    (TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK, rpg-designer ruling #1045 7438152935).
    """

    _diverged: Set[int] = set()
    _against_danger: Set[int] = set()

    @classmethod
    def reset_run_state(cls) -> None:
        """Forget every entity's history at run start (and in test teardown)."""
        cls._diverged.clear()
        cls._against_danger.clear()

    @classmethod
    def against_danger_started(cls, entity_id: int, in_state: bool) -> bool:
        """True only on the update that moves the entity into the acting-against-its-top-danger state (``in_state`` and not in it at its last update)."""
        return cls._entered(cls._against_danger, entity_id, in_state)

    @staticmethod
    def _entered(history: Set[int], entity_id: int, in_state: bool) -> bool:
        if not in_state:
            history.discard(entity_id)
            return False
        began = entity_id not in history
        history.add(entity_id)
        return began

    @staticmethod
    def project_kind(current_project_id: Any, projects: Mapping[Any, Any], leads: Mapping[Any, Any]) -> str:
        """The kind of the project a diverged entity is pursuing, or ``""`` when it is not diverged (no project, no vague lead, or an information project)."""
        if not current_project_id or not any(getattr(lead.certainty, "value", str(lead.certainty)) in _VAGUE for lead in leads.values()):
            return ""
        project = projects.get(current_project_id)
        kind = getattr(getattr(project, "kind", None), "value", str(getattr(project, "kind", ""))) if project else ""
        return "" if kind in INFORMATION_PROJECT_KINDS else kind

    @classmethod
    def started(cls, entity_id: int, project_kind: str) -> bool:
        """True only on the update that moves the entity into the diverged state (``project_kind`` non-empty and it was not diverged at its last update)."""
        return cls._entered(cls._diverged, entity_id, bool(project_kind))
