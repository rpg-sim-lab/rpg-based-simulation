"""What a known danger adds to the price of a way (Bible ch04): the recover bid's health weight, times a share by how strong the foe is against the body, times how fresh
the knowledge is, for the WORST known danger only.

Known is every threat the body reads now and every report it holds. A body it would hunt is no danger, and a goal is never priced by the enemy it is aimed at. Nothing is
stored, no kind or faction is named, no RNG is drawn."""
from __future__ import annotations

from typing import TYPE_CHECKING, List, NamedTuple, Optional, Sequence, Tuple

from src.content.danger_settings import DangerSettings, danger_settings
from src.content.recover_settings import recover_settings
from src.core.strategic import body_target
from src.engine import straight_way
from src.engine.appraisal import Relation, can_eat
from src.engine.danger_reports import RememberedFoe, remembered_foes
from src.engine.decision.danger_reading import DangerReading, read_danger
from src.engine.hostility import relation
from src.engine.huntable_prey import hungry_enough_to_hunt, huntable_prey
from src.engine.power_judgement import judge_power
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext

Position = Tuple[float, float]


class PricedDanger(NamedTuple):
    """One danger the body knows of: where, who if known, the report targets that stand for it, its full price, and whether it is perceived now (else only remembered)."""
    place: Position
    source_id: Optional[int]
    report_targets: Tuple[str, ...]
    price: float
    perceived: bool


def _share(band_gap: int, settings: DangerSettings) -> float:
    """``band_gap`` is the body's own power band minus the foe's."""
    if band_gap > 0:
        return settings.way_share_weaker_foe
    return settings.way_share_equal_foe if band_gap == 0 else settings.way_share_stronger_foe


def _would_hunt(entity: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    return hungry_enough_to_hunt(entity) and can_eat(entity, other) and relation(entity, other, state=state) is Relation.PREDATION


def _perceived(entity: "EntityState", state: "JudgementContext", reading: DangerReading, remembered: Sequence[RememberedFoe]) -> List[PricedDanger]:
    """The threats in view, at the places they stand, each naming the reports that speak of it."""
    if not reading.threats:
        return []
    settings, weight = danger_settings(), recover_settings().health_weight
    prey = frozenset(body.id for body in huntable_prey(entity, state))
    return [
        PricedDanger(t.body.navigation.position, t.body.id, tuple(f.target_id for f in remembered if f.source_id == t.body.id), weight * _share(t.band_gap, settings), True)
        for t in reading.threats if t.body.id not in prey
    ]


def _from_report(entity: "EntityState", state: "JudgementContext", foe: RememberedFoe) -> Optional[PricedDanger]:
    """The price of one report about a foe not in view, or None: news past its life, or a source the body would hunt."""
    if foe.freshness <= 0.0:
        return None
    source = None if foe.source_id is None else state.entities.get(foe.source_id)
    if source is not None and _would_hunt(entity, source, state):
        return None
    judged = None if source is None else judge_power(entity, source, state)
    gap = 0 if judged is None else judged.own_band - judged.perceived_band
    price = recover_settings().health_weight * _share(gap, danger_settings()) * foe.freshness
    return PricedDanger(foe.place, foe.source_id, (foe.target_id,), price, False)


def priced_dangers(entity: "EntityState", state: "JudgementContext", reading: Optional[DangerReading] = None) -> Tuple[PricedDanger, ...]:
    """Everything the body knows of that would act against it, each with its price. A perceived source replaces its reports. Read once for all the goals of one decision;
    ``reading`` is the body's danger reading when the caller already holds it."""
    reading = read_danger(entity, state) if reading is None else reading
    remembered = remembered_foes(entity, state.tick)
    in_view = frozenset(body.id for body in reading.perceived)
    reported = (_from_report(entity, state, foe) for foe in remembered if foe.source_id not in in_view)
    return (*_perceived(entity, state, reading, remembered), *(danger for danger in reported if danger is not None))


def dangers_to_a_goal(dangers: Sequence[PricedDanger], target_id: Optional[str], target_entity_id: Optional[int], target: Position) -> Tuple[PricedDanger, ...]:
    """``dangers`` without the enemy the goal is aimed at: its target body, or the source of the report it answers. The answer to a report that names nobody goes to
    whoever is at that place, so there every danger near the place is the enemy it is aimed at."""
    answered = {d.source_id for d in dangers if target_id in d.report_targets}
    unnamed = None in answered
    tiles = danger_settings().way_danger_tiles
    return tuple(
        d for d in dangers
        if target_id not in d.report_targets
        and not (d.source_id is not None and (d.source_id == target_entity_id or d.source_id in answered or target_id == body_target(d.source_id)))
        and not (unnamed and manhattan_tile_distance(d.place, target) <= tiles)
    )


def danger_on_way(entity: "EntityState", state: "JudgementContext", dangers: Sequence[PricedDanger], target: Position) -> float:
    """The price of the worst danger of ``dangers`` on a walk to ``target``, 0.0 for none. A danger counts when the straight way or the target comes within
    ``way_danger_tiles`` of it and the way comes strictly nearer to it than the body stands now; a target that near also counts when it is not farther than the body
    stands now. A way that leads off costs nothing."""
    if not dangers:
        return 0.0
    tiles = danger_settings().way_danger_tiles
    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    there = (int(target[0]), int(target[1]))
    way = tuple(straight_way.tiles(here, there, None))
    worst = 0.0
    for danger in dangers:
        if danger.price <= worst:
            continue
        now = manhattan_tile_distance(here, danger.place)
        at_target = manhattan_tile_distance(there, danger.place)
        nearest = min((manhattan_tile_distance(tile, danger.place) for tile in way), default=now)
        if (min(nearest, at_target) <= tiles and nearest < now) or (at_target <= tiles and at_target <= now):
            worst = danger.price
    return worst
