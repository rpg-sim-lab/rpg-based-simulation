"""Sleep, collapse, lodging and rest refusals of one run: typed events per transition and per-species counts read from the state.

TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING, slice 1. Read-only: nothing here reaches the state. The counts are taken from the state, not from the events, so a shed INFO
event does not change them. The closing tally is a WARNING event written whenever the recorder has this run's live header, zeros included; SURVIVAL mode and a full queue can
still drop it, so an ABSENT tally means unknown, never "nothing happened".

- asleep is the engine's ``sleep_debt.is_asleep``, read through the Kernel facade (a sleep, a rest in place or a rest at a bed), reported by action and place;
- ``ended_by``, first match: died; hit (the PRIOR body's ``last_hit_tick`` is ``prior.tick - 1``: a hit that took health wakes a sleeper on the tick after it, divergence 2.267);
  rested (debt below the wake line); hunger (the PRIOR body's hunger was pressing: the wake is
  decided on it, and the meal of the same tick takes it down); other;
- a death while asleep is a body that died and was asleep on the prior tick;
- the main sleep of a body's day is its longest sleep that started that day.

An awake rest (``REST_AWAKE``, ``awake_rest_ledger``) is not sleep: its own events and counts (``awake_rest_ticks|species|place``, ``awake_rest_ends|species|cause``) go into the same tally.
A refused awake rest is in ``rest_refused_at_start`` too; ``rest_refused`` names the action.

Limits:
- a sleep broken by a meal counts as two, so "longest" is the longest piece;
- a body first seen asleep has no start event and is left out of the longest sleep and the start hour;
- ``rest_refused_at_start`` counts only a REST refused at its first execution (``NO_BED_FREE``, which also covers "cannot pay"). A body that arrives at a full or unaffordable inn
  ends its project ``WAY_CLOSED`` with no code, and a claim refused at settlement (``lodging._refused``: the bed went to another claimant the same tick) carries none either:
  neither is counted, so this is not the number of times no bed was free.

Keys are the species, not the diet group of ``kind_group``: one group holds kinds that are active by night and kinds active by day.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

from src.core.calendar import TICKS_PER_DAY
from src.core.enums import ReasonCode
from src.core.species import species_of
from src.core.state import AuthoritativeState
from src.observability.awake_rest_ledger import AwakeRestLedger
from src.observability.events import SimulationEvent
from src.observability.run_ledger import LEDGER_LIVE_EVENT

SLEEP_TALLY_EVENT = "sleep_ledger_tally"
_SOURCE = "sleep_ledger"
_HOURS = 24


def _rules() -> Any:
    """The engine's sleep tests through the Kernel facade (imported when first used: the kernel imports the event recorder, which imports this module)."""
    from src.engine.kernel import Kernel  # noqa: PLC0415  (a top-level import would be a cycle)
    return Kernel.sleep_rules()


def _place(entity: Any) -> str:
    return "bed" if entity.navigation.lodged_in is not None else "ground"


class SleepLedger:
    """Per-run counters; every key is ``species|...`` (bounded by the species catalog)."""

    _live: bool = False
    _last_tick: Optional[int] = None
    _open: Dict[int, Tuple[int, int, str]] = {}  # entity id -> (start tick, start world time, species) of the sleep it is in (bounded: one per sleeping body)
    _main: Dict[Tuple[int, int], Tuple[int, int, str]] = {}  # (entity id, day) -> (ticks, start world time, species) of the longest sleep that started that day; grows by one entry per sleeping body and day
    _sleep_ticks: Dict[str, int] = {}  # species|action|place
    _counts: Dict[str, int] = {}  # measure|species or measure|species|detail

    @classmethod
    def reset_run_state(cls) -> None:
        """Forget every body and counter at run start (and in test teardown)."""
        cls._live = False
        cls._last_tick = None
        cls._open = {}
        cls._main = {}
        cls._sleep_ticks = {}
        cls._counts = {}
        AwakeRestLedger.reset_run_state()

    @classmethod
    def configure(cls, live: bool) -> None:
        """Whether the profile has an observability budget at all (False: the ledger stays silent)."""
        cls._live = live

    @classmethod
    def observe(cls, prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> List[SimulationEvent]:
        """Count one tick and return its transition events."""
        if not cls._live:
            return []
        cls._last_tick = current.tick
        rules = _rules()
        events: List[SimulationEvent] = []
        for eid, entity in current.entities.items():
            before = prior.entities.get(eid)
            if before is None or not before.combat.alive:
                continue
            events.extend(cls._body(entity, update, prior, current, rules))
        return events

    @staticmethod
    def _refused_action(update: Any, eid: int) -> Optional[str]:
        """The action of the body's act refused for want of a bed this tick, from the tick's rejection events; None when there is none."""
        rows = getattr(update, "rejection_events", ())
        return next((r.action_kind for r in rows if r.actor_id == eid and str(getattr(r.reason, "value", r.reason)) == ReasonCode.NO_BED_FREE.value), None)

    @classmethod
    def _awake_rest(cls, species: str, before: Any, entity: Any, current: AuthoritativeState, rules: Any) -> List[SimulationEvent]:
        eid = entity.id
        AwakeRestLedger.count_tick(entity, species, _place(entity), cls._bump)
        events: List[SimulationEvent] = []
        ended = AwakeRestLedger.ended(entity, before, current.tick, _place(before), rules[2])
        if ended is not None:
            cls._bump(f"awake_rest_ends|{species}|{ended['ended_by']}")
            events.append(cls._event("awake_rest_ended", current.tick, eid, ended))
        started = AwakeRestLedger.started(entity, before, current.tick, _place(entity))
        if started is not None:
            events.append(cls._event("awake_rest_started", current.tick, eid, started))
        return events

    @classmethod
    def _body(cls, entity: Any, update: Any, prior: AuthoritativeState, current: AuthoritativeState, rules: Any) -> List[SimulationEvent]:
        is_asleep, _, _, collapse_flag = rules
        eid = entity.id
        upd = (getattr(update, "entity_updates", None) or {}).get(eid)
        before = prior.entities[eid]
        species = species_of(entity)
        events: List[SimulationEvent] = []
        alive = entity.combat.alive
        was, now = is_asleep(before), alive and is_asleep(entity)
        nav = getattr(upd, "navigation", None)
        if nav is not None and nav.failure_reason == ReasonCode.NO_BED_FREE.value:
            cls._bump(f"rest_refused_at_start|{species}|{ReasonCode.NO_BED_FREE.value}")
            events.append(cls._event("rest_refused", current.tick, eid, {"reason": ReasonCode.NO_BED_FREE.value, "action": cls._refused_action(update, eid)}))
        events.extend(cls._lodging(eid, species, before, entity, current))
        events.extend(cls._awake_rest(species, before, entity, current, rules))
        if not alive:
            cls._bump(f"deaths|{species}")
            if was:
                cls._bump(f"deaths_asleep|{species}")
        if now:
            action = str(entity.task.payload.get("action"))
            key = f"{species}|{action}|{_place(entity)}"
            cls._sleep_ticks[key] = cls._sleep_ticks.get(key, 0) + 1
        if now and not was:
            cls._open[eid] = (current.tick, current.world_time, species)
            events.append(cls._event("sleep_started", current.tick, eid, {"action": entity.task.payload.get("action"), "place": _place(entity), "debt": entity.biological.sleep_debt}))
        if now and entity.task.payload.get(collapse_flag) and not (was and before.task.payload.get(collapse_flag)):
            cls._bump(f"collapses|{species}")
            events.append(cls._event("body_collapsed", current.tick, eid, {"debt": entity.biological.sleep_debt}))
        if was and not now:
            events.append(cls._ended(species, before, entity, current, rules))
        return events

    @classmethod
    def _ended(cls, species: str, before: Any, entity: Any, current: AuthoritativeState, rules: Any) -> SimulationEvent:
        _, is_rested_enough, hunger_is_pressing, _ = rules
        eid = entity.id
        if not entity.combat.alive:
            cause = "died"
        elif before.combat.last_hit_tick == current.tick - 2:   # the prior body's hit, one tick before the decision tick (current.tick - 1)
            cause = "hit"
        elif is_rested_enough(entity.biological.sleep_debt):
            cause = "rested"
        elif hunger_is_pressing(before.biological.hunger):
            cause = "hunger"
        else:
            cause = "other"
        cls._bump(f"wakes|{species}|{cause}")
        start = cls._open.pop(eid, None)
        ticks = current.tick - start[0] if start is not None else None   # None: asleep when first seen, so its length is unknown
        if ticks is not None and start is not None:
            cls._keep_longest(eid, species, ticks, start[1])
        return cls._event("sleep_ended", current.tick, eid, {"debt": entity.biological.sleep_debt, "ticks": ticks, "ended_by": cause})

    @classmethod
    def _keep_longest(cls, eid: int, species: str, ticks: int, start_time: int) -> None:
        key = (eid, start_time // TICKS_PER_DAY)
        if key not in cls._main or ticks > cls._main[key][0]:
            cls._main[key] = (ticks, start_time, species)

    @classmethod
    def _lodging(cls, eid: int, species: str, before: Any, entity: Any, current: AuthoritativeState) -> List[SimulationEvent]:
        was, now = before.navigation.lodged_in, entity.navigation.lodged_in
        if was == now:
            return []
        name, building_id = ("lodged", now) if now is not None else ("left_lodging", was)
        building = current.buildings.get(building_id)
        cls._bump(f"{name}|{species}")
        payload = {"building_id": building_id, "building_kind": getattr(building, "kind", None)}
        if name == "lodged":  # two literal calls: the emitted-event scan reads the names
            return [cls._event("lodged", current.tick, eid, payload)]
        return [cls._event("left_lodging", current.tick, eid, payload)]

    @classmethod
    def _bump(cls, key: str) -> None:
        cls._counts[key] = cls._counts.get(key, 0) + 1

    @classmethod
    def closing_event(cls, event_counts: Dict[str, int]) -> Optional[SimulationEvent]:
        """The tally, for a recorder that recorded this run's live header, zeros included."""
        return cls.tally_event() if cls._last_tick is not None and event_counts.get(LEDGER_LIVE_EVENT, 0) > 0 else None

    @classmethod
    def tally_event(cls) -> SimulationEvent:
        """Every counter with sorted keys, so two runs of one seed write the same bytes. A sleep still open at the end counts toward its day's longest."""
        main = dict(cls._main)
        for eid, (start_tick, start_time, species) in cls._open.items():
            key = (eid, start_time // TICKS_PER_DAY)
            ticks = (cls._last_tick or start_tick) - start_tick
            if key not in main or ticks > main[key][0]:
                main[key] = (ticks, start_time, species)
        longest: Dict[str, int] = {}
        hours: Dict[str, int] = {}
        for ticks, start_time, species in main.values():
            longest[species] = max(longest.get(species, 0), ticks)
            hour_key = f"{species}|{(start_time % TICKS_PER_DAY) * _HOURS // TICKS_PER_DAY}"
            hours[hour_key] = hours.get(hour_key, 0) + 1
        payload: Dict[str, Any] = {
            "sleep_ticks": dict(sorted(cls._sleep_ticks.items())), "counts": dict(sorted(cls._counts.items())),
            "longest_sleep_per_body_day": dict(sorted(longest.items())), "main_sleep_start_hour": dict(sorted(hours.items())),
        }
        return SimulationEvent(event_type=SLEEP_TALLY_EVENT, event_category="lifecycle", tick=cls._last_tick or 0, entity_id=None, severity="WARNING",
                               source_system=_SOURCE, message="", payload=payload, timestamp=time.time())

    @staticmethod
    def _event(event_type: str, tick: int, entity_id: int, payload: Dict[str, Any]) -> SimulationEvent:
        return SimulationEvent(event_type=event_type, event_category="lifecycle", tick=tick, entity_id=entity_id, severity="INFO",
                               source_system=_SOURCE, message="", payload=payload, timestamp=time.time())
