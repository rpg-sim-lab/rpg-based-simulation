"""Whether a body is already dead by what this tick has resolved so far (Bible ch02, A Kill Is Final Within The Tick).

A phase reads the tick-start state, which still says alive for a body an earlier phase killed. Each phase that would act for such a body asks here."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.engine.apply import ApplyPath

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.core.updates import EntityUpdate


def killed_this_tick(entity: EntityState, ent_upd: EntityUpdate | None) -> bool:
    """True when the update merged for this body earlier in the tick leaves it dead: the body with that update applied, by the one apply rule
    (``ApplyPath._apply_entity_update``, the call the actions pass makes for its working entities), is not alive or not active."""
    return left_dead(entity, applied_this_tick(entity, ent_upd))


def applied_this_tick(entity: EntityState, ent_upd: EntityUpdate | None) -> EntityState:
    """The body with the update merged for it earlier in the tick applied (by the one apply rule, ``ApplyPath._apply_entity_update``), or ``entity``
    itself when that update has no combat and no lifecycle part and so cannot change its health or liveness (the short-circuit that keeps the apply off
    almost every body). Its ``combat.hp`` is the health the body has left after the hits already resolved this tick: the opportunity attack of the
    body's own step is judged against it (TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-...)."""
    if ent_upd is None or (ent_upd.combat is None and ent_upd.lifecycle is None):
        return entity
    return ApplyPath._apply_entity_update(entity, ent_upd)


def left_dead(entity: EntityState, applied: EntityState) -> bool:
    """True when `applied` (the body with its merged update applied; `entity` itself when nothing was merged) is dead or inactive."""
    return applied is not entity and (not applied.combat.alive or not applied.lifecycle.active)
