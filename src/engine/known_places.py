"""The known-places writer (M1 item 4, slice S1; TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES; KNOW-05; designer ruling 5c5f5476).

A subject perceives the buildings, resource nodes and carcasses around it, and remembers them as typed ``KnownPlace`` records in ``SpatialMemory.known_places``. This module is the ONLY writer
and, in S1, nothing reads the memory but tests and inspection: no decision site moves (the readers are S2).

HARD (designer BLOCKER, the proof condition of S1): perceived places go to their OWN typed output, ``PerceivedPlaces``, read only by ``remember`` below. They never enter
``PerceptionModel.perceived_*``, ``perceived_neighbours`` or any set another reader walks, and nothing on this path draws a random number (places are static, so a deterministic gate is enough:
``PerceptionGate.can_perceive`` has no RNG). A static allowlist test (tests/architecture/test_perceived_places_have_one_reader.py) pins the reading side.

What it does, per tick, for every active, alive, not-lodged subject:
  * PERCEPTION, on the subject's place-perception cadence (``(tick + entity id) % place_perception_every_ticks == 0``, data): every building, node and carcass within ``DEFAULT_RADIUS`` tiles that
    the sense gate admits against the kind's signals (``place_signals`` in data: visibility, scent).
  * ARRIVAL, every tick: the building at (or orthogonally beside) the subject's tile, and the node and carcass on it, are perceived whatever the cadence (spec 2: "written on arrival").
A re-sight replaces the record. The memory keeps the ``known_places_per_kind`` (K, data) most recent per ``place_kind``, ties broken by ``place_id``. It is always on: it does not depend on
``ENABLE_MEMORY_UPDATE``.

``seen_state`` is observable only (spec 6): open, the actions the kind serves, whether work is declared, whether food shows. Never a purse, a price, a pay or a remaining yield.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.content.perception_settings import PerceptionSettings, perception_settings
from src.core.calendar import is_night
from src.core.cognition import KnownPlace, PlaceSign, SpatialMemory
from src.content.home_range import keeps_a_home
from src.core.items import food_class
from src.core.species import species_of

CLASS_BUILDING = "building"
CLASS_NODE = "resource_node"
CLASS_CARCASS = "carcass"
# The engine modules (spatial query, building services, serves, the perception gate and the neighbour query) are imported inside the functions that use them: this module is imported by
# the compiler and by births, and those engine modules import them back (a circular import at load otherwise).
KIND_CARCASS = "carcass"  # the prefix of a carcass's place_kind: `carcass:<kind of the dead body>` (rpg-designer, M1 item 4 S1: a carcass keys on the dead body's kind, like a node on its kind; K applies per key)
UNKNOWN_BODY_KIND = "unknown"  # a corpse whose dead entity is no longer in the state


@dataclass(frozen=True, slots=True)
class PerceivedPlaces:
    """The places one subject perceived on one tick: the writer's own typed output, read only by ``remember``. Nothing else reads it."""
    places: Tuple[KnownPlace, ...] = ()


def place_due(entity_id: int, tick: int, every: int) -> bool:
    """True when this subject perceives places on this tick: deterministic, offset by the entity id so the load spreads, no RNG."""
    return (tick + entity_id) % every == 0


def carcass_kind(state: Any, corpse: Any) -> str:
    """A carcass's place_kind: ``carcass:<kind of the dead body>``, the species the dead entity had (read from the entity the corpse names; ``carcass:unknown`` if it is gone). Not whether the subject can eat it:
    usability is a reader's filter (S2a)."""
    dead = state.entities.get(corpse.original_entity_id)
    return f"{KIND_CARCASS}:{species_of(dead) if dead is not None else UNKNOWN_BODY_KIND}"


def building_sign(building: Any, settings: PerceptionSettings) -> PlaceSign:
    """The sign at a building's door from declared state only: functional, the actions its kind serves, a declared shift, and whether food shows."""
    from src.engine.building_services import SERVICE_KINDS, offers_work
    serves = tuple(sorted(action for action, kinds in SERVICE_KINDS.items() if building.kind in kinds))
    declared = settings.place_signals[CLASS_BUILDING]["food_visible"]
    food = bool(declared) if declared is not None else "EAT" in serves
    return PlaceSign(open=bool(building.functional), serves=serves, work_offered=bool(offers_work(building)), food_visible=food)


def node_sign(node: Any, settings: PerceptionSettings) -> PlaceSign:
    """A node shows whether the item it yields is food, from the item's content. Its remaining yield is NOT part of the sign (read on arrival, S2)."""
    declared = settings.place_signals[CLASS_NODE]["food_visible"]
    food = bool(declared) if declared is not None else food_class(node.yields_item) is not None
    return PlaceSign(open=True, food_visible=food)


def carcass_sign(settings: PerceptionSettings) -> PlaceSign:
    declared = settings.place_signals[CLASS_CARCASS]["food_visible"]
    return PlaceSign(open=True, food_visible=bool(declared))


def _signals(settings: PerceptionSettings, place_class: str) -> Dict[str, str]:
    sig = settings.place_signals[place_class]
    out = {"visibility": sig["visibility"]}
    if "scent" in sig:
        out["scent"] = sig["scent"]
    return out


def _candidates(state: Any, subject: Any, settings: PerceptionSettings) -> Iterable[Tuple[str, KnownPlace]]:
    """Every place within the radius, as (place_class, record) in a fixed order: buildings by id, nodes by id, carcasses by id."""
    from src.engine.perceived_neighbours import DEFAULT_RADIUS
    from src.engine.spatial_query import SpatialQueryService
    px, py = subject.navigation.position
    tick = int(state.tick)
    for bid in sorted(state.buildings):
        b = state.buildings[bid]
        if abs(b.position[0] - px) <= DEFAULT_RADIUS and abs(b.position[1] - py) <= DEFAULT_RADIUS:
            yield CLASS_BUILDING, KnownPlace(f"building:{b.id}", b.kind, (float(b.position[0]), float(b.position[1])), tick, building_sign(b, settings))
    for nid in sorted(SpatialQueryService.get_nodes_near(state, (px, py), DEFAULT_RADIUS)):
        n = state.resource_nodes[nid]
        yield CLASS_NODE, KnownPlace(f"node:{n.id}", n.kind, (float(n.position[0]), float(n.position[1])), tick, node_sign(n, settings))
    for cid in sorted(state.corpses):
        c = state.corpses[cid]
        if abs(c.position[0] - px) <= DEFAULT_RADIUS and abs(c.position[1] - py) <= DEFAULT_RADIUS:
            yield CLASS_CARCASS, KnownPlace(f"carcass:{c.id}", carcass_kind(state, c), (float(c.position[0]), float(c.position[1])), tick, carcass_sign(settings))


def perceive_places(state: Any, subject: Any, settings: Optional[PerceptionSettings] = None) -> PerceivedPlaces:
    """The places ``subject`` perceives now through the sense gate: within the radius, against the kind's signals, by the subject's own senses. A lodger perceives none (the same rule as bodies).
    Deterministic and RNG-free. Read-only."""
    from src.engine.behavior_consumers import get_perception_gate
    settings = settings or perception_settings()
    if subject.navigation.lodged_in is not None:
        return PerceivedPlaces()
    gate = get_perception_gate()
    night = is_night(state.world_time)
    px, py = subject.navigation.position
    seen: List[KnownPlace] = []
    for place_class, place in _candidates(state, subject, settings):
        dist = abs(place.position[0] - px) + abs(place.position[1] - py)
        reach = max(abs(place.position[0] - px), abs(place.position[1] - py))
        try:
            ok = bool(gate.can_perceive(subject, _signals(settings, place_class), {"distance": float(dist), "reach": float(reach), "night": night}).perceived)
        except Exception:  # noqa: BLE001 - a gate error is not perception (PERC-02); it is not swallowed silently
            import logging
            logging.getLogger(__name__).error("place perception gate error: entity %s toward %s", subject.id, place.place_id, exc_info=True)
            ok = False
        if ok:
            seen.append(place)
    return PerceivedPlaces(tuple(seen))


def arrival_places(state: Any, subject: Any, settings: Optional[PerceptionSettings] = None) -> PerceivedPlaces:
    """The places the subject has arrived at, whatever the cadence: the building at its tile or orthogonally beside it, and the node and carcass on its tile. Indexed lookups, no scan."""
    from src.engine.spatial_query import SpatialQueryService
    settings = settings or perception_settings()
    if subject.navigation.lodged_in is not None:
        return PerceivedPlaces()
    x, y = float(subject.navigation.position[0]), float(subject.navigation.position[1])
    tick = int(state.tick)
    found: List[KnownPlace] = []
    ix, iy = int(x), int(y)
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        b = SpatialQueryService.get_building_at(state, (ix + dx, iy + dy))
        if b is not None:
            found.append(KnownPlace(f"building:{b.id}", b.kind, (float(b.position[0]), float(b.position[1])), tick, building_sign(b, settings)))
    n = SpatialQueryService.get_node_at(state, (x, y))
    if n is not None:
        found.append(KnownPlace(f"node:{n.id}", n.kind, (float(n.position[0]), float(n.position[1])), tick, node_sign(n, settings)))
    c = SpatialQueryService.get_corpse_at(state, (x, y))
    if c is not None:
        found.append(KnownPlace(f"carcass:{c.id}", carcass_kind(state, c), (float(c.position[0]), float(c.position[1])), tick, carcass_sign(settings)))
    return PerceivedPlaces(tuple(found))


def remember(spatial: SpatialMemory, perceived: PerceivedPlaces, per_kind: int) -> SpatialMemory:
    """``spatial`` with ``perceived`` written in: a re-sight replaces the record; each ``place_kind`` keeps its ``per_kind`` most recent (the oldest ``last_seen_tick`` goes first, ties by
    ``place_id``). Pure: returns ``spatial`` itself when nothing changes."""
    if not perceived.places:
        return spatial
    merged = dict(spatial.known_places)
    changed = False
    unknown_carcass = f"{KIND_CARCASS}:{UNKNOWN_BODY_KIND}"
    for place in perceived.places:
        # One entry per place_id whatever key it was filed under (the mapping is keyed by place_id, so a re-sight under another key REPLACES the entry). A carcass re-read as `unknown` (its dead entity
        # was removed since) keeps the first known kind, so the same body is never moved to the `unknown` bucket.
        old = merged.get(place.place_id)
        if old is not None and place.place_kind == unknown_carcass and old.place_kind != unknown_carcass:
            place = replace(place, place_kind=old.place_kind)
        if old != place:
            merged[place.place_id] = place
            changed = True
    if not changed:
        return spatial
    by_kind: Dict[str, List[KnownPlace]] = {}
    for place in merged.values():
        by_kind.setdefault(place.place_kind, []).append(place)
    for kind_places in by_kind.values():
        if len(kind_places) > per_kind:
            kind_places.sort(key=lambda p: (p.last_seen_tick, p.place_id))
            for dropped in kind_places[: len(kind_places) - per_kind]:
                del merged[dropped.place_id]
    return replace(spatial, known_places=merged)


def remember_all(spatial: SpatialMemory, places: Iterable[KnownPlace], per_kind: int) -> SpatialMemory:
    """``remember`` for a list of places already built (starting knowledge, a newborn's birth settlement)."""
    return remember(spatial, PerceivedPlaces(tuple(places)), per_kind)


def _building_place(b: Any, tick: int, settings: PerceptionSettings) -> KnownPlace:
    return KnownPlace(f"building:{b.id}", b.kind, (float(b.position[0]), float(b.position[1])), tick, building_sign(b, settings))


class UndeclaredRegionTypeError(ValueError):
    """A trading body was placed in a region whose type ``settlement_region_types`` does not declare (data/content/perception/perception_settings.yaml): the file must say whether it is a settlement."""


def _is_settlement(region: Any, settings: PerceptionSettings) -> bool:
    try:
        return settings.settlement_region_types[str(region.kind).upper()]
    except KeyError:
        raise UndeclaredRegionTypeError(
            f"region {region.id!r} has type {region.kind!r}, which settlement_region_types in data/content/perception/perception_settings.yaml does not declare "
            f"(declared: {sorted(settings.settlement_region_types)}); declare it true or false") from None


def starting_places(state: Any, entity: Any, settings: Optional[PerceptionSettings] = None) -> Tuple[KnownPlace, ...]:
    """What a subject knows at the start (spec 5, owner Q3(a)), and nothing else: as seen at ``state.tick``.
      * a subject that keeps coin and trades (``keeps_coin``: the property by which buildings serve it) placed in a region whose TYPE is declared a settlement in data
        (``settlement_region_types``: rpg-designer ruling (c), the designer's reading of owner Q3(a)) knows every building of that region, however far; anywhere else it knows no building at the
        start and its first perception tick fills in what it sees. A region type the table does not declare is a loud error (``UndeclaredRegionTypeError``), never a default;
      * a subject whose kind keeps a home (``keeps_a_home``) and holds a home position knows the food places (a node or building whose sign shows food) within ``DEFAULT_RADIUS``
        tiles of its home (``home_food_radius_tiles``, data, default 10: S1 has no declared range radius, the tiles table is item 6 R1), and only a food place THIS subject can use (rpg-designer Q1(i):
        a node whose yield is in its diet; a paid food building only when it keeps coin and its diet takes a prepared meal).
    The same function serves t0 bodies (the compiler) and newborns (births, at the birth tick). Read-only, no RNG."""
    from src.engine.appraisal import can_eat_item, can_use_inn_meal
    from src.engine.serves import keeps_coin
    from src.engine.spatial_query import SpatialQueryService
    settings = settings or perception_settings()
    reach = float(settings.home_food_radius_tiles)
    tick = int(state.tick)
    found: List[KnownPlace] = []
    pos = entity.navigation.position
    if keeps_coin(entity):
        region = SpatialQueryService.get_region_at(state, pos)
        if region is not None and _is_settlement(region, settings):
            for bid in sorted(state.buildings):
                building_region = SpatialQueryService.get_building_region(state, bid)
                if building_region is not None and building_region.id == region.id:
                    found.append(_building_place(state.buildings[bid], tick, settings))
    home = entity.navigation.home_position
    if home is not None and keeps_a_home(species_of(entity)):
        hx, hy = home
        # rpg-designer Q1(i): a food place counts only if THIS subject can use it. A paid food building (an inn) needs a body that keeps coin AND whose diet takes a prepared meal (the purse amount
        # stays an arrival read); a node needs a yield in the subject's diet. The perception writer is unchanged (it records everything seen); the same filter at choice time is S2a's.
        spends = keeps_coin(entity) and can_use_inn_meal(entity)
        for bid in sorted(state.buildings):
            b = state.buildings[bid]
            if abs(b.position[0] - hx) <= reach and abs(b.position[1] - hy) <= reach and spends and building_sign(b, settings).food_visible:
                found.append(_building_place(b, tick, settings))
        for nid in sorted(SpatialQueryService.get_nodes_near(state, (hx, hy), reach)):
            n = state.resource_nodes[nid]
            if node_sign(n, settings).food_visible and can_eat_item(entity, n.yields_item):
                found.append(KnownPlace(f"node:{n.id}", n.kind, (float(n.position[0]), float(n.position[1])), tick, node_sign(n, settings)))
    return tuple(found)


def with_known_places(entity: Any, places: Iterable[KnownPlace], per_kind: int) -> Any:
    """``entity`` with ``places`` written into its spatial memory (bounded per kind)."""
    spatial = remember_all(entity.cognition.memory.spatial, places, per_kind)
    if spatial is entity.cognition.memory.spatial:
        return entity
    memory = replace(entity.cognition.memory, spatial=spatial)
    return replace(entity, cognition=replace(entity.cognition, memory=memory))


def with_starting_knowledge(state: Any, entity_ids: Optional[Iterable[int]] = None) -> Any:
    """``state`` with each listed entity (default: every active, alive one) holding its starting known places. Used once, at the end of a world compile, before the fingerprint."""
    settings = perception_settings()
    ids = sorted(state.entities) if entity_ids is None else sorted(entity_ids)
    entities = dict(state.entities)
    for eid in ids:
        e = entities[eid]
        if not (e.lifecycle.active and e.combat.alive):
            continue
        entities[eid] = with_known_places(e, starting_places(state, e, settings), settings.known_places_per_kind)
    return replace(state, entities=entities)


class KnownPlacesPhase:
    """The engine phase that writes each subject's known places, staged as a typed cognition write (the ``MemoryUpdatePhase.apply`` shape: read through any cognition an earlier phase staged
    this tick, then replace). Always on."""

    @staticmethod
    def apply(state: Any, update: Any) -> Any:
        from src.core.cognition_write import read_through_cognition
        from src.core.updates import EntityUpdate

        settings = perception_settings()
        every, per_kind = settings.place_perception_every_ticks, settings.known_places_per_kind
        tick = int(state.tick)
        new_updates = dict(update.entity_updates)
        for e in state.entities.values():
            if not (e.lifecycle.active and e.combat.alive):
                continue
            perceived: List[KnownPlace] = list(arrival_places(state, e, settings).places)
            if place_due(e.id, tick, every):
                perceived.extend(perceive_places(state, e, settings).places)
            if not perceived:
                continue
            existing = new_updates.get(e.id)
            base = read_through_cognition(e.cognition, existing)
            new_spatial = remember_all(base.memory.spatial, perceived, per_kind)
            if new_spatial is base.memory.spatial:
                continue
            new_cognition = replace(base, memory=replace(base.memory, spatial=new_spatial))
            new_updates[e.id] = replace(existing or EntityUpdate(entity_id=e.id), cognition_bundle_set=new_cognition)
        return replace(update, entity_updates=new_updates)
