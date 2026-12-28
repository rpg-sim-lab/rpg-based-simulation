"""One body asks another for news and is told of a place (the ``ask`` errand). Who can be asked, the ONE place a teller has for an asker, and what an asker hears this tick.

The teller stays passive: it decides nothing, pays nothing and is never written. ``KnownPlacesPhase`` is still the only writer of known places. Read-only, no RNG; no kind or role is named."""
from __future__ import annotations

import sys
from dataclasses import replace
from typing import Any, List, Optional, Set, Tuple

from src.content.curiosity_settings import curiosity_settings
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace, Told, known_place, known_places_of
from src.core.lodging_rules import is_lodged
from src.core.strategic import ErrandAct, ErrandBrief, body_target_id
from src.engine.perceived_neighbours import (
    DEFAULT_RADIUS,
    perceived_hostiles,
    perceived_neighbours,
)
from src.engine.sleep_debt import is_asleep
from src.engine.tile_distance import manhattan_tile_distance
from src.engine.understanding import can_understand
from src.strategy.errand import current_errand, found_gone, learned_since


def can_be_asked(teller: Any) -> bool:
    """Awake, not lodged and in no fight (a fight stays open until it has been quiet for ``fight_quiet_ticks``). Asked of the teller and of the asker.

    Perception already hides a lodger in both directions; the lodged test stays so this states the whole condition for any caller."""
    return not is_asleep(teller) and not is_lodged(teller) and teller.combat.fight_record is None


def _hostiles(state: Any, holder: Any) -> Set[int]:
    """The ids of the bodies ``holder`` perceives and holds as enemies. Relation rows are one-way, so a pair is asked from each side."""
    return {body.id for body in perceived_hostiles(holder, state, DEFAULT_RADIUS, max_targets=sys.maxsize)}


def willing_tellers(state: Any, asker: Any) -> List[Any]:
    """The bodies ``asker`` perceives now that it can ask: they understand each other, the asker does not hold it as enemy and the other can be asked.

    What the other holds against the asker is its own memory, which the asker cannot read when it chooses and walks; it shows only in the answer (``_answer``)."""
    seen = perceived_neighbours(asker, state, DEFAULT_RADIUS, max_targets=sys.maxsize)
    if not seen:
        return []
    hostile = _hostiles(state, asker)
    return [body for body in seen if body.id not in hostile and can_be_asked(body) and can_understand(asker, body)]


def willing_teller(state: Any, asker: Any, teller_id: int) -> Optional[Any]:
    """The one of ``willing_tellers`` with this id, or None."""
    return next((body for body in willing_tellers(state, asker) if body.id == teller_id), None)


def tell_candidate(teller: Any, asker: Any, classes: Tuple[str, ...], known_before: Tuple[str, ...] = ()) -> Optional[KnownPlace]:
    """PLACES ONLY: the one place of ``classes`` that ``teller`` would tell ``asker``, or None. Never a danger or any other news.

    A place the teller saw itself or knew from the start (never one it only heard of), that the asker does not know and would keep under its per-kind bound; the newest ``last_seen_tick`` first, then
    the id. Never one in ``known_before`` (what the asker knew when it set out: hearing it would not end the ask) nor one the asker's own errand ended as gone, while that ended record is held. Position and sign are the teller's, out of date or not; its refusals are its own and are not copied. Pure."""
    per_kind = perception_settings().known_places_per_kind
    held = [p for place_class in classes for p in known_places_of(asker, place_class)]
    passed_over = found_gone(asker).union(known_before)
    offered = [p for place_class in classes for p in known_places_of(teller, place_class) if p.told is None and p.place_id not in passed_over and known_place(asker, p.place_id) is None]
    for place in sorted(offered, key=lambda p: (-p.last_seen_tick, len(p.place_id), p.place_id)):
        newer = sum(1 for p in held if p.place_kind == place.place_kind and (p.last_seen_tick, p.place_id) > (place.last_seen_tick, place.place_id))
        if newer < per_kind:
            return replace(place, refusals=())
    return None


def talk_tiles() -> int:
    """How near an asker must be to hear: the number of the one ``ask`` row."""
    rows = [option for option in curiosity_settings().options if option.act == ErrandAct.ASK]
    if len(rows) != 1:
        raise ValueError(f"curiosity settings need exactly one {ErrandAct.ASK.value!r} option row, found {len(rows)}")
    return rows[0].talk_tiles


def teller_in_reach(state: Any, asker: Any, teller_id: int, tiles: int) -> Optional[Any]:
    """The willing teller with this id within ``tiles`` of an asker that can itself be asked, or None."""
    teller = willing_teller(state, asker, teller_id) if can_be_asked(asker) else None
    if teller is None or manhattan_tile_distance(asker.navigation.position, teller.navigation.position) > tiles:
        return None
    return teller


def will_answer(state: Any, teller: Any, asker: Any) -> bool:
    """The teller's own side, read at the answer: it does not hold the asker as enemy."""
    return asker.id not in _hostiles(state, teller)


def _teller_in_talk_reach(state: Any, asker: Any, teller_id: int) -> Optional[Any]:
    return teller_in_reach(state, asker, teller_id, talk_tiles())


def can_ask(state: Any, asker: Any, teller_id: int) -> bool:
    """True while the asker perceives that body and can ask it."""
    return willing_teller(state, asker, teller_id) is not None


def _answer(state: Any, teller: Any, asker: Any, brief: ErrandBrief) -> Optional[KnownPlace]:
    """What ``teller``, spoken to, tells ``asker`` for ``brief``, or None: nothing when it holds the asker as enemy, else its ``tell_candidate``."""
    if not will_answer(state, teller, asker):
        return None
    return tell_candidate(teller, asker, brief.classes, brief.known_before)


def nothing_to_tell(state: Any, asker: Any, teller_id: int, brief: ErrandBrief) -> bool:
    """True when the asker stands by that body, can ask it, and it tells nothing for the asker's ``brief``."""
    teller = _teller_in_talk_reach(state, asker, teller_id)
    return teller is not None and _answer(state, teller, asker, brief) is None


def heard_place(state: Any, asker: Any) -> Optional[KnownPlace]:
    """What ``asker`` is told this tick, with who and when; None unless its current errand is an ``ask`` that has learned nothing yet and it stands by a teller with a place for it (one place per ask)."""
    objective = current_errand(asker)
    if objective is None or objective.errand_act != ErrandAct.ASK.value or objective.target is None:
        return None
    brief = objective.errand_search
    if brief is None or state.tick >= brief.until_tick or learned_since(asker, brief):
        return None
    teller = _teller_in_talk_reach(state, asker, body_target_id(objective.target))
    place = None if teller is None else _answer(state, teller, asker, brief)
    return None if place is None or teller is None else replace(place, told=Told(teller.id, int(state.tick)))
