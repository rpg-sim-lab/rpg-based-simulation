"""Appraisal of one entity by another: the read-only questions behind hunting, wariness and threat (decisions 44-49).

A kind declares properties (diet, edibility, size, power, wits) and nothing else. Whether one entity can eat, can overcome or is
threatened by another is derived here, from those properties, the observer's own KNOW-04 prior and what is perceived. No function reads a
role or a predator/prey label (the declared traits ``person`` and ``tool_user`` are read in ``body_verdicts.kind_facts``; ``can_gather_item`` asks that fact), and none mutates state. Constants live in one table with their fiction reason.
"""
from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, Iterable, List, Optional

from src.core.calendar import is_night
from src.core.items import food_class, food_hunger_recovery
from src.core.need_lines import STARVING_LINE
from src.core.species import species_of
from src.engine.behavior_consumers import get_kind_properties

# The pair verdicts live in the leaf module ``body_verdicts``; they are imported back so existing imports from here keep working.
from src.engine.body_verdicts import (  # noqa: F401
    PERSON_TRAIT,
    body_taboos,
    can_eat,
    culture_taboos_of,
    facts,
    kind_facts,
    own_side_help_weight,
    perceives,
    refuses_body,
    refuses_body_kind,
    source_identity,
    species_pair,
    species_taboos_of,
)
from src.engine.power_judgement import judge_power
from src.engine.tactical_threat import coming_for
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import EntityState, ItemStack
    from src.engine.judgement_context import JudgementContext
    from src.engine.perceived_neighbours import UncappedPerceived

# Fiction reasons for the constants (one table, never scattered).
THREAT_RANGE = 4  # tiles: close enough that a creature that can eat you and is coming for you has to be acted on now
WARY_DISTANCE = 5  # tiles: farther than THREAT_RANGE, so a wary creature starts keeping its distance before it is in danger
# A subject believes it can overcome a kind only when its own power band ranks STRICTLY above the danger it believes that kind poses; a tie
# is "cannot": wild creatures avoid a fight with an equal. A starving hunter still goes after an equal it can eat (``strong_enough_to_start``).
HUNT_HUNGER = 40.0  # hunger at which a subject will hunt: the line at which food on hand would be eaten (``decision_settings`` at_hand_food_line)


class Relation(str, Enum):
    """How one entity regards another, strongest first."""

    FACTION_HOSTILE = "FACTION_HOSTILE"  # the faction semantics rate it hostile (people and monster factions)
    PREDATION = "PREDATION"  # I am hungry, my diet can eat its body and I believe I can overcome it
    SIDE_ATTACKER = "SIDE_ATTACKER"  # it attacked my own side, one of us is a wild creature, and I am strong enough to stand (``strong_enough_to_stand``)
    THREATENING = "THREATENING"  # it can eat me, is within THREAT_RANGE and is coming for me
    WARY = "WARY"  # it can eat me and I believe I cannot overcome it (what it IS; hunger is never read)
    NONE = "NONE"


def can_eat_item(eater: "EntityState", item_id: str) -> bool:
    """True when ``item_id`` is food whose class the eater's body can eat (decision 44: the diet gate).

    A body whose diet is undeclared, or an entity with no known species, keeps the legacy "eats any food" behaviour: missing data gates
    nothing. This fallback is for hand-built (non-compiled) entities only: a compiled world resolves every living body to a declared diet or
    does not compile (``worldbuilding/diet_declaration.py``, TCK-20261014-EVERY-COMPILED-LIVING-BODY-RESOLVES-TO-A-DECLARED-DIET-OR-THE-WORLD-DOES-NOT-COMPILE)."""
    return kind_can_eat_item(species_of(eater), item_id)


def carries_food(entity: "EntityState") -> bool:
    """True when the body carries food it can eat. It eats that once hungry enough, so earning is then no way to food. Read by the sale half, the shift half, the earn step, the SEARCH blocker and a waiting
    body's choice of another place, so they cannot disagree."""
    return first_meal(entity, entity.inventory.items) is not None


def edible_stacks(eater: "EntityState", stacks: Iterable["ItemStack"]) -> List["ItemStack"]:
    """The stacks of ``stacks`` that ``eater`` can eat a unit of, in their order: the one diet test of a meal (the meal itself, carried food, what a body sees on a carcass). A slot with no quantity counts as one."""
    return [s for s in stacks if getattr(s, "quantity", 1) > 0 and food_hunger_recovery(s.item_id) > 0.0 and can_eat_item(eater, s.item_id)]


def first_meal(eater: "EntityState", stacks: Iterable["ItemStack"]) -> Optional["ItemStack"]:
    """The stack a meal is taken from: the first edible one, or None."""
    return next(iter(edible_stacks(eater, stacks)), None)


def kind_can_eat_item(species_id: Optional[str], item_id: str) -> bool:
    """``can_eat_item`` for a kind (a species id) rather than an entity: what a camp's creatures, not one individual, can eat."""
    item_class = food_class(item_id)
    if item_class is None:
        return False
    _, body = get_kind_properties(species_id)
    if body is None or body.diet is None:
        return True
    return item_class in body.diet


def can_gather_item(gatherer: "EntityState", item_id: str) -> bool:
    """Whether the body may take ``item_id`` from a resource node: food follows its diet (``can_eat_item``), anything else (wood, ore, herb) needs the
    species trait ``tool_user``, because cutting, digging and picking take tools. An unknown species is not gated, as for diet."""
    if food_hunger_recovery(item_id) > 0.0:
        return can_eat_item(gatherer, item_id)
    return kind_facts(species_of(gatherer)).tool_user is not False


def can_use_inn_meal(eater: "EntityState") -> bool:
    """True when the inn's free meal (a prepared meal) is in the eater's diet; an undeclared diet keeps the legacy behaviour (hand-built entities only:
    a compiled world declares every body's diet, see ``kind_can_eat_item``)."""
    _, body = get_kind_properties(species_of(eater))
    return body is None or body.diet is None or "prepared" in body.diet


def can_overcome(entity: "EntityState", other: "EntityState", state: "JudgementContext", perceived: Optional["UncappedPerceived"] = None) -> bool:
    """True when ``entity``'s band ranks strictly above the band it can read for ``other``: the one power judgement (``power_judgement.judge_power``).

    It sees the other's visible condition, the subject's own condition and a group, and reads the other individual only as far as the subject knows it. A tie is "cannot overcome"."""
    return judge_power(entity, other, state, perceived=perceived).can_overcome


def strong_enough_to_stand(
    entity: "EntityState", other: "EntityState", state: "JudgementContext", perceived: Optional["UncappedPerceived"] = None, band_gap: Optional[int] = None,
) -> bool:
    """The threshold for standing for one's own side against the body that attacked it (AGENCY-07), and for nothing else: ``entity``'s band is not below the band it
    can read for ``other``, a tie included. A body that never stands for its side (``own_side_help_weight`` 0) must rank strictly above, as ``can_overcome`` asks.

    The same judgement as ``can_overcome``. ``band_gap`` is my band minus the other's, from a caller that already judged the pair."""
    if band_gap is None:
        judged = judge_power(entity, other, state, perceived=perceived)
        band_gap = judged.own_band - judged.perceived_band
    return band_gap > 0 or (band_gap == 0 and own_side_help_weight(entity) > 0.0)


def strong_enough_to_start(
    entity: "EntityState", other: "EntityState", state: "JudgementContext", perceived: Optional["UncappedPerceived"] = None, band_gap: Optional[int] = None,
) -> bool:
    """The threshold for going after ``other`` unprovoked: ``entity``'s band ranks strictly above, as ``can_overcome`` asks. From ``STARVING_LINE`` on, against a body
    ``entity`` can eat, a tie is enough (SURV-07: hunger changes what a body risks for food). ``band_gap`` is as in ``strong_enough_to_stand``."""
    if band_gap is None:
        judged = judge_power(entity, other, state, perceived=perceived)
        band_gap = judged.own_band - judged.perceived_band
    return band_gap > 0 or (band_gap == 0 and entity.biological.hunger >= STARVING_LINE and can_eat(entity, other))


def _distance(entity: "EntityState", other: "EntityState") -> float:
    return float(manhattan_tile_distance(entity.navigation.position, other.navigation.position))


def appraise(entity: "EntityState", other: "EntityState", *, state: "JudgementContext", perceived: Optional["UncappedPerceived"] = None) -> Relation:
    """The non-faction relation of ``entity`` toward the perceived ``other``: PREDATION, THREATENING, WARY or NONE. ``perceived`` is as in ``judge_power``."""
    night, tick = is_night(state.world_time), state.tick
    if entity.id == other.id or not perceives(entity, other, night=night, tick=tick):
        return Relation.NONE
    # Cheapest gate first; the KNOW-04 capability estimate runs only when every cheaper gate has passed.
    if can_eat(entity, other) and entity.biological.hunger >= HUNT_HUNGER and strong_enough_to_start(entity, other, state, perceived):
        return Relation.PREDATION
    if can_eat(other, entity):
        if _distance(entity, other) <= THREAT_RANGE and coming_for(other, entity, tick):
            return Relation.THREATENING
        if not can_overcome(entity, other, state, perceived):
            return Relation.WARY
    return Relation.NONE
