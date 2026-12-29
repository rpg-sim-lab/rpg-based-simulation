"""The end of a held flight: "I got away from X", written when the flight has ended well and not when it starts, so a caught body does not learn that
running works.

The brain's held flight names the bodies it runs from. When the brain's new choice stops naming one of them, and the deciding body lives and does not
perceive that one as dead, on it or coming for it, it got away from that one. Both writes go into the brain's own update: the FLED learning, and the
escape record observability turns into the ESCAPED end. No stored field.
"""
from __future__ import annotations

import sys
from dataclasses import replace
from functools import wraps
from typing import TYPE_CHECKING, Any, Callable, Tuple

from src.core.cognition_write import read_through_cognition
from src.core.decision_bids import ThreatStanding
from src.core.held_intent import HeldAction, SubjectKind
from src.core.updates import EntityUpdate
from src.domains.combat_engagement.learning_outcome import apply_fled_learning
from src.engine.decision.danger_reading import read_danger
from src.engine.perceived_neighbours import perceived_neighbours

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

# What a new choice may do with a fled body and still keep the pair unfinished: go on running from it, or turn and strike it.
_STILL_ABOUT_IT = (HeldAction.FLEE, HeldAction.STRIKE)


def _left_behind(entity: "EntityState", update: EntityUpdate) -> Tuple[int, ...]:
    """The bodies the held flight names and ``update``'s new choice does not. Empty when nothing was fled or the held intent is unchanged."""
    held = entity.task.held_intent
    if held is None or held.action is not HeldAction.FLEE or held.subject is None or held.subject.kind is not SubjectKind.BODY:
        return ()
    task = update.task
    if task is None or (task.held_intent_set is None and not task.held_intent_clear):
        return ()
    new = task.held_intent_set
    named: Tuple[int, ...] = ()
    if new is not None and new.action in _STILL_ABOUT_IT and new.subject is not None and new.subject.kind is SubjectKind.BODY:
        named = tuple(int(i) for i in new.subject.ids)
    return tuple(int(i) for i in held.subject.ids if int(i) not in named)


def with_flight_ended(state: "AuthoritativeState", entity: "EntityState", update: EntityUpdate) -> EntityUpdate:
    """``update`` with the memory and the escape record of each body the held flight got away from, else ``update`` as it is."""
    left = _left_behind(entity, update)
    if not left or not entity.combat.alive or not entity.lifecycle.active:
        return update
    on_me = {t.body.id for t in read_danger(entity, state).threats if t.standing in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING)}
    dead = {b.id for b in perceived_neighbours(entity, state, max_targets=sys.maxsize, include_dead=True) if not b.combat.alive}
    got_away = tuple(i for i in left if i not in on_me and i not in dead)
    if not got_away:
        return update
    # One property holding the tick and the ids together: compaction drops a property equal to the stored one, and the record stays stored.
    escape = {"tick": state.tick, "fled": list(got_away)}
    tagged = replace(update, property_updates={**update.property_updates, "combat_escape": escape})
    if (getattr(state, "feature_flags", None) or {}).get("ENABLE_COMBAT_ENGAGEMENT", "OFF") != "ON":
        return tagged
    base = read_through_cognition(entity.cognition, update)
    learned = apply_fled_learning(replace(entity, cognition=base), got_away, state.tick)
    return replace(tagged, cognition_bundle_set=learned)


def notes_flight_end(decide_intent: Callable[..., EntityUpdate]) -> Callable[..., EntityUpdate]:
    """Wraps the brain's one decision so every exit of it that ends a held flight well notes it (``with_flight_ended``)."""

    @wraps(decide_intent)
    def noted(state: "AuthoritativeState", entity: "EntityState", *args: Any, **kwargs: Any) -> EntityUpdate:
        return with_flight_ended(state, entity, decide_intent(state, entity, *args, **kwargs))

    return noted
