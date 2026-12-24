"""The one place that turns delivered simulation events into the day chronicle's death, birth and trade rows.

Pure: it reads the events it is handed and returns typed rows, holding no state and importing nothing from ``src/api``. The live day store
(``chronicle_store``) feeds it each delivered batch (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES).

Events read, all INFO:
- ``body_died`` (alive to dead, from the extractor whatever the shaper flags) and ``demographic_mortality`` (a living body removed) give a death;
- ``entity_killed`` (shaper, payload ``killer_id``) and ``combat_kill`` (the extractor's rollback, attribute ``killer_id``) give the killer of a death
  in the same batch; without one, the death's ``last_attacker_id`` stands in;
- ``demographic_birth`` gives a birth;
- ``shop_transaction`` gives a trade (``trade_executed`` is the same trade and is ignored).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Literal, Optional, Tuple

from src.core.calendar import TICKS_PER_DAY

RowKind = Literal["death", "birth", "trade"]
UNKNOWN_CAUSE = "unknown"

_DEATH_TYPES = frozenset({"body_died", "demographic_mortality"})
_KILL_TYPES = frozenset({"entity_killed", "combat_kill"})
_TRADE_SIDES = {"SHOP_BUY": "bought", "SHOP_SELL": "sold"}

OrdinalKey = Tuple[int, str, int]


@dataclass(frozen=True)
class ChronicleRow:
    """One line of a day: a death, a birth or a trade. ``key`` is an identity only; rows sort by ``(tick, seq)``.

    ``other_is_killer`` says a death's ``other_body_id`` came from a kill event (the attacker of the lethal hit), not the stand-in last attacker.
    """

    key: str
    day: int
    tick: int
    seq: int
    kind: RowKind
    body_id: int
    cause: Optional[str] = None
    other_body_id: Optional[int] = None
    hazard_kind: Optional[str] = None
    parent_ids: Tuple[int, ...] = ()
    source: Optional[str] = None
    side: Optional[str] = None
    other_is_killer: bool = False


@dataclass
class _Death:
    seq: int
    tick: int
    cause: Optional[str] = None
    killer: Optional[int] = None
    last_attacker: Optional[int] = None
    hazard_kind: Optional[str] = None


def _payload(event: Any) -> Dict[str, Any]:
    payload = getattr(event, "payload", None)
    return payload if isinstance(payload, dict) else {}


def _killer_of(event: Any) -> Optional[int]:
    killer = getattr(event, "killer_id", None)
    return killer if killer is not None else _payload(event).get("killer_id")


def _note_death(death: _Death, event: Any) -> None:
    if event.event_type in _KILL_TYPES:
        death.killer = death.killer if death.killer is not None else _killer_of(event)
        return
    payload = _payload(event)
    cause = payload.get("cause")
    if cause and (death.cause is None or death.cause == UNKNOWN_CAUSE):
        death.cause = str(cause)
    if death.last_attacker is None:
        death.last_attacker = payload.get("last_attacker_id")
    if death.hazard_kind is None:
        death.hazard_kind = payload.get("hazard_kind")


def _row(kind: RowKind, tick: int, seq: int, body_id: int, ordinals: Dict[OrdinalKey, int], **fields: Any) -> ChronicleRow:
    n = ordinals.get((tick, kind, body_id), 0)
    ordinals[(tick, kind, body_id)] = n + 1
    return ChronicleRow(key=f"{tick}:{kind}:{body_id}:{n}", day=tick // TICKS_PER_DAY, tick=tick, seq=seq, kind=kind, body_id=body_id, **fields)


def _death_row(death: _Death, body: int, ordinals: Dict[OrdinalKey, int]) -> ChronicleRow:
    killer_named = death.killer is not None
    other = death.killer if killer_named else death.last_attacker
    return _row("death", death.tick, death.seq, body, ordinals, cause=death.cause or UNKNOWN_CAUSE, other_body_id=other, hazard_kind=death.hazard_kind,
                other_is_killer=killer_named)


def _other_row(event: Any, tick: int, seq: int, body: int, ordinals: Dict[OrdinalKey, int]) -> Optional[ChronicleRow]:
    """A birth or trade row for the event, or None when it is neither."""
    payload = _payload(event)
    if event.event_type == "demographic_birth":
        return _row("birth", tick, seq, body, ordinals, parent_ids=tuple(payload.get("parent_ids") or ()), source=payload.get("source"))
    if event.event_type == "shop_transaction" and payload.get("kind") in _TRADE_SIDES:
        return _row("trade", tick, seq, body, ordinals, side=_TRADE_SIDES[payload["kind"]])
    return None


def chronicle_rows(events: Iterable[Any], seq_start: int = 0, ordinals: Optional[Dict[OrdinalKey, int]] = None) -> List[ChronicleRow]:
    """The rows of one delivered batch, in batch order.

    ``seq_start`` is the first position to use (a tick's second batch carries on from the first); ``ordinals`` counts rows already made per
    (tick, kind, body) and is updated in place so keys stay unique across a tick's batches. A body's death and its kill in one batch are one row.
    """
    ordinals = {} if ordinals is None else ordinals
    deaths: Dict[Tuple[int, int], _Death] = {}
    made: List[Any] = []
    seq = seq_start
    for event in events:
        body = getattr(event, "entity_id", None)
        if body is None:
            continue
        tick = int(event.tick)
        if event.event_type in _DEATH_TYPES or event.event_type in _KILL_TYPES:
            if (tick, body) not in deaths:
                deaths[(tick, body)] = _Death(seq=seq, tick=tick)
                made.append((tick, body))
                seq += 1
            _note_death(deaths[(tick, body)], event)
            continue
        row = _other_row(event, tick, seq, body, ordinals)
        if row is not None:
            made.append(row)
            seq += 1
    return [item if isinstance(item, ChronicleRow) else _death_row(deaths[item], item[1], ordinals) for item in made]
