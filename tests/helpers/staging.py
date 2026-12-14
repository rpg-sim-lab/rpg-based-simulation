"""Staging for mechanic scenarios: pick or add a body, set its needs, place and time, then run it.

A **selector** (`pick_body`, `node_of`) reads a state and returns an id or a record. A **step** is a
``Stage`` (``AuthoritativeState -> AuthoritativeState``) for ``run_scenario(stage=...)``; ``stage`` chains them.

Every step edits only the setup state before tick 0 and returns a new state; it never mutates the one it
is given. The run itself goes through the real kernel (tests/helpers/scenario.py).
"""

from __future__ import annotations

from dataclasses import fields, replace
from typing import Any, Dict, Iterator, Optional, Tuple, cast

from src.core.enums import EntityRole
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState, ResourceNodeState
from src.engine import known_places
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.scenario import DEFAULT_WORLDS_DIR, Stage, compile_world

Position = Tuple[float, float]

PLACE_SEARCH_RADIUS = 50


def pick_body(state: AuthoritativeState, species: Optional[str] = None, role: Optional[EntityRole] = None) -> int:
    """The lowest id of a living, active body of `species` and `role` (either may be left open).

    This is the default way to get a subject: use an existing body. `add_body` is for when the world has
    none in the right state."""
    for body_id in sorted(state.entities):
        body = state.entities[body_id]
        if not (body.lifecycle.active and body.combat.alive):
            continue
        if species is not None and species_of(body) != species:
            continue
        if role is not None and body.identity.role != role:
            continue
        return body_id
    raise LookupError(f"no living body with species={species!r} role={role!r}")


def stage(*steps: Stage) -> Stage:
    """One step running `steps` in order. Setup state before tick 0 only."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        for step in steps:
            state = step(state)
        return state
    return apply


def add_body(world_id: str, kind: str, at: Position, worlds_dir: str = DEFAULT_WORLDS_DIR) -> Stage:
    """Add one body of species `kind` at `at`. Setup state before tick 0 only.

    Prefer `pick_body` (an existing body); add one only when the world has none in the right state.

    The body is built by the same two calls the gate worlds use
    (``WorldRepository.load_world_with_context`` then ``WorldCompiler.compile``), never by hand: the
    world is compiled again, with the incoming state's seed, with a one-body copy of a declared
    population of `kind` appended last. That body is moved to `at` and put into the incoming state, so
    earlier steps are kept. Its id is the incoming state's ``next_entity_id`` (read it before the step).
    Any per-id draw (personality, class, action style) is the recompile's, made for the recompile's id,
    not drawn again for the new id. Its starting knowledge is recomputed at `at` from the state as it is
    now, so nodes placed by a later step are unknown to it.

    Only a species the world declares can be added."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        region = SpatialQueryService.get_region_at(state, at)
        if region is None:
            raise ValueError(f"{at} is in no region of world {world_id!r}")
        if not _free_for_body(state, at):
            raise ValueError(f"{at} is blocked or holds a node or a living body")
        compiled = _compile_with_one_more(world_id, kind, region.id, state.seed, worlds_dir)
        body = compiled.entities[max(compiled.entities)]

        new_id = state.next_entity_id
        home = at if body.navigation.home_position is not None else None
        spatial = body.cognition.memory.spatial
        memory = replace(body.cognition.memory, spatial=known_places.forget(spatial, list(spatial.known_places)))
        body = replace(body, id=new_id, cognition=replace(body.cognition, memory=memory),
                       navigation=replace(body.navigation, position=at, region_id=region.id, home_position=home))
        town = set(state.town_entity_ids) | ({new_id} if region.kind == "TOWN" else set())
        added = replace(state, entities={**state.entities, new_id: body}, town_entity_ids=town,
                        next_entity_id=new_id + 1)
        informed: AuthoritativeState = known_places.with_starting_knowledge(added, [new_id])
        return informed
    return apply


def _compile_with_one_more(world_id: str, kind: str, region_id: str, seed: int, worlds_dir: str) -> AuthoritativeState:
    """The world compiled with a one-body copy of its first population of species `kind`, spawning in `region_id`,
    appended last: the highest id is the extra body and every other body is as in a plain compile."""
    from src.worldbuilding.compiler import WorldCompiler
    from src.worldbuilding.repository import WorldRepository

    spec, context = WorldRepository(worlds_dir).load_world_with_context(world_id)
    if context is None:
        raise ValueError(f"world {world_id!r} has no content context, so it declares no species")
    declared = {p.id: getattr(context.entities.get(p.id), "species_id", None) for p in spec.entities}
    source = next((p for p in spec.entities if declared[p.id] == kind), None)
    if source is None:
        raise ValueError(f"world {world_id!r} declares no population of species {kind!r}; "
                         f"it declares {sorted({s for s in declared.values() if s})}")
    one = source.model_copy(update={"count": 1, "spawn_region": region_id})
    widened = spec.model_copy(update={"entities": [*spec.entities, one]})
    compiled, _report = WorldCompiler.compile(widened, seed, context=context)
    return compiled


def with_needs(body_id: int, **needs: float) -> Stage:
    """Set fields of the body's `biological` component (``hunger``, ``sleep_debt``, ...). Setup state before tick 0 only."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        known = {f.name for f in fields(body.biological) if f.init}
        unknown = sorted(set(needs) - known)
        if unknown:
            raise ValueError(f"unknown need(s) {unknown}; biological has {sorted(known)}")
        return _with_entity(state, body_id, replace(body, biological=replace(body.biological, **cast(Dict[str, Any], needs))))
    return apply


def at(body_id: int, pos: Position) -> Stage:
    """Move the body to `pos` and set its region to the one there; home and memory stay. Setup state before tick 0 only."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        region = SpatialQueryService.get_region_at(state, pos)
        navigation = replace(body.navigation, position=pos, region_id=region.id if region else None)
        return _with_entity(state, body_id, replace(body, navigation=navigation))
    return apply


def at_time(world_time: int) -> Stage:
    """Set the world clock, normally to a constant of tests/helpers/clock.py. Setup state before tick 0 only."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        return replace(state, world_time=world_time)
    return apply


def place_food(kind: str, near: Position, charges: int, world_id: Optional[str] = None,
               worlds_dir: str = DEFAULT_WORLDS_DIR) -> Stage:
    """Add a resource node of `kind` with `charges` on the free tile nearest `near`. Setup state before tick 0 only.

    A tile is **free** when it has no resource node, no building, no blocked terrain and no living body,
    and its coordinates are not negative. Nearest is by Manhattan distance (`near` itself counts, at
    distance 0); ties go to the lower x, then the lower y.

    The node copies a compiled node of the same kind: from the state, else from a compile of `world_id`.
    No body is told about it; it has to be perceived."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        template = _first_node(state, kind)
        if template is None and world_id is not None:
            template = _first_node(compile_world(world_id, state.seed, worlds_dir), kind)
        if template is None:
            raise ValueError(f"no compiled {kind!r} node to copy in the state or in world_id={world_id!r}")
        tile = next((t for t in _tiles_by_distance(near, PLACE_SEARCH_RADIUS) if _free_for_node(state, t)), None)
        if tile is None:
            raise ValueError(f"no free tile within {PLACE_SEARCH_RADIUS} of {near}")
        node_id = state.next_node_id
        node = replace(template, id=node_id, position=tile, remaining_charges=charges,
                       max_charges=max(template.max_charges, charges), cooldown_remaining=0)
        return replace(state, resource_nodes={**state.resource_nodes, node_id: node}, next_node_id=node_id + 1)
    return apply


def remove_nodes(kind: str) -> Stage:
    """Remove every resource node of `kind`, and every body's memory of those nodes. Setup state before tick 0 only."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        gone = [f"node:{i}" for i, n in state.resource_nodes.items() if n.kind == kind]
        entities = {}
        for body_id, body in state.entities.items():
            spatial = body.cognition.memory.spatial
            kept = known_places.forget(spatial, gone)
            if kept is not spatial:
                memory = replace(body.cognition.memory, spatial=kept)
                body = replace(body, cognition=replace(body.cognition, memory=memory))
            entities[body_id] = body
        nodes = {i: n for i, n in state.resource_nodes.items() if n.kind != kind}
        return replace(state, entities=entities, resource_nodes=nodes)
    return apply


def _with_entity(state: AuthoritativeState, body_id: int, body: EntityState) -> AuthoritativeState:
    return replace(state, entities={**state.entities, body_id: body})


def _first_node(state: AuthoritativeState, kind: str) -> Optional[ResourceNodeState]:
    return next((state.resource_nodes[i] for i in sorted(state.resource_nodes) if state.resource_nodes[i].kind == kind), None)


def _tile(pos: Position) -> Tuple[int, int]:
    return int(pos[0]), int(pos[1])


def _free_for_body(state: AuthoritativeState, pos: Position) -> bool:
    """No blocked terrain or building (compile blocks building tiles), no node, no living body."""
    tile = _tile(pos)
    if tile in state.blocked_tiles:
        return False
    if any(_tile(n.position) == tile for n in state.resource_nodes.values()):
        return False
    return not any(e.combat.alive and _tile(e.navigation.position) == tile for e in state.entities.values())


def _free_for_node(state: AuthoritativeState, pos: Position) -> bool:
    tile = _tile(pos)
    if min(tile) < 0 or not _free_for_body(state, pos) or tile in state.building_tiles:
        return False
    return not any(_tile(b.position) == tile for b in state.buildings.values())


def _tiles_by_distance(near: Position, radius: int) -> Iterator[Position]:
    x0, y0 = _tile(near)
    for distance in range(radius + 1):
        for dx in range(-distance, distance + 1):
            rest = distance - abs(dx)
            for dy in sorted({-rest, rest}):
                yield float(x0 + dx), float(y0 + dy)
