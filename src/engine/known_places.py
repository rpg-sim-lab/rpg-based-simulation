"""The known-places writer (M1 item 4, slice S1; TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES; KNOW-05; designer ruling 5c5f5476).

A subject perceives the buildings, resource nodes and carcasses around it, and remembers them as typed ``KnownPlace`` records in ``SpatialMemory.known_places``. This module is the ONLY writer
and, in S1, nothing reads the memory but tests and inspection: no decision site moves (the readers are S2).

HARD (designer BLOCKER, the proof condition of S1): perceived places go to their OWN typed output, ``PerceivedPlaces``, read only by ``remember`` below. They never enter
``perceived_neighbours`` or any set another reader walks, and nothing on this path draws a random number (places are static, so a deterministic gate is enough:
``PerceptionGate.can_perceive`` has no RNG). A static allowlist test (tests/architecture/test_perceived_places_have_one_reader.py) pins the reading side.

What it does, per tick, for every active, alive, not-lodged subject:
  * PERCEPTION, on the subject's place-perception cadence (``(tick + entity id) % place_perception_every_ticks == 0``, data): every building, node and carcass within ``DEFAULT_RADIUS`` tiles that
    the sense gate admits against the kind's signals (``place_signals`` in data: visibility, scent).
  * ARRIVAL, every tick: the building at (or orthogonally beside) the subject's tile, and the node and carcass on it, are perceived whatever the cadence (spec 2: "written on arrival").
A re-sight replaces the record. The memory keeps the ``known_places_per_kind`` (K, data) most recent per ``place_kind``, ties broken by ``place_id``. It is always on: it does not depend on
any feature flag.

``seen_state`` is observable only (spec 6): open, the actions the kind serves, whether work is declared, whether food shows. Never a purse, a price, a pay or a remaining yield.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from src.content.home_range import keeps_a_home
from src.content.perception_settings import PerceptionSettings, perception_settings
from src.content_semantics.faction import (
    get_faction_id_str,
    get_faction_semantics_service,
)
from src.core.arrival import has_arrived
from src.core.calendar import is_night
from src.core.cognition import (  # noqa: F401  (the readers moved to src.core.cognition; re-exported here)
    CLASS_BUILDING,
    CLASS_CARCASS,
    CLASS_NODE,
    PLACE_ID_PREFIX,
    PREY_SIGHTING_ID,
    KnownPlace,
    PlaceSign,
    RefusalPurpose,
    SpatialMemory,
    known_place,
    known_places_of,
)
from src.core.cognition_write import read_through_cognition
from src.core.guild_state import is_guild_hall
from src.core.items import food_class, food_hunger_recovery
from src.core.species import species_of
from src.core.state import PlaceKind
from src.core.updates import EntityUpdate
from src.engine.appraisal import (
    can_eat_item,
    can_use_inn_meal,
    first_meal,
    get_kind_properties,
    refuses_body_kind,
)
from src.engine.behavior_consumers import get_perception_gate
from src.engine.building_services import SERVICE_KINDS, offers_work
from src.engine.carcass import CORPSE_ID_BASE, body_meat
from src.engine.huntable_prey import hungry_enough_to_hunt, huntable_prey
from src.engine.news import heard_place
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.perception_signals import body_presence_signals
from src.engine.search_cells import (
    area_tiers,
    cell_of,
    hunger_project_active,
    is_partial_mark,
    looking_regions,
    marks_for,
    walks_cells,
    with_marks,
)
from src.engine.serves import controlling_faction, keeps_coin, sign_serves
from src.engine.spatial_query import SpatialQueryService
from src.engine.tile_distance import manhattan_tile_distance
from src.strategy.errand import walking_errand

logger = logging.getLogger(__name__)

# births.py and worldbuilding/compiler.py import this module inside their functions. On the module-level import graph neither is a cycle any more (the path ran through engine.cognition,
# which no longer holds the saliency filter); the imports have not been moved up.
KIND_CARCASS = "carcass"  # the prefix of a carcass's place_kind: `carcass:<kind of the dead body>` (rpg-designer, M1 item 4 S1: a carcass keys on the dead body's kind, like a node on its kind; K applies per key)
RAW_MEAT_ITEM = "raw_meat"  # what a meat-eating kind leaves on its body (src/engine/carcass.py RAW_MEAT_ITEM; docs/mechanics/03_economic_laws.md 3.2)
UNKNOWN_BODY_KIND = "unknown"  # a corpse whose dead entity is no longer in the state
SEARCH_PREY = "living_prey"  # the one thing a food search looks for that is no place: game on the hoof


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


def building_sign(state: Any, building: Any, settings: PerceptionSettings) -> PlaceSign:
    """The sign at a building's door: functional, the actions its kind serves, a declared shift, whether food shows, and the faction that controls its tile now. The one writer of ``PlaceSign.holder``."""
    serves = tuple(sorted(action for action, kinds in SERVICE_KINDS.items() if building.kind in kinds))
    declared = settings.place_signals[CLASS_BUILDING]["food_visible"]
    food = bool(declared) if declared is not None else "EAT" in serves
    return PlaceSign(open=bool(building.functional), serves=serves, work_offered=bool(offers_work(building)), food_visible=food, holder=controlling_faction(state, building.position))


def node_sign(node: Any, settings: PerceptionSettings) -> PlaceSign:
    """What shows of a node from outside (owner yes 7486914370 / 7486927187): ``open`` is whether it is harvestable NOW (charges left and not cooling down: the test the readers use), and ``food_visible`` is whether
    FOOD shows: the item it yields is food AND it is open. Whether it shows, never how much: the sign holds no count. A re-sight after regrowth writes ``open`` back to true."""
    declared = settings.place_signals[CLASS_NODE]["food_visible"]
    is_food = bool(declared) if declared is not None else food_class(node.yields_item) is not None
    harvestable = node.remaining_charges > 0 and node.cooldown_remaining <= 0
    return PlaceSign(open=harvestable, food_visible=is_food and harvestable)


def carcass_sign(settings: PerceptionSettings, corpse: Any, body: Any) -> PlaceSign:
    """A carcass as ``body`` sees it: food shows when the class declares it AND the carcass holds at least one item THIS body can eat (``first_meal``, the meal's own diet test). The sign is written by and for
    one seeing body; which item it is is not recorded. It is open to any body. Whether food shows, never how much."""
    declared = settings.place_signals[CLASS_CARCASS]["food_visible"]
    return PlaceSign(open=True, food_visible=bool(declared) and first_meal(body, corpse.items) is not None)


def _signals(settings: PerceptionSettings, place_class: str, food: bool = False) -> Dict[str, str]:
    """What a place of ``place_class`` gives off. ``food`` is True for a node whose yield is food (``food_hunger_recovery > 0``): then the declared ``food_scent`` is its scent (an ore node stays scentless).
    ``SEARCH_PREY`` is no place: living game gives off what a still small living body does."""
    if place_class == SEARCH_PREY:
        return {"visibility": settings.size_visibility["small"], **body_presence_signals()}
    sig = settings.place_signals[place_class]
    out = {"visibility": sig["visibility"]}
    if "scent" in sig:
        out["scent"] = sig["scent"]
    if food and "food_scent" in sig:
        out["scent"] = sig["food_scent"]
    return out


def _gives_food_scent(state: Any, place_class: str, place: KnownPlace) -> bool:
    """True for a node place whose yield is food (read from the live node by id: a node never changes its item)."""
    if place_class != CLASS_NODE:
        return False
    node = state.resource_nodes.get(int(place.place_id.split(":", 1)[1]))
    return node is not None and food_hunger_recovery(node.yields_item) > 0.0


def _candidates(state: Any, subject: Any, settings: PerceptionSettings) -> Iterable[Tuple[str, KnownPlace]]:
    """Every place within the radius, as (place_class, record) in a fixed order: buildings by id, nodes by id, carcasses by id."""
    px, py = subject.navigation.position
    tick = int(state.tick)
    for bid in sorted(state.buildings):
        b = state.buildings[bid]
        if abs(b.position[0] - px) <= DEFAULT_RADIUS and abs(b.position[1] - py) <= DEFAULT_RADIUS:
            yield CLASS_BUILDING, _building_place(state, b, tick, settings)
    for nid in sorted(SpatialQueryService.get_nodes_near(state, (px, py), DEFAULT_RADIUS)):
        n = state.resource_nodes[nid]
        yield CLASS_NODE, KnownPlace(f"node:{n.id}", n.kind, (float(n.position[0]), float(n.position[1])), tick, node_sign(n, settings))
    for cid in sorted(state.corpses):
        c = state.corpses[cid]
        if abs(c.position[0] - px) <= DEFAULT_RADIUS and abs(c.position[1] - py) <= DEFAULT_RADIUS:
            yield CLASS_CARCASS, KnownPlace(f"carcass:{c.id}", carcass_kind(state, c), (float(c.position[0]), float(c.position[1])), tick, carcass_sign(settings, c, subject))


def perceive_places(state: Any, subject: Any, settings: Optional[PerceptionSettings] = None) -> PerceivedPlaces:
    """The places ``subject`` perceives now through the sense gate: within the radius, against the kind's signals, by the subject's own senses. A lodger perceives none (the same rule as bodies).
    Deterministic and RNG-free. Read-only."""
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
            ok = bool(gate.can_perceive(subject, _signals(settings, place_class, _gives_food_scent(state, place_class, place)), {"distance": float(dist), "reach": float(reach), "night": night}).perceived)
        except Exception:  # noqa: BLE001 - a gate error is not perception (PERC-02); it is not swallowed silently
            logger.error("place perception gate error: entity %s toward %s", subject.id, place.place_id, exc_info=True)
            ok = False
        if ok:
            seen.append(place)
    return PerceivedPlaces(tuple(seen))


def _diet_place_classes(subject: Any) -> Tuple[str, ...]:
    """The food place classes in the subject's own diet: ``plant`` -> nodes, ``meat`` -> carcasses, ``prepared`` -> buildings; a declared-nothing diet (undeclared) takes all three. A body with no kind has none."""
    species = species_of(subject)
    if not species:
        return ()
    _, body = get_kind_properties(species)
    diet = None if body is None else body.diet
    by_food_class = (("plant", CLASS_NODE), ("meat", CLASS_CARCASS), ("prepared", CLASS_BUILDING))
    return tuple(cls for food, cls in by_food_class if diet is None or food in diet)


PROBE_OK = "ok"
PROBE_TOO_DARK = "too_dark"
PROBE_NONE_SEARCHABLE = "none_searchable"
PROBE_NIGHT = "night"


def _class_perceived(subject: Any, settings: PerceptionSettings, place_class: str, night: bool, within: Optional[float] = None) -> bool:
    """One live-gate call: does the body perceive a place of ``place_class`` at distance ``search_cell_tiles + search_mark_tiles`` (the worst case of a mark: the far corner of a cell marked from the mark distance)?
    A gate error is not perception (PERC-02): logged, never swallowed silently, and counted as not perceived."""
    reach = float(settings.search_cell_tiles) + float(settings.search_mark_tiles) if within is None else float(within)
    return _probe_gate(subject, _signals(settings, place_class, place_class == CLASS_NODE), reach, night, place_class)


def _probe_gate(subject: Any, signals: Dict[str, str], reach: float, night: bool, what: str) -> bool:
    """One live-gate call at ``reach``; a gate error is logged and counted as not perceived."""
    try:
        return bool(get_perception_gate().can_perceive(subject, signals, {"distance": reach, "reach": reach, "night": night}).perceived)
    except Exception:  # noqa: BLE001 - PERC-02: an error is not perception, and it is not swallowed silently
        logger.error("place perception probe gate error: entity %s toward %s", subject.id, what, exc_info=True)
        return False


def _vein_perceived(state: Any, subject: Any, settings: PerceptionSettings) -> bool:
    """True when a node with no food scent (an ore vein) is perceived at a mark's worst-case distance."""
    reach = float(settings.search_cell_tiles) + float(settings.search_mark_tiles)
    return _probe_gate(subject, _signals(settings, CLASS_NODE, False), reach, is_night(state.world_time), "a scentless node")


def searchable_classes(subject: Any, settings: PerceptionSettings) -> Tuple[str, ...]:
    """The food place classes of the body's own diet that it can SEARCH for (designer ruling iv): the gate perceives the class at ``search_cell_tiles + search_mark_tiles`` with ``night=False``. A class the body's senses never
    reach at that distance by day (a smell-low kind and a carcass) is not searchable: the search is not asked to find it, and a miss of it is not a defect. A body with no kind has none. Read-only, no RNG."""
    return tuple(cls for cls in _diet_place_classes(subject) if _class_perceived(subject, settings, cls, False))


def non_searchable_pairs(subject: Any, settings: PerceptionSettings) -> Tuple[Tuple[str, str], ...]:
    """The (kind, class) pairs of the body's diet that are not searchable, for the observer's info table (``normal_humanoid``-style: ``human: carcass not searchable``). Read-only."""
    found = set(searchable_classes(subject, settings))
    return tuple((species_of(subject), cls) for cls in _diet_place_classes(subject) if cls not in found)


def search_probe(state: Any, subject: Any, settings: PerceptionSettings, extra_classes: Tuple[str, ...] = (), living_prey: bool = False) -> str:
    """The perception probe (designer rulings, S2a night ruling and iv): ``PROBE_OK`` when every SEARCHABLE class of the body's diet is perceived at side + mark under the live conditions (the current night flag), ``PROBE_TOO_DARK``
    when a searchable class passes by day but fails now (the typed SEARCH close TOO_DARK; it reopens at dawn or for a body with night vision or smell), ``PROBE_NIGHT`` when at night a body at or past ``search_night_hunger_line`` perceives every such class at ``search_night_reach_tiles``, and ``PROBE_NONE_SEARCHABLE`` when no class is searchable or the body has no
    kind or no sense profile (it reads baseline senses; owner ask 7539311262 holds what SEARCH does then: for now it neither marks nor closes). One live-gate call per class; read-only, no RNG.

    ``living_prey`` (the food search and a hunger project's walk) adds living game as one more thing to look for, for a body whose diet takes meat and whose senses reach it by day (``_game_searchable``). Game may
    open a search and never closes one that is open without it. In the dark at ``search_night_hunger_line`` any one of its foods is then enough to search on, and ground where only some of them could be perceived
    gets the short night mark; below the line the night is as without game."""
    species = species_of(subject)
    gate = get_perception_gate()
    unprofiled_before = gate.unprofiled_counts.get(species, 0)
    searchable = searchable_classes(subject, settings)
    # S2b-i (rpg-planner rule: a hungry body's food search is never weaker because it also looks for work): the extra classes of an EARN search count ONLY for a body whose diet leaves nothing searchable; any body with a searchable diet class is probed on its diet alone, so the night rule below is exactly the food search's.
    if not searchable:
        searchable = tuple(cls for cls in extra_classes if _class_perceived(subject, settings, cls, False))
    game = living_prey and _game_searchable(subject, settings)
    if not species or not (searchable or game) or gate.unprofiled_counts.get(species, 0) > unprofiled_before:
        return PROBE_NONE_SEARCHABLE
    return _night_probe(subject, settings, searchable, game) if is_night(state.world_time) else PROBE_OK


def _night_probe(subject: Any, settings: PerceptionSettings, searchable: Tuple[str, ...], game: bool) -> str:
    """The probe in the dark: every food must pass at a mark's distance, or, for a body at ``search_night_hunger_line``, at a reduced reach (``search_night_reach_tiles``; owner 2026-12-11)."""
    hungry = float(subject.biological.hunger) >= settings.search_night_hunger_line
    foods = (*searchable, SEARCH_PREY) if game and hungry else searchable
    if not foods:
        return PROBE_TOO_DARK   # the caller has found something to search for by day: only living game, which this body does not search for in the dark yet
    if all(_class_perceived(subject, settings, cls, True) for cls in foods):
        return PROBE_OK
    enough = any if game else all
    if hungry and enough(_class_perceived(subject, settings, cls, True, settings.search_night_reach_tiles) for cls in foods):
        return PROBE_NIGHT
    return PROBE_TOO_DARK


def _game_searchable(subject: Any, settings: PerceptionSettings) -> bool:
    """True when the body's diet takes meat and its senses reach a still small living body at a mark's distance by day."""
    return CLASS_CARCASS in _diet_place_classes(subject) and _class_perceived(subject, settings, SEARCH_PREY, False)


def perception_probe(state: Any, subject: Any, settings: PerceptionSettings) -> bool:
    """True when a proximity mark may be written now: ``search_probe`` says ``PROBE_OK``, or ``PROBE_NIGHT`` (then the mark is short-lived)."""
    return search_probe(state, subject, settings) in (PROBE_OK, PROBE_NIGHT)


def walk_probe(state: Any, subject: Any, settings: PerceptionSettings, classes: Tuple[str, ...]) -> str:
    """``search_probe`` for a walk that looks for ``classes`` rather than food: the food search's probe (the classes alone when the diet has nothing searchable) AND every class of the walk, under the same
    light and reach. So a mark still means the food was looked for, and the walk's places with it."""
    probe = search_probe(state, subject, settings, classes)
    if probe not in (PROBE_OK, PROBE_NIGHT):
        return probe
    night = is_night(state.world_time)
    reach = settings.search_night_reach_tiles if probe == PROBE_NIGHT else None
    return probe if all(_class_perceived(subject, settings, cls, night, reach) for cls in classes) else PROBE_TOO_DARK


def is_night_mark(subject: Any, cell: Tuple[int, int], now: int, settings: PerceptionSettings) -> bool:
    """True when the cell's mark is a night search's: written backdated by ``search_cell_forget_ticks - search_night_mark_forget_ticks``, so it is already that old when it is read just after it was written.
    Meant for a read within a perception cadence of the mark (the observer's); the load check keeps the backdate longer than that."""
    tick = subject.cognition.memory.spatial.swept_cells.get(cell)
    return tick is not None and now - int(tick) >= settings.search_cell_forget_ticks - settings.search_night_mark_forget_ticks


def _miss_reason(state: Any, subject: Any, settings: PerceptionSettings, cell: Tuple[int, int]) -> str:
    """Why a food node inside a cell the subject marked is not in its known places: ``night`` (information: the mark is a night search's, which saw only ``search_night_reach_tiles``), ``partial_miss`` (PARTIAL_MISS, information: the cell's mark is PARTIAL, a snap far from its centre or a piece of an off-centre cell beyond DEFAULT_RADIUS - mark of the target) or ``unexplained`` (a defect, the hard bar 0). With the perception probe a mark is
    written only when the body would perceive each food class of its diet at the far corner, so a missing sense is no reason: a miss in a non-PARTIAL day mark is unexplained."""
    if is_night_mark(subject, cell, int(state.tick), settings):
        return "night"
    return "partial_miss" if is_partial_mark(state, subject, settings, cell) else "unexplained"


def missed_in_swept_cell(state: Any, subject: Any, settings: PerceptionSettings, cell: Tuple[int, int]) -> Tuple[Tuple[str, str], ...]:
    """MISSED_IN_SWEPT_CELL (the observer's detector; designer ruling c8261970, owner #1045 7526201432): every food node whose tile lies in ``cell`` that ``subject`` does not know, as
    (``node:<id>``, reason), by node id. The observer calls it for a cell the subject marked, one perception cadence after the mark tick. ``unexplained`` is a defect (hard bar 0) and counts misses of SEARCHABLE classes only; ``partial_miss`` and ``not_searchable`` (the node class is not searchable for this body: the info table of ``non_searchable_pairs``) are information. Read-only, no RNG; scans the state's nodes (observer use, not the tick path)."""
    out: List[Tuple[str, str]] = []
    node_searchable = CLASS_NODE in searchable_classes(subject, settings)
    for nid in sorted(state.resource_nodes):
        node = state.resource_nodes[nid]
        if cell_of((float(node.position[0]), float(node.position[1])), settings.search_cell_tiles) != cell or not node_sign(node, settings).food_visible:
            continue
        place_id = f"node:{nid}"
        if known_place(subject, place_id) is None:
            out.append((place_id, _miss_reason(state, subject, settings, cell) if node_searchable else "not_searchable"))
    return tuple(out)


def uncovered_food_in_area(state: Any, subject: Any, settings: PerceptionSettings) -> Tuple[Tuple[str, int], ...]:
    """UNCOVERED (the observer's detector; designer ruling ade33dda, a hard bar at 0): every food node that stands inside the search area of some tier but in a cell NO tier holds, as (``node:<id>``, the first tier
    whose area holds the node). By construction it is empty: a cell is a candidate where its centre is in the area, or its centre is in no region and it overlaps the area. Read-only, no RNG; scans the state's nodes (observer use)."""
    tiers = area_tiers(state, subject, settings)
    held = set().union(*(cells for cells, _ in tiers)) if tiers else set()
    out: List[Tuple[str, int]] = []
    for nid in sorted(state.resource_nodes):
        node = state.resource_nodes[nid]
        pos = (float(node.position[0]), float(node.position[1]))
        if not node_sign(node, settings).food_visible or cell_of(pos, settings.search_cell_tiles) in held:
            continue
        inside = next((i for i, (_, allowed) in enumerate(tiers) if allowed(pos)), None)
        if inside is not None:
            out.append((f"node:{nid}", inside))
    return tuple(out)


def late_cover_in_area(state: Any, subject: Any, settings: PerceptionSettings) -> Tuple[Tuple[str, int, int], ...]:
    """LATE_COVER (the observer's detector; INFO only, no bar; designer ruling ade33dda, union reading): every food node that stands inside the search area of tier N whose cell is held by no tier up to N, only by a later
    tier K > N (the cell's centre is in a region of a later ring), as (``node:<id>``, N, K). UNCOVERED stays 0 for such a node (a later tier holds it); LATE_COVER counts how often the rim of an area is searched late. Read-only, no RNG;
    scans the state's nodes (observer use)."""
    tiers = area_tiers(state, subject, settings)
    out: List[Tuple[str, int, int]] = []
    for nid in sorted(state.resource_nodes):
        node = state.resource_nodes[nid]
        pos = (float(node.position[0]), float(node.position[1]))
        if not node_sign(node, settings).food_visible:
            continue
        inside = next((i for i, (_, allowed) in enumerate(tiers) if allowed(pos)), None)
        holding = next((i for i, (cells, _) in enumerate(tiers) if cell_of(pos, settings.search_cell_tiles) in cells), None)
        if inside is not None and holding is not None and holding > inside:
            out.append((f"node:{nid}", inside, holding))
    return tuple(out)


def arrival_places(state: Any, subject: Any, settings: Optional[PerceptionSettings] = None) -> PerceivedPlaces:
    """The places the subject has arrived at, whatever the cadence: the building at its tile or orthogonally beside it, and the node and carcass on its tile. Indexed lookups, no scan."""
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
            found.append(_building_place(state, b, tick, settings))
    n = SpatialQueryService.get_node_at(state, (x, y))
    if n is not None:
        found.append(KnownPlace(f"node:{n.id}", n.kind, (float(n.position[0]), float(n.position[1])), tick, node_sign(n, settings)))
    c = SpatialQueryService.get_corpse_at(state, (x, y))
    if c is not None:
        found.append(KnownPlace(f"carcass:{c.id}", carcass_kind(state, c), (float(c.position[0]), float(c.position[1])), tick, carcass_sign(settings, c, subject)))
    return PerceivedPlaces(tuple(found))


def _still_there(state: Any, place_id: str) -> bool:
    """True when the place of this id still stands in the world (a building, a node or a corpse by id)."""
    place_class, _, raw = place_id.partition(":")
    pool = {"building": state.buildings, "node": state.resource_nodes, "carcass": state.corpses}.get(place_class)
    return pool is None or int(raw) in pool


_SIGHT_CLASS = {"building": CLASS_BUILDING, "node": CLASS_NODE, "carcass": CLASS_CARCASS}


def _arrival_sees_empty(place: KnownPlace, ix: int, iy: int) -> bool:
    """On arrival: the place's own tile, or (a building) an orthogonal neighbour of the tile the subject stands on."""
    tx, ty = int(place.position[0]), int(place.position[1])
    return (tx, ty) == (ix, iy) or (place.place_id.partition(":")[0] == "building" and abs(tx - ix) + abs(ty - iy) == 1)


def _sight_sees_empty(gate: Any, subject: Any, place: KnownPlace, night: bool, settings: PerceptionSettings) -> bool:
    """On a perception tick: the place's tile is within ``DEFAULT_RADIUS`` and its class's sight gate admits it at that distance (the sight signal alone)."""
    px, py = float(subject.navigation.position[0]), float(subject.navigation.position[1])
    if not (abs(place.position[0] - px) <= DEFAULT_RADIUS and abs(place.position[1] - py) <= DEFAULT_RADIUS):
        return False
    dist = abs(place.position[0] - px) + abs(place.position[1] - py)
    reach = max(abs(place.position[0] - px), abs(place.position[1] - py))
    sight = {"visibility": _signals(settings, _SIGHT_CLASS[place.place_id.partition(":")[0]])["visibility"]}
    try:
        return bool(gate.can_perceive(subject, sight, {"distance": float(dist), "reach": float(reach), "night": night}).perceived)
    except Exception:  # noqa: BLE001 - a gate error is not perception (PERC-02); it is not swallowed silently
        logger.error("place sight gate error: entity %s toward %s", subject.id, place.place_id, exc_info=True)
        return False


def gone_places(state: Any, subject: Any, settings: Optional[PerceptionSettings] = None, perception_due: bool = False) -> Tuple[str, ...]:
    """The remembered places this subject perceives GONE now (designer ruling, S2a): the place stands in its memory but no longer in the world, and the subject sees the empty tile. ``Perceives empty``
    means ON ARRIVAL (the tile itself; a building's tile or an orthogonal neighbour, as ``arrival_places``) or, on a perception tick (``perception_due``), a tile within ``DEFAULT_RADIUS`` that the place
    class's sight gate admits at that distance (the same gate as ``perceive_places``; scent-only detection does not count: the gate here is the sight signal alone). A place out of sight is kept. A building still
    standing but not functional is not gone (its sign says ``open=False``). Sorted ids; read-only, no RNG."""
    settings = settings or perception_settings()
    if subject.navigation.lodged_in is not None:
        return ()
    remembered = subject.cognition.memory.spatial.known_places
    if not remembered:
        return ()
    px, py = float(subject.navigation.position[0]), float(subject.navigation.position[1])
    ix, iy = int(px), int(py)
    gate = get_perception_gate() if perception_due else None
    night = is_night(state.world_time) if perception_due else False
    gone: List[str] = []
    for place_id in sorted(remembered):
        if _still_there(state, place_id):
            continue
        place = remembered[place_id]
        if _arrival_sees_empty(place, ix, iy) or (perception_due and gate is not None and _sight_sees_empty(gate, subject, place, night, settings)):
            gone.append(place_id)
    return tuple(gone)


def forget(spatial: SpatialMemory, place_ids: Iterable[str]) -> SpatialMemory:
    """``spatial`` without the listed places (the typed removal, the same path as an eviction); ``spatial`` itself when none of them is remembered."""
    drop = [p for p in place_ids if p in spatial.known_places]
    if not drop:
        return spatial
    kept = {pid: place for pid, place in spatial.known_places.items() if pid not in drop}
    return replace(spatial, known_places=kept)


def remember(spatial: SpatialMemory, perceived: PerceivedPlaces, per_kind: int, refresh_ticks: int = 0) -> SpatialMemory:
    """``spatial`` with ``perceived`` written in: a re-sight replaces the record; each ``place_kind`` keeps its ``per_kind`` most recent (the oldest ``last_seen_tick`` goes first, ties by
    ``place_id``, never by insertion order). A re-sight that differs from the stored record in NOTHING but ``last_seen_tick`` is written only when the stored one is at least ``refresh_ticks`` old
    (``known_place_refresh_ticks``, data; 0 = always); a new place, an eviction, or a changed sign, position or kind is written at once. Pure: returns ``spatial`` itself when nothing changes."""
    if not perceived.places:
        return spatial
    merged = dict(spatial.known_places)
    changed = False
    for place in perceived.places:
        changed |= _write_if_due(merged, place, refresh_ticks)
    if not changed:
        return spatial
    return replace(spatial, known_places=_bounded(merged, per_kind))


def _write_if_due(merged: Dict[str, KnownPlace], place: KnownPlace, refresh_ticks: int) -> bool:
    """Write ``place`` into ``merged`` unless it adds nothing; True when it wrote. One entry per place_id whatever key it was filed under (a re-sight under another key REPLACES the entry). A carcass
    re-read as `unknown` (its dead entity was removed since) keeps the first known kind, so the same body is never moved to the `unknown` bucket. A re-sight that moved only ``last_seen_tick``, with
    the stored one younger than ``refresh_ticks``, is not written."""
    unknown_carcass = f"{KIND_CARCASS}:{UNKNOWN_BODY_KIND}"
    old = merged.get(place.place_id)
    if old is not None and place.told is not None:
        return False   # hearsay never overwrites a remembered place
    if old is not None and place.place_kind == unknown_carcass and old.place_kind != unknown_carcass:
        place = replace(place, place_kind=old.place_kind)
    if old is not None and not place.refusals and old.refusals:
        place = replace(place, refusals=old.refusals)   # S2b-i: a re-sight never forgets a refusal; only an arrival's verdict (``with_refusals``) sets or clears it
    if old == place:
        return False
    if old is not None and replace(place, last_seen_tick=old.last_seen_tick) == old and place.last_seen_tick - old.last_seen_tick < refresh_ticks:
        return False
    merged[place.place_id] = place
    return True


def _bounded(merged: Dict[str, KnownPlace], per_kind: int) -> Dict[str, KnownPlace]:
    """``merged`` with each place_kind cut to its ``per_kind`` most recent (oldest ``last_seen_tick`` first, ties by place_id, never by insertion order)."""
    by_kind: Dict[str, List[KnownPlace]] = {}
    for place in merged.values():
        by_kind.setdefault(place.place_kind, []).append(place)
    for kind_places in by_kind.values():
        if len(kind_places) > per_kind:
            kind_places.sort(key=lambda p: (p.last_seen_tick, p.place_id))
            for dropped in kind_places[: len(kind_places) - per_kind]:
                del merged[dropped.place_id]
    return merged


def remember_all(spatial: SpatialMemory, places: Iterable[KnownPlace], per_kind: int, refresh_ticks: int = 0) -> SpatialMemory:
    """``remember`` for a list of places already built (starting knowledge, a newborn's birth settlement, the phase)."""
    return remember(spatial, PerceivedPlaces(tuple(places)), per_kind, refresh_ticks)


def _building_place(state: Any, b: Any, tick: int, settings: PerceptionSettings) -> KnownPlace:
    return KnownPlace(f"building:{b.id}", b.kind, (float(b.position[0]), float(b.position[1])), tick, building_sign(state, b, settings))


class UndeclaredRegionTypeError(ValueError):
    """A world declares a region whose type ``settlement_region_types`` does not declare (data/content/perception/perception_settings.yaml): the file must say whether it is a settlement."""


def check_region_types(regions: Any, settings: Optional[PerceptionSettings] = None) -> None:
    """Fail loudly, naming the region and its type, when a compiled world holds a region type the settlement table does not declare. Called by ``WorldCompiler.compile`` (not by WorldSpec
    validation: the world-budget guardrail test builds specs with type ``forest`` and never compiles them). A hand-built state never goes through this: at runtime an undeclared type is simply not a
    settlement (``is_settlement``); a region kind the table does not declare (for example MOUNTAIN) is the case in point."""
    declared = (settings or perception_settings()).settlement_region_types
    for rid in sorted(regions):
        kind = str(regions[rid].kind).upper()
        if kind not in declared:
            raise UndeclaredRegionTypeError(
                f"region {rid!r} has type {kind!r}, which settlement_region_types in data/content/perception/perception_settings.yaml does not declare (declared: {sorted(declared)}); declare it true or false")


def is_settlement(region: Any, settings: PerceptionSettings) -> bool:
    """True when the region's type is declared a settlement; an undeclared type (a hand-built state) is not one: no raise at runtime (the compile check is the loud place)."""
    return bool(settings.settlement_region_types.get(str(region.kind).upper(), False))


def _food_node_place(entity: Any, node: Any, settings: PerceptionSettings, tick: int) -> Optional[KnownPlace]:
    """``node`` as a known place when it shows food THIS subject can eat, else None."""
    sign = node_sign(node, settings)
    if not (sign.food_visible and can_eat_item(entity, node.yields_item)):
        return None
    return KnownPlace(f"node:{node.id}", node.kind, (float(node.position[0]), float(node.position[1])), tick, sign)


def _own_peoples_region(state: Any, entity: Any, settings: PerceptionSettings) -> Optional[Any]:
    """The region where the subject's own people live and in which it starts, or None. A town: the settlement-type region that owns its tile, for a subject that keeps coin. A camp: a region
    whose bounds hold its tile, that holds a CAMP place and whose declared holder is the subject's side; a side of ``neutral`` is nobody's."""
    region = SpatialQueryService.get_region_at(state, entity.navigation.position)
    if region is not None and is_settlement(region, settings) and keeps_coin(entity):
        return region
    side = get_faction_id_str(entity)
    if side == "neutral":
        return None
    x, y = entity.navigation.position
    for camp in state.regions.values():
        x_min, y_min, x_max, y_max = camp.bounds
        if not (x_min <= x <= x_max and y_min <= y <= y_max):
            continue
        if any(state.places[pid].kind == PlaceKind.CAMP for pid in camp.places) and get_faction_semantics_service().declared_holder(camp.id) == side:
            return camp
    return None


def _own_peoples_places(state: Any, entity: Any, settings: PerceptionSettings, tick: int) -> List[KnownPlace]:
    """A subject that starts where its own people have a settlement or a camp knows, however far, every building of the region (a subject that keeps coin) and every food
    node inside the region's bounds that it can eat from.

    Gap: in a town the test is coin, not the side, so "own people" is not asked there; a typed owner of regions can close it.
    Limit: a camp's side is the one declared in content, so a camp that changes hands keeps its declared side until regions hold a typed owner."""
    region = _own_peoples_region(state, entity, settings)
    if region is None:
        return []
    found: List[KnownPlace] = []
    if keeps_coin(entity):
        for bid in sorted(state.buildings):
            building_region = SpatialQueryService.get_building_region(state, bid)
            if building_region is not None and building_region.id == region.id:
                found.append(_building_place(state, state.buildings[bid], tick, settings))
    x_min, y_min, x_max, y_max = region.bounds
    for _, node in sorted(state.resource_nodes.items()):
        if x_min <= node.position[0] <= x_max and y_min <= node.position[1] <= y_max:
            place = _food_node_place(entity, node, settings, tick)
            if place is not None:
                found.append(place)
    return found


def _homed_places(state: Any, entity: Any, settings: PerceptionSettings, tick: int) -> List[KnownPlace]:
    """A subject whose kind keeps a home knows the food places within ``home_food_radius_tiles`` of it that THIS subject can use (rpg-designer Q1(i)): a node whose yield is in its diet; a paid
    food building only when it keeps coin and its diet takes a prepared meal (the purse amount stays an arrival read)."""
    home = entity.navigation.home_position
    if home is None or not keeps_a_home(species_of(entity)):
        return []
    hx, hy = home
    reach = float(settings.home_food_radius_tiles)
    found: List[KnownPlace] = []
    if keeps_coin(entity) and can_use_inn_meal(entity):
        for bid in sorted(state.buildings):
            b = state.buildings[bid]
            if abs(b.position[0] - hx) <= reach and abs(b.position[1] - hy) <= reach and building_sign(state, b, settings).food_visible:
                found.append(_building_place(state, b, tick, settings))
    for nid in sorted(SpatialQueryService.get_nodes_near(state, (hx, hy), reach)):
        place = _food_node_place(entity, state.resource_nodes[nid], settings, tick)
        if place is not None:
            found.append(place)
    return found


def starting_places(state: Any, entity: Any, settings: Optional[PerceptionSettings] = None) -> Tuple[KnownPlace, ...]:
    """What a subject knows at the start (spec 5, owner Q3(a)), and nothing else: as seen at ``state.tick``, each place once. Two rules, each its own function: ``_own_peoples_places`` (the town or
    camp of the subject's own people in which it starts; which region types are settlements is data, ``settlement_region_types``) and ``_homed_places`` (a homed creature's usable food within
    ``home_food_radius_tiles`` of its home, data, default 10: S1 has no home-range radius, the tiles table is item 6 R1). The same function serves t0 bodies (the compiler) and newborns (births, at
    the birth tick). Read-only, no RNG."""
    settings = settings or perception_settings()
    tick = int(state.tick)
    places = _own_peoples_places(state, entity, settings, tick) + _homed_places(state, entity, settings, tick)
    return tuple({p.place_id: p for p in places}.values())


def every_standing_place(state: Any, body: Any, settings: Optional[PerceptionSettings] = None) -> Tuple[KnownPlace, ...]:
    """Every building, node and carcass of the world, as ``body`` would see it now. For observers only (the starvation record's true column): no decision
    reads it. Read-only, no RNG."""
    settings = settings or perception_settings()
    tick = int(state.tick)
    places = [_building_place(state, state.buildings[bid], tick, settings) for bid in sorted(state.buildings)]
    places += [KnownPlace(f"node:{n.id}", n.kind, (float(n.position[0]), float(n.position[1])), tick, node_sign(n, settings)) for _, n in sorted(state.resource_nodes.items())]
    places += [KnownPlace(f"carcass:{c.id}", carcass_kind(state, c), (float(c.position[0]), float(c.position[1])), tick, carcass_sign(settings, c, body)) for _, c in sorted(state.corpses.items())]
    return tuple(places)


def with_known_places(entity: Any, places: Iterable[KnownPlace], per_kind: int) -> Any:
    """``entity`` with ``places`` written into its spatial memory (bounded per kind)."""
    spatial = remember_all(entity.cognition.memory.spatial, places, per_kind)
    if spatial is entity.cognition.memory.spatial:
        return entity
    memory = replace(entity.cognition.memory, spatial=spatial)
    return replace(entity, cognition=replace(entity.cognition, memory=memory))


def with_own_kill(striker: Any, victim: Any, update: EntityUpdate, tick: int) -> EntityUpdate:
    """``update`` (the striker's, of a landed blow that killed ``victim``) with the place of that blow written into its known places as a carcass: the striker felt its own blow (2.363). The usual limits apply.
    Only the victim's kind and where it stood are read; whether food shows is what its kind leaves that the striker can eat."""
    settings = perception_settings()
    declared = settings.place_signals[CLASS_CARCASS]["food_visible"]
    position = (float(victim.navigation.position[0]), float(victim.navigation.position[1]))
    place = KnownPlace(f"carcass:{CORPSE_ID_BASE + victim.id}", f"{KIND_CARCASS}:{species_of(victim)}", position, tick,
                       PlaceSign(open=True, food_visible=bool(declared) and first_meal(striker, body_meat(victim)) is not None))
    base = read_through_cognition(striker.cognition, update)
    spatial = remember_all(base.memory.spatial, (place,), settings.known_places_per_kind, settings.known_place_refresh_ticks)
    if spatial is base.memory.spatial:
        return update
    return replace(update, cognition_bundle_set=replace(base, memory=replace(base.memory, spatial=spatial)))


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


def _usable_node(state: Any, subject: Any, place: KnownPlace) -> bool:
    """A node place the subject can use as food: food shows at it as last seen, and its yield (a static property of the node, read by id: a node never moves or changes its item) is in the subject's diet."""
    if not place.seen_state.food_visible:
        return False
    node = state.resource_nodes.get(int(place.place_id.split(":", 1)[1]))
    return node is not None and can_eat_item(subject, node.yields_item)


def _usable_carcass(subject: Any, place: KnownPlace) -> bool:
    """A carcass the subject can eat, from its KEY alone (designer ruling: never the live corpse from afar): food showed on it as last seen, the dead body's kind (``carcass:<kind>``) is not the subject's own
    species, and that kind leaves meat (its static ``edible_as`` / ``meat_yield``, content) which the subject's diet takes. Live items are read only through perception or arrival (the sign)."""
    if not place.seen_state.food_visible:
        return False
    dead_kind = place.place_kind.split(":", 1)[1]
    if dead_kind == UNKNOWN_BODY_KIND or refuses_body_kind(subject, dead_kind):
        return False
    _, body = get_kind_properties(dead_kind)
    if body is None or body.meat_yield <= 0 or "meat" not in (body.edible_as or ()):
        return False
    return can_eat_item(subject, RAW_MEAT_ITEM)


def _usable_building(subject: Any, place: KnownPlace) -> bool:
    """A paid food building the subject can use, by properties only: it shows food and serves EAT as last seen, is open, and the subject keeps coin and its diet takes a prepared meal."""
    sign = place.seen_state
    return bool(sign.open and sign.food_visible and "EAT" in sign.serves and keeps_coin(subject) and can_use_inn_meal(subject))


def _place_usable(state: Any, subject: Any, place: KnownPlace, place_class: str, food_only: bool) -> bool:
    """The usability filter of ``known_place_of`` for one remembered place (kept apart so the reader stays short)."""
    if place_class == CLASS_NODE:
        if food_only:
            return _usable_node(state, subject, place)
        return place.seen_state.open  # a gatherer skips a node last seen not harvestable now (designer ruling: open = harvestable now, so an empty ore node is not chosen again and again)
    if place_class == CLASS_CARCASS:
        return _usable_carcass(subject, place)
    if place_class == CLASS_BUILDING:
        return _usable_building(subject, place) if food_only else True   # food_only=False: the caller's own ``accept`` is the usability (S2b-i: hiring and buying places)
    return True


def remembered_places_of(subject: Any, place_class: str) -> List[KnownPlace]:
    """Every place of ``place_class`` the SUBJECT remembers, usable or not, in no particular order: the observer's reading (the cause record asks which remembered carcasses a body refuses), where
    ``known_place_of`` is the decision reader and filters by usability. Reads only the subject's own ``SpatialMemory.known_places``; read-only, no RNG."""
    prefix = PLACE_ID_PREFIX[place_class]
    return [p for p in subject.cognition.memory.spatial.known_places.values() if p.place_id.startswith(prefix)]


def known_place_of(state: Any, subject: Any, place_class: str, accept: Optional[Callable[[KnownPlace], bool]] = None, food_only: bool = True) -> Optional[KnownPlace]:
    """The nearest place of ``place_class`` (``CLASS_BUILDING``, ``CLASS_NODE`` or ``CLASS_CARCASS``) the SUBJECT remembers AND can use (M1 item 4 S2a, KNOW-05): the reader every food site moves to. Reads only the subject's own
    ``SpatialMemory.known_places``; the one thing it reads from the world is a node's static ``yields_item`` (its diet test). Usability is a filter here, never a key. Nearest by Manhattan distance
    from the subject's position, ties by ``place_id``. ``food_only=False`` is the gatherer's reading (a node of any item, food or not: the caller's ``accept`` carries its own gate, e.g. the diet test on a food yield); depletion is learnable only for food (``food_visible``), so a non-food node is
    checked live on arrival. ``accept`` is the caller's own extra test on a candidate (for example its leash range); a place it refuses is skipped, never the nearest-then-fail. Read-only, no RNG;
    ``None`` when the subject knows no such place."""
    prefix = PLACE_ID_PREFIX[place_class]
    ox, oy = subject.navigation.position
    best: Optional[KnownPlace] = None
    best_key: Optional[Tuple[float, str]] = None
    for place in subject.cognition.memory.spatial.known_places.values():
        if not place.place_id.startswith(prefix) or not _place_usable(state, subject, place, place_class, food_only):
            continue
        if accept is not None and not accept(place):
            continue
        key = (abs(place.position[0] - ox) + abs(place.position[1] - oy), place.place_id)
        if best_key is None or key < best_key:
            best, best_key = place, key
    return best


def _errand_building(state: Any, subject: Any, project_kind: str) -> Optional[Any]:
    """The building the subject's current ``project_kind`` project is walking to, when the subject has ARRIVED at it (the one arrival predicate, ``has_arrived``, that ``tactical_objective`` uses to dispatch
    the arrival action), else None. The objective's target is read as the resolver reads it: a resource node id wins over a building id. A lodged body is at no door."""
    if subject.navigation.lodged_in is not None:
        return None
    strategic = subject.strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    if project is None or str(getattr(project.kind, "value", project.kind)).lower() != project_kind:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    try:
        target = int(objective.target) if objective is not None else None
    except (TypeError, ValueError):
        return None
    if target is None or target in state.resource_nodes:
        return None
    building = state.buildings.get(target)
    return building if building is not None and has_arrived(subject.navigation.position, building.position) else None


def _arrived_door(state: Any, subject: Any) -> Tuple[Optional[Any], str]:
    """(the building the subject has arrived at on its errand, the need it came with), or (None, "")."""
    hall = _errand_building(state, subject, "guild_join")
    if hall is not None and is_guild_hall(state, hall):
        return hall, "guild_join"
    for need in ("hunger", "fatigue", "recover"):
        building = _errand_building(state, subject, need)
        if building is not None:
            return building, need
    return None, ""


def arrival_refusals(state: Any, subject: Any) -> Dict[Tuple[str, RefusalPurpose], Optional[int]]:
    """The verdicts of the ONE building the subject has arrived at on its errand, one per service its need asks (``door_answer.visit_answers``, the arrival's own answers): ``(place_id, purpose) -> tick`` when the place refused it,
    cannot do it now or is full, ``-> None`` when it would do it (this clears an older refusal). The body's own matter, a service not offered here and a wait write nothing. A subject only passing a building, and one whose project
    is not walking to it, get no verdict. Read-only, no RNG, indexed lookups."""
    from src.engine.door_answer import DoorAnswer, visit_answers  # noqa: PLC0415  # lazy: door_answer reads work_shift, which reads this module
    building, need = _arrived_door(state, subject)
    if building is None:
        return {}
    said_no = (DoorAnswer.REFUSED, DoorAnswer.CANNOT_NOW, DoorAnswer.FULL)
    return {(f"building:{building.id}", purpose): None if answer is DoorAnswer.YES else int(state.tick)
            for purpose, answer in visit_answers(state, subject, building, need) if answer is DoorAnswer.YES or answer in said_no}


def crowd_refusals(state: Any, subject: Any) -> Dict[Tuple[str, RefusalPurpose], Optional[int]]:
    """What a body that leaves a crowded place for another holds against the place it leaves (``wait_or_go.leaves_crowd``): ``(place_id, purpose) -> tick`` for every service its project could choose that place
    for, so the ordinary choice passes it over for ``place_recheck_ticks``. Empty while the body waits. Read-only, no RNG."""
    from src.engine.wait_or_go import leaves_crowd  # noqa: PLC0415  # lazy: wait_or_go reads this module
    strategic = subject.strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    if project is None or not subject.navigation.giveup_records:
        return {}
    services = leaves_crowd(state, subject, project)
    building = next(o.target for o in project.objectives if o.id == project.active_objective_id) if services else None
    return {(f"building:{building}", purpose): int(state.tick) for purpose in services}


def _same_door_inside_window(held: Optional[int], verdict: Optional[int], window: int) -> bool:
    """True when the place already holds a refusal and the door refuses again inside ``window`` ticks of it (the held tick stays). A held tick dated after the verdict is not inside the window: the fresh verdict is written."""
    return verdict is not None and held is not None and 0 <= verdict - held < window


def with_refusals(spatial: SpatialMemory, verdicts: Dict[Tuple[str, RefusalPurpose], Optional[int]], settings: Optional[PerceptionSettings] = None) -> SpatialMemory:
    """``spatial`` with each verdict written onto the known place of that id, for that purpose (a verdict for a place it does not know is ignored); the same ``spatial`` when nothing changes."""
    window = (settings or perception_settings()).place_recheck_ticks
    # A refusal is kept while the same door refuses again inside the recheck window: a subject standing at a refusing door must not rewrite (and so dirty) its record every tick (found by the 200-tick extractor read: entity 15 gained
    # events every tick from tick 98); a renewed refusal past the window, or a verdict that clears it (None), is written.
    changed: Dict[str, KnownPlace] = {}
    for (pid, purpose), verdict in verdicts.items():
        place = changed.get(pid, spatial.known_places.get(pid))
        if place is not None and place.refusal_tick(purpose) != verdict and not _same_door_inside_window(place.refusal_tick(purpose), verdict, window):
            changed[pid] = place.with_refusal(purpose, verdict)
    if not changed:
        return spatial
    return replace(spatial, known_places={**spatial.known_places, **changed})


def refused_for(place: KnownPlace, purpose: RefusalPurpose, tick: int, settings: PerceptionSettings) -> bool:
    """True when the place was refused for ``purpose`` within ``place_recheck_ticks`` of ``tick`` (an older refusal is tried again; one dated after ``tick``, a hand-built or loaded state, locks nothing)."""
    joint = (RefusalPurpose.TRADE_OR_WORK,) if purpose in (RefusalPurpose.SELL, RefusalPurpose.WORK) else ()   # an older save's one refusal of both
    return any(refused is not None and 0 <= tick - refused < settings.place_recheck_ticks for refused in map(place.refusal_tick, (purpose, *joint)))


def _nearest_known_building(state: Any, subject: Any, purpose: Optional[RefusalPurpose], sign_test: Callable[[PlaceSign], bool], reachable: Optional[Callable[[KnownPlace], bool]] = None) -> Optional[KnownPlace]:
    """The nearest known building whose sign passes ``sign_test``, open, not refused for ``purpose`` within the window (None: no refusal applies) and (when given) ``reachable``, for a subject that keeps coin (Manhattan from its position, ties by ``place_id``). By properties of
    the sign only: the purse, the pay, a free bed and whether the faction serves it are read at the door (``arrival_refusals``). ``reachable`` (the caller's leash and shift tests) filters the candidates BEFORE the nearest is chosen, so the
    nearest reachable place wins and a nearer unreachable one never hides it (monotone in the leash)."""
    if not keeps_coin(subject):
        return None
    settings, tick = perception_settings(), int(state.tick)
    return known_place_of(state, subject, CLASS_BUILDING, accept=lambda p: p.seen_state.open and sign_test(p.seen_state) and (purpose is None or not refused_for(p, purpose, tick, settings)) and (reachable is None or reachable(p)), food_only=False)


def known_building_of_kind(state: Any, subject: Any, kind: str, purpose: Optional[RefusalPurpose], reachable: Optional[Callable[[KnownPlace], bool]] = None) -> Optional[KnownPlace]:
    """The nearest building of content ``kind`` the subject knows, open as last seen and not refused for ``purpose`` (None: no refusal applies); None when it knows none that passes ``reachable``."""
    return _nearest_known_building(state, subject, purpose, lambda sign: True, lambda p: p.place_kind == kind and (reachable is None or reachable(p)))


def known_rest_place(state: Any, subject: Any, reachable: Optional[Callable[[KnownPlace], bool]] = None) -> Optional[KnownPlace]:
    """The nearest building the subject knows that showed it serves REST, an inn or a home alike, not refused for a bed. By the sign only; whether a bed is free is read at the door."""
    return _nearest_known_building(state, subject, RefusalPurpose.BED, lambda sign: "REST" in sign.serves, reachable)


def known_work_place(state: Any, subject: Any, reachable: Optional[Callable[[KnownPlace], bool]] = None) -> Optional[KnownPlace]:
    """The nearest building the subject knows that showed it offers a shift (M1 item 4 S2b-i, KNOW-05) under a holder that would hire it, as last seen: by the sign only, never the purse. None when it knows none, or each was refused within the recheck window or fails ``reachable``."""
    return _nearest_known_building(state, subject, RefusalPurpose.WORK, lambda sign: sign.work_offered and sign_serves(subject, sign), reachable)


def known_sale_place(state: Any, subject: Any, reachable: Optional[Callable[[KnownPlace], bool]] = None) -> Optional[KnownPlace]:
    """The nearest building the subject knows that showed it serves SELL, a shop that buys (S2b-i), under a holder that would serve it, as last seen. By the sign only; whether it would buy THIS subject's goods is read at the door. ``reachable`` as for ``known_work_place``."""
    return _nearest_known_building(state, subject, RefusalPurpose.SELL, lambda sign: "SELL" in sign.serves and sign_serves(subject, sign), reachable)


def known_nodes_view(state: Any, subject: Any) -> Dict[int, Any]:
    """The nodes THIS subject knows, as the node records a scorer reads (the adventure decision, ``adventure_scorer``): keyed by node id, only the remembered ones, never the world's map. The static
    properties (kind, item, position) are the node's own; the live count is NOT passed: a node whose last-seen sign shows no food reads as empty (0 charges), every other as full (``max_charges``), because
    only whether food shows is remembered. DISCLOSED (S2a): where no fraction is recorded the depletion factor is 1.0, so an unseen depletion no longer lowers a gather score."""
    view: Dict[int, Any] = {}
    for place in subject.cognition.memory.spatial.known_places.values():
        if not place.place_id.startswith("node:"):
            continue
        node = state.resource_nodes.get(int(place.place_id.split(":", 1)[1]))
        if node is None:
            continue
        shows_food = place.seen_state.food_visible
        charges = node.max_charges if (shows_food or food_class(node.yields_item) is None) else 0
        view[node.id] = replace(node, remaining_charges=charges, cooldown_remaining=0)
    return view


def _settlement_place(state: Any, place: KnownPlace, settings: PerceptionSettings) -> bool:
    """True when ``place`` stands in a settlement-type region (the places S1's ``settlement_region_types`` declares)."""
    from src.engine.tactical_destinations import containing_region  # noqa: PLC0415  # lazy on purpose: kept as it was; a module-level import was not checked against the engine import cycles
    region = containing_region(state, place.position)
    return region is not None and is_settlement(region, settings)


def _search_sight(state: Any, e: Any, spatial: SpatialMemory, settings: PerceptionSettings, due: bool) -> Tuple[Optional[str], bool]:
    """``(probe, area_sight)`` for this tick's cell marks. ``probe`` is the food search's, on the body's diet alone: a proximity mark needs a
    place-perception tick AND it (a body that cannot see the far corner marks nothing). ``area_sight`` is for the mark of a look in a told region
    (M1 item 4 S3): a node probe, and a node with no food scent (a vein) perceivable, so that the mark means the body perceived every place it
    was looking for and the food search may skip the cell."""
    looking = bool(looking_regions(spatial))
    walking = walks_cells(e)
    if not due or not (looking or walking):
        return None, False
    sight = _walk_sight(state, e, settings) if walking else None
    area_sight = looking and search_probe(state, e, settings, (CLASS_NODE,)) in (PROBE_OK, PROBE_NIGHT) and _vein_perceived(state, e, settings)
    return sight, area_sight


def _walk_sight(state: Any, e: Any, settings: PerceptionSettings) -> Optional[str]:
    """The probe of a body that ``walks_cells``: the food search's on a hunger project, else that of its errand's brief."""
    if hunger_project_active(e):
        return search_probe(state, e, settings, living_prey=True)
    objective = walking_errand(e)
    brief = None if objective is None else objective.errand_search
    return None if brief is None else walk_probe(state, e, settings, brief.classes)


def _prey_sighting(state: Any, e: Any, settings: PerceptionSettings, tick: int, due: bool) -> Tuple[Optional[KnownPlace], Tuple[str, ...]]:
    """``(written, gone)`` for the one place where the body last saw game. On a perception tick it is written where the nearest prey it would hunt stands now. A sighting not written this
    tick is gone once it is older than ``prey_sighting_ticks``, or once a body hungry enough to hunt has come within ``search_mark_tiles`` of it (so a tile it cannot stand on holds nothing) and
    perceives nothing it would hunt (none at all, or only prey it now judges too strong). A body below that line is not looking for game, so its being there says nothing. Read-only, no RNG."""
    prey = huntable_prey(e, state) if due else ()
    if prey:
        position = prey[0].navigation.position
        return KnownPlace(PREY_SIGHTING_ID, PREY_SIGHTING_ID, (float(position[0]), float(position[1])), tick, PlaceSign()), ()
    held = known_place(e, PREY_SIGHTING_ID)
    if held is None:
        return None, ()
    there = manhattan_tile_distance(e.navigation.position, held.position) <= settings.search_mark_tiles
    if tick - held.last_seen_tick > settings.prey_sighting_ticks or (due and there and hungry_enough_to_hunt(e)):
        return None, (PREY_SIGHTING_ID,)
    return None, ()


def _known_places_write(state: Any, e: Any, existing: Any, settings: PerceptionSettings, tick: int) -> Any:
    """The cognition write one subject needs this tick (``existing`` is any update an earlier phase staged for it), or None when its memory would not change."""
    every, per_kind, refresh = settings.place_perception_every_ticks, settings.known_places_per_kind, settings.known_place_refresh_ticks
    due = place_due(e.id, tick, every)
    perceived: List[KnownPlace] = list(arrival_places(state, e, settings).places)
    if due:
        perceived.extend(perceive_places(state, e, settings).places)
    heard = heard_place(state, e)   # after the body's own sight: hearsay never overwrites it
    if heard is not None:
        perceived.append(heard)
    sighting, faded = _prey_sighting(state, e, settings, tick, due)
    if sighting is not None:
        perceived.append(sighting)
    gone = gone_places(state, e, settings, due) + faded
    base = read_through_cognition(e.cognition, existing)
    new_spatial = forget(remember_all(base.memory.spatial, perceived, per_kind, refresh), gone) if (perceived or gone) else base.memory.spatial
    new_spatial = with_refusals(new_spatial, {**arrival_refusals(state, e), **crowd_refusals(state, e)}, settings)   # the door's verdict where the subject stands, and a crowded place it leaves
    # The SEARCH cell rule's mark pass (S2a): the cells this body swept this tick (give-up records, for a body that walks cells its position, and on a hunger project its arrivals).
    places = [p.position for p in new_spatial.known_places.values() if hunger_project_active(e) and p.place_id.startswith("building:") and _settlement_place(state, p, settings)]
    sight, area_sight = _search_sight(state, e, new_spatial, settings, due)
    marks = marks_for(state, e, new_spatial, base.memory.navigation.records, settings, places, perceived_now=sight in (PROBE_OK, PROBE_NIGHT), night_sight=sight == PROBE_NIGHT, area_sight=area_sight)
    new_spatial = with_marks(new_spatial, marks, tick, settings)
    from src.engine.lead_search import with_area_searches  # noqa: PLC0415  # lazy: lead_search reads known places, this phase writes its records
    new_spatial = with_area_searches(state, e, new_spatial, base, settings)   # S3: the looks in regions a vague lead named
    if new_spatial is base.memory.spatial:
        return None
    new_cognition = replace(base, memory=replace(base.memory, spatial=new_spatial))
    return replace(existing or EntityUpdate(entity_id=e.id), cognition_bundle_set=new_cognition)


class KnownPlacesPhase:
    """The engine phase that writes each subject's known places, staged as a typed cognition write (read through any cognition an earlier phase staged
    this tick, then replace). Always on."""

    @staticmethod
    def apply(state: Any, update: Any) -> Any:
        """Stage, for each active alive subject, the cognition write that records what it perceived or arrived at this tick, and only when that changes what it remembers (a substantive change, or a
        refresh of ``last_seen_tick`` past ``known_place_refresh_ticks``): a body whose memory would not change stages nothing and stays out of the dirty set."""
        settings = perception_settings()
        tick = int(state.tick)
        new_updates = dict(update.entity_updates)
        for e in state.entities.values():
            if not (e.lifecycle.active and e.combat.alive):
                continue
            staged = _known_places_write(state, e, new_updates.get(e.id), settings, tick)
            if staged is not None:
                new_updates[e.id] = staged
        return replace(update, entity_updates=new_updates)
