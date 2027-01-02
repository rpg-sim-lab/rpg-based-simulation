"""
src/observability/review_record_rows.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

The review record's row contents, read from one state (docs/observability/review_record.md): the per-body fields, the goal, a body's fixed facts, an
arrival's source and the static world. Pure and read-only: the writer and the tests use these definitions; readers outside src read the doc.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from src.content.body_states import is_out_of_breath
from src.content.common_knowledge_seed import warmed_catalog
from src.content_semantics.birth_talent import potential
from src.core.governance import RuntimeMode
from src.core.spawn_source import SpawnKind
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState

UNKNOWN_ARRIVAL = "unknown"


def number(value: Any) -> Any:
    """A float that is a whole number as an int; anything else unchanged."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def point(value: Optional[Sequence[float]]) -> Optional[List[Any]]:
    """A position as ``[x, y]``, whole numbers as ints; None stays None."""
    return None if value is None else [number(v) for v in value]


def _value(enum_or_text: Any) -> Any:
    return getattr(enum_or_text, "value", enum_or_text)


def goal_of(entity: EntityState) -> Optional[Dict[str, Any]]:
    """``{project_kind, objective_kind, target_body}`` of the current project and its active objective; None with no current project.
    The one place that knows where the goal lives."""
    strategic = entity.strategic
    project = strategic.projects.get(strategic.current_project_id) if strategic.current_project_id is not None else None
    if project is None:
        return None
    objective = next((o for o in project.objectives if o.id == strategic.current_objective_id), None)
    return {"project_kind": _value(project.kind), "objective_kind": None if objective is None else _value(objective.kind),
            "target_body": None if objective is None else objective.target_entity_id}


def people_names() -> Dict[str, str]:
    """Every faction of the content catalog by id, with its display name (the id where it declares none). A body's ``faction_id`` is read against this."""
    return {fid: definition.display_name or fid for fid, definition in sorted(warmed_catalog().factions.items())}


def body_fields(entity: EntityState) -> Dict[str, Any]:
    """The fields a ``key`` row holds for a body and a ``tick`` row holds when they change."""
    nav = entity.navigation
    return {"position": point(nav.position), "target": point(nav.target), "movement_mode": _value(nav.movement_mode), "lodged_in": nav.lodged_in,
            "gold": number(entity.inventory.gold), "hp": number(entity.combat.hp), "max_hp": number(entity.combat.max_hp), "alive": entity.combat.alive,
            "level": entity.identity.evolution_level,
            "faction_id": entity.identity.properties.get("faction_id"), "work_kind": entity.task.work_kind, "goal": goal_of(entity),
            "out_of_breath": is_out_of_breath(entity), "wounds": sorted(wound.kind for wound in entity.combat.wounds)}


def body_facts(entity: EntityState) -> Dict[str, Any]:
    """A ``body`` row's fixed facts: kind, occupation, max hp, birth tick, parents, birth rank (None: no gift), birth traits and the potential worked out from them."""
    life = entity.lifecycle
    parents = [p for p in (life.parent_a_entity_id, life.parent_b_entity_id) if p is not None]
    species = warmed_catalog().get_species(species_of(entity))
    return {"id": entity.id, "kind": entity.kind, "occupation": entity.identity.occupation, "max_hp": number(entity.combat.max_hp),
            "birth_tick": life.birth_tick, "parents": parents, "talent": life.birth_gift.rank if life.birth_gift else None,
            "traits": list(life.birth_gift.traits) if life.birth_gift else [], "potential": potential(species, life.birth_gift)}


def arrival_how(source: Any) -> Any:
    """An arrival's declared ``SpawnSource`` as a row value, or ``"unknown"`` when the update declares none; never inferred."""
    if source is None:
        return UNKNOWN_ARRIVAL
    how: Dict[str, Any] = {"kind": source.kind.value}
    if source.kind is SpawnKind.BIRTH:
        how["parents"] = list(source.parent_ids)
    elif source.kind is SpawnKind.AUTHORED_ARRIVAL:
        how.update(rule_kind=source.rule_kind, rule_id=source.rule_id)
    elif source.kind is SpawnKind.RISEN:
        how.update(source_corpse=source.source_corpse_id, original_body=source.original_entity_id)
    return how


def terrain_runs(terrain: Dict[Any, str]) -> Dict[str, Any]:
    """The terrain as ``{width, height, names, runs}``: row-major from (0, 0), ``runs`` a flat list of name index then run length; -1 is a tile with none."""
    if not terrain:
        return {"width": 0, "height": 0, "names": [], "runs": []}
    width = max(x for x, _ in terrain) + 1
    height = max(y for _, y in terrain) + 1
    names = sorted(set(terrain.values()))
    index = {name: i for i, name in enumerate(names)}
    runs: List[int] = []
    for y in range(height):
        for x in range(width):
            name = terrain.get((x, y))
            code = -1 if name is None else index[name]
            if runs and runs[-2] == code:
                runs[-1] += 1
            else:
                runs.extend((code, 1))
    return {"width": width, "height": height, "names": names, "runs": runs}


def static_world(state: AuthoritativeState) -> Dict[str, Any]:
    """The header's world: terrain, buildings, resource nodes and places as they are in ``state``. Later changes to them are not recorded."""
    buildings = [{"id": b.id, "kind": b.kind, "position": point(b.position), "place": b.place_id} for _, b in sorted(state.buildings.items())]
    nodes = [{"id": n.id, "kind": n.kind, "position": point(n.position), "yields_item": n.yields_item, "max_charges": n.max_charges}
             for _, n in sorted(state.resource_nodes.items())]
    places = [{"id": p.place_id, "kind": _value(p.kind), "region": p.region_id, "position": point(p.position),
               "footprint": None if p.footprint is None else list(p.footprint)} for _, p in sorted(state.places.items())]
    return {"terrain": terrain_runs(state.terrain), "buildings": buildings, "nodes": nodes, "places": places}


def mode_name(state: AuthoritativeState) -> str:
    """The governor mode the state carries, by name (``NORMAL`` ... ``SURVIVAL``)."""
    return RuntimeMode(int(state.current_mode)).name
