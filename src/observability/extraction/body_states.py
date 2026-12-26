"""``body_state_entered`` and ``body_state_left``: a body took on or shed a state that has a row (``src.content.body_states``).

Read from every body's prior and current state by the all-bodies pass, because a passive heal or a starving drain leaves no ``EntityUpdate``. Reads only."""
from __future__ import annotations

from typing import Any

from src.ai.goals.kind_group import kind_group
from src.content.body_states import body_state_rows
from src.observability.events import SimulationEvent
from src.observability.extraction.context import ExtractContext

_SOURCE = "event_extractor"


def _kinds(entity: Any) -> set[str]:
    """The kinds of the status effects a body (or a test stand-in) carries."""
    effects = getattr(getattr(entity, "combat", None), "status_effects", ())
    return {effect.kind for effect in effects}


def body_state_events(ctx: ExtractContext, eid: int, entity: Any, prior_ent: Any) -> list[SimulationEvent]:
    """One event per state entered or left since the prior state (a body that just appeared held none before)."""
    now, before = _kinds(entity), _kinds(prior_ent)
    if now == before:
        return []
    rows = {row.id for row in body_state_rows()}
    changes = [("body_state_entered", kind) for kind in sorted((now - before) & rows)] + [("body_state_left", kind) for kind in sorted((before - now) & rows)]
    return [SimulationEvent(event_type=event_type, event_category="lifecycle", tick=ctx.tick, entity_id=eid, severity="INFO", source_system=_SOURCE, message="",
                            payload={"kind": entity.kind, "kind_group": kind_group(entity), "state": state})
            for event_type, state in changes]
