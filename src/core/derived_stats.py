"""
Attribute contribution terms of the combat-stat derivation (Mechanics Bible 01 §2).

This is the single home of how core attributes feed max_hp / atk / def / evasion. The amounts are
data (the rows of ``AttributeUse``, handed in by the caller: core reads no content); what each word
of a row means is here. Both the derivation (`LevelingService.recalculate_combat_stats`) and the
spawn-time residual (`residual_base_terms`) call it, so the two cannot drift apart.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, Mapping, Optional, Sequence, Tuple

if TYPE_CHECKING:
    from src.core.state import AttributeComponent

#: What a row may change. A new name comes with the code that asks for it. ``graze_chance`` is the dodge number; ``sense_reach`` is how much farther
#: the senses reach (a share of the plain distance).
ATTRIBUTE_USE_TARGETS: Tuple[str, ...] = ("largest_health", "physical_attack", "physical_defence", "graze_chance", "magic_attack", "magic_defence", "quickness",
                                          "sense_reach")


@dataclass(frozen=True, slots=True)
class AttributeUse:
    """One row of the table of what an attribute point gives (data/content/progression/attribute_uses.yaml)."""
    attribute: str
    changes: str
    how: str
    per_point: float
    counted_from: int
    most: Optional[float]
    half_at: float = 0.0


def without_float_noise(value: float) -> float:
    """``value`` as a float rounded to six decimals: the one rounding of attack and defence, so that 0.3 sums stay exact and a
    spawned value comes back from the derivation bit for bit. Adding 0.0 turns a negative zero into a plain one: the saved text of the two differs."""
    return round(float(value), 6) + 0.0


#: A stat a share may change -> the key of the derived stats that holds it.
_SHARED_STATS: Dict[str, str] = {"physical_attack": "atk", "physical_defence": "def_stat", "largest_health": "max_hp"}


def with_shares(stats: Mapping[str, Any], shares: Sequence[Tuple[str, float]]) -> Dict[str, Any]:
    """``stats`` with each ``(stat, part of it)`` share taken on the finished sum of its stat, as a new dict. One call is one line of the order of bonuses
    of a body's stats. Shares of one stat in one line will add up once gear gives shares too; until then nothing gives two, so a second one is refused.
    Attack and health stay at least 1, defence may be 0 and stays 0. Health comes back unrounded: the caller rounds it once, after the last line (``whole_health``)."""
    result = dict(stats)
    if len({stat for stat, _ in shares}) != len(shares):
        raise ValueError(f"two shares on one stat in one line: {sorted(shares)}")
    for stat, share in shares:
        key = _SHARED_STATS[stat]
        value = result[key] * (1 + share)
        result[key] = value if key == "def_stat" else max(1.0, value)
    return result


def whole_health(value: float) -> int:
    """A largest health as a whole number, half up."""
    return math.floor(without_float_noise(value) + 0.5)


def attribute_amount(uses: Sequence[AttributeUse], changes: str, attributes: AttributeComponent) -> float:
    """What the rows of one target add up to. The one way, ``adds``: the amount per point times the points above ``counted_from``
    (never less than none), and a row adds at most ``most`` (of the sign of its amount)."""
    total = 0.0
    for use in uses:
        if use.changes != changes:
            continue
        amount = use.per_point * max(0, getattr(attributes, use.attribute) - use.counted_from)
        if use.most is not None:
            amount = max(-abs(use.most), min(abs(use.most), amount))
        total += amount
    return total


def quickness_factor(uses: Sequence[AttributeUse], attributes: AttributeComponent) -> float:
    """How many times the plain readiness gain a body has. The way ``quickens``: each row adds ``p / (p + half_at)``, p the points above ``counted_from``, so each further point
    adds a little less and a body below ``counted_from`` is not slower. The factor of everything together is at most the row's ``most``."""
    factor = 1.0
    limits = []
    for use in uses:
        if use.changes != "quickness":
            continue
        points = max(0, getattr(attributes, use.attribute) - use.counted_from)
        factor += points / (points + use.half_at)
        if use.most is not None:
            limits.append(use.most)
    return min([factor, *limits])


def attribute_stat_terms(attributes, uses: Sequence[AttributeUse]) -> Tuple[int, float, float, float]:
    """Return the (max_hp, atk, def, evasion) contributions of `attributes`. Health is cut to a whole number once, after its rows are summed; attack and defence hold fractions."""
    return (
        int(without_float_noise(attribute_amount(uses, "largest_health", attributes))),
        attribute_amount(uses, "physical_attack", attributes),
        attribute_amount(uses, "physical_defence", attributes),
        attribute_amount(uses, "graze_chance", attributes),
    )


def residual_base_terms(combat, attributes, uses: Sequence[AttributeUse]) -> Tuple[int, float, float, float]:
    """
    Return the (base_hp, base_atk, base_def, base_evasion) such that
    ``base + attribute_stat_terms(attributes, uses) == the spawned stat`` for this entity.

    The residual is NOT a declared stat. Stat profiles declare FINAL spawned values, while the
    derivation treats its base as a term attributes are then added to; the residual reconciles the
    two. It is deliberately unclamped: a profile stat below its own attribute contribution (e.g. a
    `worker` with def 0 and vitality 5) yields a negative term, and clamping it would break the
    exact round trip that is the point of storing it.
    """
    hp_t, atk_t, def_t, eva_t = attribute_stat_terms(attributes, uses)
    return (
        combat.max_hp - hp_t,
        without_float_noise(combat.atk - atk_t),
        without_float_noise(combat.def_stat - def_t),
        combat.evasion - eva_t,
    )
