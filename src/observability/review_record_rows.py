"""
src/observability/review_record_rows.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

The review record's row contents, read from one state (docs/observability/review_record.md): the per-body fields, the goal, a body's fixed facts, an
arrival's source and the static world. Pure and read-only: the writer and the tests use these definitions; readers outside src read the doc.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence

from src.content.blow_settings import full_readiness
from src.content.body_states import is_out_of_breath
from src.content.common_knowledge_seed import warmed_catalog
from src.content_semantics.birth_talent import potential
from src.core.governance import RuntimeMode
from src.core.spawn_source import SpawnKind
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState

UNKNOWN_ARRIVAL = "unknown"
_BAR_SLACK = 1e-6  # repeated addition of the gain may leave the bar a hair off value + gain x ticks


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


def action_of(entity: EntityState) -> Optional[Dict[str, Any]]:
    """The running action: its row, first and planned last tick, target and what of it (left out when empty); None when the body does nothing."""
    record = entity.action
    if record is None:
        return None
    row = {"action": record.action, "since_tick": record.since_tick, "until_tick": record.until_tick, "target": record.target.to_canonical_dict()}
    if record.what:
        row["what"] = record.what
    return row


def bar_of(entity: EntityState, before: Optional[EntityState]) -> List[Any]:
    """``[readiness, gain in a tick]``. The gain is what the bar gained over the last tick (0 after a spend and with no state before): the place the game works
    it out is not open to observability, so it is read from the two states."""
    gain = 0.0 if before is None else max(0.0, entity.combat.readiness - before.combat.readiness)
    return [number(entity.combat.readiness), number(gain)]


def _differs(written: Any, now: Any, ticks: int) -> bool:
    return bool(written != now)


def _left_its_line(written: Any, now: Any, ticks: int) -> bool:
    """Whether the bar is off the line of the last written pair: straight on by the gain, capped at full; a bar at or over full stays."""
    value, gain = written
    full = full_readiness()
    line = value if value >= full else min(value + gain * ticks, full)
    return bool(abs(now[0] - line) > _BAR_SLACK)


@dataclass(frozen=True, slots=True)
class BodyField:
    """One changing fact of a body: its name, how it is read, the recorder setting that names its step (None: as read) and when it is written again,
    asked with the last written value, the value now and the ticks between. ``needs_before``: it is read from the body and the body a tick before."""

    name: str
    read: Callable[..., Any]
    step_setting: Optional[str] = None
    changed: Callable[[Any, Any, int], bool] = _differs
    needs_before: bool = False


BODY_FIELDS = (
    BodyField("position", lambda e: point(e.navigation.position)),
    BodyField("target", lambda e: point(e.navigation.target)),
    BodyField("movement_mode", lambda e: _value(e.navigation.movement_mode)),
    BodyField("lodged_in", lambda e: e.navigation.lodged_in),
    BodyField("gold", lambda e: number(e.inventory.gold)),
    BodyField("hp", lambda e: number(e.combat.hp)),
    BodyField("max_hp", lambda e: number(e.combat.max_hp)),
    BodyField("alive", lambda e: e.combat.alive),
    BodyField("level", lambda e: e.identity.evolution_level),
    BodyField("faction_id", lambda e: e.identity.properties.get("faction_id")),
    BodyField("occupation", lambda e: e.identity.occupation),
    BodyField("work_kind", lambda e: e.task.work_kind),
    BodyField("goal", goal_of),
    BodyField("out_of_breath", is_out_of_breath),
    BodyField("wounds", lambda e: sorted(wound.kind for wound in e.combat.wounds)),
    BodyField("hunger", lambda e: e.biological.hunger, step_setting="need_step"),
    BodyField("sleep_debt", lambda e: e.biological.sleep_debt, step_setting="need_step"),
    BodyField("action", action_of),
    BodyField("readiness", bar_of, changed=_left_its_line, needs_before=True),
)
FIELDS_BY_NAME = {field.name: field for field in BODY_FIELDS}


def body_fields(entity: EntityState, settings: Any, before: Optional[EntityState] = None) -> Dict[str, Any]:
    """The fields a ``key`` row holds for a body and a ``tick`` row holds when they change; a stepped one rounded down to its step."""
    fields = {}
    for field in BODY_FIELDS:
        value = field.read(entity, before) if field.needs_before else field.read(entity)
        if field.step_setting is not None:
            step = getattr(settings, field.step_setting)
            value = int(value // step) * step
        fields[field.name] = value
    return fields


def body_facts(entity: EntityState) -> Dict[str, Any]:
    """A ``body`` row's fixed facts: kind, occupation, max hp, birth tick, parents, birth rank (None: no gift) and the potential worked out from it."""
    life = entity.lifecycle
    parents = [p for p in (life.parent_a_entity_id, life.parent_b_entity_id) if p is not None]
    species = warmed_catalog().get_species(species_of(entity))
    return {"id": entity.id, "kind": entity.kind, "occupation": entity.identity.occupation, "max_hp": number(entity.combat.max_hp),
            "birth_tick": life.birth_tick, "parents": parents, "talent": life.birth_gift.rank if life.birth_gift else None,
            "potential": potential(species, life.birth_gift)}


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
