"""The one home of the birth talent rule (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND). Every number is in the progression settings.

The ranks are the rows of ``birth_talent.ranks``, lowest first; "better", "one rank less" and the most a parent hands on all go by that order.

Every draw is ``DeterministicRNG(world_seed).get_float(Domain.PROGRESSION, 0, body_id, sub_id)``, from 0 up to 1, with the body's own number (a child's
draws use the child's) and tick 0, so a rank follows from the world's seed and the number alone:

* sub id 4096, the own roll: the first row at which the odds added up so far pass draw x the sum of all odds;
* sub id 4352, a child only: the better parent below ``takes_after_better``, else the other one;
* sub id 4608, a child only: that parent's rank (at most ``highest_handed_on``) below ``keeps_rank``, else one rank less, never below the lowest.

A child gets the better of its own roll and what the parent handed on.

It lives beside the personality rule, in the layer every maker of a body may import, the world compiler too.
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import replace
from enum import IntEnum
from itertools import accumulate
from typing import TYPE_CHECKING, Optional, Tuple

from src.content.progression_settings import (
    BirthTalent,
    ProgressionSettings,
    progression_settings,
)
from src.content_semantics.level_points import general_level_points, level_points
from src.core.birth_gift import BirthGift, UnknownBirthRankError
from src.core.enums import Domain
from src.platform.rng import DeterministicRNG

if TYPE_CHECKING:
    from src.content.schema import SpeciesDefinition
    from src.core.state import EntityState

__all__ = ["child_gift", "extra_points", "gift_from_family", "own_gift", "potential", "rank_of_draw", "require_known_rank", "with_birth_gift"]


class _Draw(IntEnum):
    """The sub ids of this rule's draws, 256 apart. Those below 4096 in the progression stream are the level-up choice's (src/engine/level_up_choice.py)."""
    OWN = 4096
    PARENT = 4352
    KEEPS = 4608


def rank_of_draw(draw: float, rules: BirthTalent) -> str:
    """The rank a draw from 0 up to 1 falls on, the rows weighted by their odds; a row with odds 0 is never fallen on."""
    bounds = tuple(accumulate(row.odds for row in rules.ranks))
    return rules.ranks[bisect_right(bounds, draw * bounds[-1])].name


def require_known_rank(gift: Optional[BirthGift], where: str, rules: Optional[BirthTalent] = None) -> None:
    """The one check of a rank: refused when the settings have no row for it, never read as the lowest. ``where`` names the holder; no gift passes."""
    if gift is not None and gift.rank not in {row.name for row in (rules or progression_settings().birth_talent).ranks}:
        raise UnknownBirthRankError(f"birth rank {gift.rank!r} on {where}, and the progression settings have no row for it: refused.")


def _place(gift: Optional[BirthGift], rules: BirthTalent) -> int:
    """The row number of ``gift``'s rank; no gift is the lowest."""
    if gift is None:
        return 0
    require_known_rank(gift, "a birth gift", rules)
    return [row.name for row in rules.ranks].index(gift.rank)


def gift_from_family(mother: Optional[BirthGift], father: Optional[BirthGift], draws: Tuple[float, float, float], rules: BirthTalent) -> BirthGift:
    """The family rule on a child's draws (own roll, which parent, keeps the rank): the better of its own roll and what one parent hands on."""
    own_draw, parent_draw, keep_draw = draws
    other, better = sorted((_place(mother, rules), _place(father, rules)))
    taken = better if parent_draw < rules.takes_after_better else other
    handed = min(taken, _place(BirthGift(rules.highest_handed_on), rules))
    if keep_draw >= rules.keeps_rank:
        handed = max(handed - 1, 0)
    own = _place(BirthGift(rank_of_draw(own_draw, rules)), rules)
    return BirthGift(rules.ranks[max(own, handed)].name)


def own_gift(world_seed: int, body_id: int, settings: Optional[ProgressionSettings] = None) -> BirthGift:
    """The gift of a body without parents: its own roll."""
    rules = (settings or progression_settings()).birth_talent
    return BirthGift(rank_of_draw(DeterministicRNG(world_seed).get_float(Domain.PROGRESSION, 0, body_id, _Draw.OWN), rules))


def child_gift(mother: Optional[BirthGift], father: Optional[BirthGift], world_seed: int, child_id: int, settings: Optional[ProgressionSettings] = None) -> BirthGift:
    """The gift of a child, from its parents' gifts (not their bodies: the father may be dead)."""
    rules = (settings or progression_settings()).birth_talent
    rng = DeterministicRNG(world_seed)
    own, parent, keeps = (rng.get_float(Domain.PROGRESSION, 0, child_id, draw) for draw in (_Draw.OWN, _Draw.PARENT, _Draw.KEEPS))
    return gift_from_family(mother, father, (own, parent, keeps), rules)


def with_birth_gift(body: EntityState, gift: Optional[BirthGift]) -> EntityState:
    """``body`` born with ``gift``, the last step of making a body and the one place that sets the field. A body that has a gift already, or a None gift, comes back as it is."""
    if gift is None or body.lifecycle.birth_gift is not None:
        return body
    return replace(body, lifecycle=replace(body.lifecycle, birth_gift=gift))


def extra_points(gift: Optional[BirthGift], settings: Optional[ProgressionSettings] = None) -> int:
    """The points ``gift`` adds to every level."""
    rules = (settings or progression_settings()).birth_talent
    return rules.ranks[_place(gift, rules)].extra_points


def potential(species: Optional[SpeciesDefinition], gift: Optional[BirthGift], settings: Optional[ProgressionSettings] = None) -> int:
    """A score for people who watch: the kind's points a level and the gift's, each in hundredths of the general points. Nothing stores it, no creature reads it."""
    settings = settings or progression_settings()
    general = general_level_points(settings)
    return round(100 * level_points(species, settings) / general) + round(100 * extra_points(gift, settings) / general)
