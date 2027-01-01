"""How a body spends the points of a level: its own read-only choice, which the evolution phase applies (owner #1093 8028119382, 8119554379).

Each attribute of the data's gains that is not open to choice grows as written. The body places by weight what is left of its kind's points
a level (the sum of the gains unless the species row says otherwise). A reason gives a push for each open attribute; the pushes of kind,
temperament, taste, remembered fights, remembered flights, recorded wounds and a small seeded chance are multiplied by the wits of the
body's kind. The rounding to whole points differs by body, attribute and level, so a small push shows over several levels. Every number is
in the progression settings.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Dict, Mapping, Optional, Sequence, Tuple

from src.content.settings_schema import APTITUDE_OF, ATTRIBUTE_NAMES, SIGNAL_REASONS
from src.core.enums import Domain, LevelUpReason
from src.core.species import species_of
from src.core.updates import GrowthReason, LevelGrowth
from src.engine.behavior_consumers import get_kind_properties
from src.platform.rng import DeterministicRNG

if TYPE_CHECKING:
    from src.content.progression_settings import LevelUpChoice, ProgressionSettings
    from src.content.schema import SpeciesDefinition
    from src.core.state import EntityState

__all__ = ["choose_level_up_growth", "level_points"]

#: The kind's wits band when its species declares none.
_UNDECLARED_WITS = "small"
#: The draw numbers of one attribute are this far apart. Seed and sub id mix by XOR, so small sub ids would let near world seeds swap two attributes' tastes.
#: Taste, chance and rounding so use sub ids from 256 up; 0 to 255 of the progression stream are free. The rounding of one world seed is the
#: taste of another; within a world no two draws are the same.
_DRAW_STRIDE = 256
_GOOD_OUTCOME = "WON_EASY"
#: A flight speaks for its own reason, not for the fights.
_BAD_OUTCOMES = ("NEAR_DEATH", "LOST")
_FLIGHT_OUTCOME = "FLED"

_Pushes = Mapping[LevelUpReason, Mapping[str, float]]


def level_points(species: Optional["SpeciesDefinition"], settings: "ProgressionSettings") -> int:
    """The points of ONE level for a body of ``species`` (None: a body of no known species): the kind's ``points_a_level``, else the sum of the gains."""
    if species is not None and species.points_a_level is not None:
        return species.points_a_level
    return sum(settings.attribute_gain_per_level.values())


def choose_level_up_growth(entity: "EntityState", settings: "ProgressionSettings", world_seed: int, levels_gained: int) -> LevelGrowth:
    """The points of ``levels_gained`` levels for ``entity``, totalled by attribute, before aptitude, with at most two reasons.

    With no reason strong enough the one reason is "kind", unless the kind's push points away from where the extra points went: then none.
    None either when the rounding alone gave every extra point.
    """
    rules = settings.level_up_choice
    gain = settings.attribute_gain_per_level
    opened = rules.open_attributes
    species, _ = get_kind_properties(species_of(entity))
    count = level_points(species, settings) - sum(g for a, g in gain.items() if a not in opened)  # what the fixed gains leave to place
    wits = rules.wits[(species.wits if species is not None else None) or _UNDECLARED_WITS]
    tendencies: Mapping[str, str] = species.attribute_tendencies if species is not None else {}
    rng = DeterministicRNG(world_seed)

    pushes = _lasting_pushes(entity, rules, wits, tendencies, rng)
    placed = dict.fromkeys(opened, 0)
    #: What the weights alone ask for, in parts of a point: a point only the rounding gave is not put down to a reason.
    asked = dict.fromkeys(opened, 0.0)
    first_level = entity.identity.evolution_level + 1
    for new_level in range(first_level, first_level + levels_gained):
        weights = {}
        own = {a: getattr(entity.attributes, a) + int(placed[a] * getattr(entity.aptitude, APTITUDE_OF[a])) for a in opened}
        for attribute in opened:
            chance = wits[LevelUpReason.CHANCE] * rules.chance * _draw(rng, new_level, entity.id, attribute, 1)
            pushed = sum(row[attribute] for row in pushes.values()) + chance
            weights[attribute] = gain[attribute] * max(rules.least_weight, 1 + pushed) * _height_part(attribute, own, rules.height_ratio)
        for attribute, points in _place_points(weights, count, _roundings(rng, rules, entity.id, new_level)).items():
            placed[attribute] += points
            asked[attribute] += count * weights[attribute] / sum(weights.values())

    totals = tuple((a, placed[a]) for a in opened) + tuple((a, g * levels_gained) for a, g in gain.items() if a not in placed)
    #: The usual share of the points of this body's kind, whole or not.
    usual = count * levels_gained / sum(gain[a] for a in opened)
    base = {a: gain[a] * usual for a in opened}
    return LevelGrowth(points=totals, bravery=entity.identity.personality.bravery, levels_gained=levels_gained,
                       reasons=_reasons(pushes, placed, asked, base, rules.least_reason))


def _lasting_pushes(entity: "EntityState", rules: "LevelUpChoice", wits: Mapping[LevelUpReason, float], tendencies: Mapping[str, str], rng: DeterministicRNG) -> _Pushes:
    """Every reason but chance, which alone changes from level to level: reason -> attribute -> push, in the reasons' order."""
    outcomes = [o for model in entity.cognition.memory.combat.opponent_stats.values() for o in model.outcomes]
    signals = {
        LevelUpReason.TEMPERAMENT: 2 * entity.identity.personality.bravery - 1,
        LevelUpReason.FIGHTS: _fights_signal(outcomes, rules.fights_full_at),
        LevelUpReason.FLIGHTS: _flights_signal(outcomes, rules.fights_full_at),
        LevelUpReason.WOUNDS: min(1.0, sum(1 for wound in entity.combat.wounds if not wound.healed) / rules.wounds_full_at),
    }
    pushes: Dict[LevelUpReason, Dict[str, float]] = {reason: {} for reason in LevelUpReason if reason is not LevelUpReason.CHANCE}
    for attribute in rules.open_attributes:
        word = tendencies.get(rules.kind_word.get(attribute, attribute))
        pushes[LevelUpReason.KIND][attribute] = wits[LevelUpReason.KIND] * (0.0 if word is None else rules.kind_push[word])
        pushes[LevelUpReason.TASTE][attribute] = wits[LevelUpReason.TASTE] * rules.taste * _draw(rng, 0, entity.id, attribute, 0)
        for reason in SIGNAL_REASONS:
            pushes[reason][attribute] = wits[reason] * rules.push[reason][attribute] * signals[reason]
    return pushes


def _draw(rng: DeterministicRNG, tick: int, entity_id: int, attribute: str, purpose: int) -> float:
    """A draw from -1 to 1 in the progression stream: purpose 0 is the taste (tick 0), 1 the chance of one level (tick = the new level),
    2 the start of the rounding (tick 0)."""
    sub_id = _DRAW_STRIDE * (ATTRIBUTE_NAMES.index(attribute) + 1) + purpose
    return 2 * rng.get_float(Domain.PROGRESSION, tick, entity_id, sub_id) - 1


def _roundings(rng: DeterministicRNG, rules: "LevelUpChoice", entity_id: int, new_level: int) -> Dict[str, float]:
    """The number of each open attribute that rounds the points of ``new_level``: the body's own draw, stepped with the level.

    Nothing is stored, so five levels at once place the same points as five one by one.
    """
    starts = {a: (_draw(rng, 0, entity_id, a, 2) + 1) / 2 for a in rules.open_attributes}
    return {a: max(rules.rounding_least, (start + new_level * rules.rounding_step) % 1.0) for a, start in starts.items()}


def _fights_signal(outcomes: Sequence[str], full_at: int) -> float:
    """From the body's own combat memory: easy wins against near deaths and losses, in -1..1."""
    good = sum(1 for o in outcomes if o == _GOOD_OUTCOME)
    bad = sum(1 for o in outcomes if o in _BAD_OUTCOMES)
    return (good - bad) / max(full_at, good + bad)


def _flights_signal(outcomes: Sequence[str], full_at: int) -> float:
    """The share of the remembered outcomes that ended in flight, in 0..1."""
    return sum(1 for o in outcomes if o == _FLIGHT_OUTCOME) / max(full_at, len(outcomes))


def _height_part(attribute: str, own: Mapping[str, int], height_ratio: float) -> float:
    """1 until the attribute is over ``height_ratio`` times the average of the other open ones, then less and less."""
    others = [value for name, value in own.items() if name != attribute]
    if not others:
        return 1.0
    return min(1.0, height_ratio * max(1, sum(others) / len(others)) / max(1, own[attribute]))


def _place_points(weights: Mapping[str, float], count: int, roundings: Mapping[str, float]) -> Dict[str, int]:
    """``count`` points one by one to the largest weight / (points got + its rounding number); a tie goes to the first of ``weights``."""
    got = dict.fromkeys(weights, 0)
    for _ in range(count):
        got[max(weights, key=lambda a: weights[a] / (got[a] + roundings[a]))] += 1
    return got


def _margin(row: Mapping[str, float], candidates: Sequence[str], opened: Sequence[str]) -> Tuple[float, str]:
    """How much more a reason pushes its best candidate than the other open attributes on average, and that attribute."""
    attribute = max(candidates, key=lambda a: row[a])
    others = [row[a] for a in opened if a != attribute]
    return (row[attribute] - sum(others) / len(others) if others else 0.0), attribute


def _is_more(share: float, usual: float) -> bool:
    """Whether ``share`` is over ``usual`` by more than the last digits two sums in another order may differ in."""
    return share > usual and not math.isclose(share, usual)


def _reasons(pushes: _Pushes, placed: Mapping[str, int], asked: Mapping[str, float], base: Mapping[str, float], least_reason: float) -> Tuple[GrowthReason, ...]:
    """The two reasons that push hardest toward the attributes that got more than their ``base`` share and whose weights ``asked`` for more
    than it (``base`` is a share of the points of this body's kind; all, when no attribute got more; none is named when the rounding alone gave every extra point).

    When none is strong: "kind", or nothing if the kind pushes away from there. Chance is never named.
    """
    opened = list(placed)
    over = [a for a in opened if placed[a] > base[a]]
    raised = [a for a in over if _is_more(asked[a], base[a])] if over else opened
    if not raised:
        return ()
    named: list[Tuple[float, GrowthReason]] = []
    for reason, row in pushes.items():
        margin, attribute = _margin(row, raised, opened)
        if margin > 0 and margin >= least_reason:
            named.append((margin, GrowthReason(reason=reason, attribute=attribute)))
    named.sort(key=lambda pair: -pair[0])
    if named:
        return tuple(reason for _, reason in named[:2])
    margin, attribute = _margin(pushes[LevelUpReason.KIND], raised, opened)
    return (GrowthReason(reason=LevelUpReason.KIND, attribute=attribute),) if margin >= 0 else ()
