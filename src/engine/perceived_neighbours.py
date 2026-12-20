"""The one query by which a decision sees another body (PERC-02, divergence 2.211).

``perceived_neighbours(subject, state, radius)`` = the radius pre-filter (``get_neighbor_view``: a lodger gets none) -> the sense gate (``appraisal.perceives``: the subject
perceives the body now, through a sense its kind has, against a signal the body gives off; a gate error is not perception) -> the saliency top-k
(``SensoryFilter.filter_saliency``). Saliency runs AFTER the gate, so a body no sense reaches never takes a slot. Read-only; nothing here reaches the state.

A body that hit the subject within the hit window (``attacked_me_recently``) counts as perceived for that window, whatever the gate says: pain locates it. Its position is read for that window only.
It is still inside the radius pre-filter, still not lodged, and alive unless ``include_dead``.

``include_dead`` skips only the alive requirement (the gate is the same): the salience sites that read a body lying in reach (grief, danger) pass it; every other
decision keeps the default, because the dead are never targets or threats.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List

from src.core.calendar import is_night
from src.engine.body_verdicts import perceives
from src.engine.cognition import SensoryFilter
from src.engine.domain_logic import SimulationDomainLogic
from src.engine.observed_acts import attacked_me_recently

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

DEFAULT_RADIUS = 10.0  # tiles: the outer bound of what a decision looks at (engineering; each site keeps its own radius)
DEFAULT_MAX_TARGETS = 5  # the saliency cap every decision site already used


def perceived_neighbours(
    subject: "EntityState",
    state: "AuthoritativeState",
    radius: float = DEFAULT_RADIUS,
    *,
    max_targets: int = DEFAULT_MAX_TARGETS,
    include_dead: bool = False,
) -> List["EntityState"]:
    """The bodies ``subject`` perceives within ``radius`` now, most salient first, at most ``max_targets``."""
    night = is_night(state.world_time)
    tick = state.tick
    seen = [
        (eid, other)
        for eid, other in SimulationDomainLogic.get_neighbor_view(state, subject, radius=radius)
        if _felt_hit(subject, other, tick, include_dead) or perceives(subject, other, night=night, tick=tick, include_dead=include_dead)
    ]
    return SensoryFilter.filter_saliency(subject, seen, max_targets=max_targets)


def _felt_hit(subject: "EntityState", other: "EntityState", tick: int, include_dead: bool) -> bool:
    """True when ``other`` hit ``subject`` within the hit window: the subject knows what hurt it and where the blow came from (the same lodged and alive rules as the gate)."""
    if other.navigation.lodged_in is not None or (not include_dead and not other.combat.alive):
        return False
    return attacked_me_recently(other, subject, tick)
