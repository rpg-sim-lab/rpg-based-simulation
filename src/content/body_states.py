"""The body states: their rows (the catalog family ``data/content/combat/body_states.yaml``, ``BodyStateDefinition``) and the one rule that says which of them a body holds.

A held state is a ``StatusEffectState`` of the row's id in ``combat.status_effects``. A kind that has a row belongs to this rule alone: no other module builds a status effect of it. The rule is pure
and lives here, below the engine, so that the world compiler and the apply path (``src.engine.body_states``) use the same one.

Read from the WARMED catalog like the pursuit settings, so there is no file read at tick time; the rows are bound once per catalog object. A catalog with no rows raises
``BodyStatesError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Dict, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.core.state import EntityState, StatusEffectState

BODY_STATES_FILE = "data/content/combat/body_states.yaml"
INJURED_STATE_ID = "injured"


class BodyStatesError(ValueError):
    """The catalog has no valid body state row; the message names the file."""


@dataclass(frozen=True, slots=True)
class BodyMeasure:
    """What a row's ``measure`` reads: one component of the body, the fields of it that can move the value, and the value."""
    component: str
    inputs: Tuple[str, ...]
    read: Callable[[Any], float]


STAMINA_MEASURE = "stamina_points"

MEASURES: Dict[str, BodyMeasure] = {
    "health_share": BodyMeasure("combat", ("hp", "max_hp", "alive"), lambda combat: combat.hp / max(1, combat.max_hp)),
    STAMINA_MEASURE: BodyMeasure("stamina", ("current",), lambda stamina: stamina.current),
}


@dataclass(frozen=True, slots=True)
class BodyStateRow:
    """See the data file for what each field means."""
    id: str
    measure: str
    worse_when: str
    enter: float
    leave: float
    pace: float
    bars_skills: bool


_BOUND: Optional[Tuple[object, Tuple[BodyStateRow, ...]]] = None


def body_state_rows(catalog: Optional[Any] = None) -> Tuple[BodyStateRow, ...]:
    """The body state rows from ``catalog`` (default: the warmed catalog), in id order."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        records = getattr(cat, "body_states", {})
        if not records:
            raise BodyStatesError(f"{BODY_STATES_FILE}: no body state row; the catalog did not load it or it failed its schema")
        _BOUND = (cat, tuple(BodyStateRow(**{name: getattr(records[key], name) for name in BodyStateRow.__dataclass_fields__}) for key in sorted(records)))
    return _BOUND[1]


def _injured_row(catalog: Optional[Any]) -> BodyStateRow:
    for row in body_state_rows(catalog):
        if row.id == INJURED_STATE_ID:
            return row
    raise BodyStatesError(f"{BODY_STATES_FILE}: no row with id {INJURED_STATE_ID!r}")


def wounded_health_share(catalog: Optional[Any] = None) -> float:
    """The health share below which a body is judged wounded, and at which it becomes injured: the injured row's ``enter``."""
    return _injured_row(catalog).enter


def recovered_health_share(catalog: Optional[Any] = None) -> float:
    """The health share at which an injured body is no longer injured: the injured row's ``leave``."""
    return _injured_row(catalog).leave


def _holds_a_row(entity: Any, matches: Callable[[BodyStateRow], bool]) -> bool:
    """Whether the body holds a state whose row ``matches``. A body with no effect costs no catalog read."""
    effects = entity.combat.status_effects
    if not effects:
        return False
    held = {effect.kind for effect in effects}
    return any(row.id in held and matches(row) for row in body_state_rows())


def skills_barred(entity: Any) -> bool:
    """Whether a held state bars the body from its skills (the rows' ``bars_skills``)."""
    return _holds_a_row(entity, lambda row: row.bars_skills)


def is_out_of_breath(entity: Any) -> bool:
    """Whether the body holds a state entered by its stamina."""
    return _holds_a_row(entity, lambda row: row.measure == STAMINA_MEASURE)


def _is_held(row: BodyStateRow, value: float, held: bool) -> bool:
    """Whether a living body holds ``row``'s state at ``value``: entered strictly worse than ``enter``, then kept until as good as ``leave``."""
    sign = 1.0 if row.worse_when == "below" else -1.0
    if held:
        return sign * value < sign * row.leave
    return sign * value < sign * row.enter


def settled_effects(alive: bool, effects: Tuple[StatusEffectState, ...], part: Callable[[str], Any], rows: Tuple[BodyStateRow, ...]) -> Tuple[StatusEffectState, ...]:
    """The status effects a body should carry: ``effects`` with each row's state added or removed by its measure; a dead body holds none of them.
    ``part(name)`` gives the body's component of that name. Effects with no row are untouched."""
    for row in rows:
        held = any(effect.kind == row.id for effect in effects)
        measure = MEASURES[row.measure]
        wanted = alive and _is_held(row, measure.read(part(measure.component)), held)
        if wanted and not held:
            effects = (*effects, StatusEffectState(kind=row.id, source=row.measure))
        elif held and not wanted:
            effects = tuple(effect for effect in effects if effect.kind != row.id)
    return effects


def with_body_states(entity: EntityState) -> EntityState:
    """``entity`` with the states its measures call for: a body that starts the world hurt enters its state at the start."""
    before = tuple(entity.combat.status_effects)
    after = settled_effects(entity.combat.alive, before, lambda name: getattr(entity, name), body_state_rows())
    if after == before:
        return entity
    return replace(entity, combat=replace(entity.combat, status_effects=after))  # type: ignore[arg-type]  # a tuple, as the read-only view keeps it
