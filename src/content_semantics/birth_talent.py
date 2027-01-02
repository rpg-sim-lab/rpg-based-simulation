"""The one home of the birth talent rule (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND). Every number is in the progression settings.

The ranks are the rows of ``birth_talent.ranks``, lowest first; "better", "one rank less" and the most a parent hands on all go by that order.

Every draw is ``DeterministicRNG(world_seed).get_float(Domain.PROGRESSION, 0, body_id, sub_id)``, from 0 up to 1, with the body's own number (a child's
draws use the child's) and tick 0, so a rank follows from the world's seed and the number alone:

* sub id 4096, the own roll: the first row at which the odds added up so far pass draw x the sum of all odds;
* sub id 4352, a child only: the better parent below ``takes_after_better``, else the other one;
* sub id 4608, a child only: that parent's rank (at most ``highest_handed_on``) below ``keeps_rank``, else one rank less, never below the lowest.

A child gets the better of its own roll and what the parent handed on.

Traits (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR), the rows of ``birth_traits`` open to the body's kind: a row with draw number n has one draw for appearing (sub id
256 x 3n) and one for each parent that has it (mother 256 x (3n+1), father 256 x (3n+2)); a draw below the row's chance is a hit. A row that hits is a candidate, and
candidates are taken by their luckiest hit (draw divided by its chance, smallest first) while their stat is free and fewer than ``most_traits`` are taken, so neither
the order of the rows nor the row itself decides between two on one stat.

It lives beside the personality rule, in the layer every maker of a body may import, the world compiler too.
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import replace
from enum import IntEnum
from itertools import accumulate
from typing import TYPE_CHECKING, Callable, List, Optional, Tuple

from src.content.progression_settings import (
    BirthTalent,
    BirthTrait,
    ProgressionSettings,
    progression_settings,
)
from src.content_semantics.level_points import general_level_points, level_points
from src.core.birth_gift import (
    BirthGift,
    UnknownBirthRankError,
    UnknownBirthTraitError,
)
from src.core.derived_stats import whole_health, with_shares, without_float_noise
from src.core.enums import Domain
from src.platform.rng import DeterministicRNG

if TYPE_CHECKING:
    from src.content.schema import SpeciesDefinition
    from src.core.state import EntityState

__all__ = ["child_gift", "extra_points", "gift_from_family", "own_gift", "potential", "rank_of_draw", "require_known_gift", "trait_shares", "traits_of_draws", "with_birth_gift"]

_TRAIT_DRAW_STRIDE = 256  # sub id = stride x (3 x draw number + 0 appears, 1 the mother's, 2 the father's)


class _Draw(IntEnum):
    """The sub ids of this rule's draws, 256 apart. Those below 4096 in the progression stream are the level-up choice's (src/engine/level_up_choice.py)."""
    OWN = 4096
    PARENT = 4352
    KEEPS = 4608


def rank_of_draw(draw: float, rules: BirthTalent) -> str:
    """The rank a draw from 0 up to 1 falls on, the rows weighted by their odds; a row with odds 0 is never fallen on."""
    bounds = tuple(accumulate(row.odds for row in rules.ranks))
    return rules.ranks[bisect_right(bounds, draw * bounds[-1])].name


def require_known_gift(gift: Optional[BirthGift], where: str, rules: Optional[BirthTalent] = None, rows: Optional[Tuple[BirthTrait, ...]] = None) -> None:
    """The one check of a gift: a rank or a trait the settings have no row for is refused, never read as the lowest rank or dropped. ``where`` names the holder; no gift passes."""
    if gift is None:
        return
    if gift.rank not in {row.name for row in (rules or progression_settings().birth_talent).ranks}:
        raise UnknownBirthRankError(f"birth rank {gift.rank!r} on {where}, and the progression settings have no row for it: refused.")
    if gift.traits:
        _require_known_traits(gift.traits, where, progression_settings().birth_traits if rows is None else rows)


def _require_known_traits(traits: Tuple[str, ...], where: str, rows: Tuple[BirthTrait, ...]) -> None:
    """Each trait has a row, and no two change one stat."""
    stats = {row.id: row.stat for row in rows}
    for trait in traits:
        if trait not in stats:
            raise UnknownBirthTraitError(f"birth trait {trait!r} on {where}, and the progression settings have no row for it: refused.")
    if len({stats[trait] for trait in traits}) != len(traits):
        raise UnknownBirthTraitError(f"birth traits {traits!r} on {where} share one stat in the progression settings of today: refused.")


def _place(gift: Optional[BirthGift], rules: BirthTalent) -> int:
    """The row number of ``gift``'s rank; no gift is the lowest."""
    if gift is None:
        return 0
    require_known_gift(BirthGift(gift.rank), "a birth gift", rules)  # the rank alone: this reads no trait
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


def _luckiest_hit(row: BirthTrait, parents: Tuple[Optional[BirthGift], Optional[BirthGift]], draw: Callable[[int], float]) -> Optional[float]:
    """The smallest draw divided by its chance among ``row``'s hits (appears, the mother's, the father's); None when none hits."""
    chances = [(0, row.appears)] + [(place, row.handed_on) for place, parent in enumerate(parents, 1) if parent is not None and row.id in parent.traits]
    drawn = [(draw(_TRAIT_DRAW_STRIDE * (3 * row.draw + place)), chance) for place, chance in chances]
    return min((value / chance for value, chance in drawn if value < chance), default=None)


def traits_of_draws(kind: str, parents: Tuple[Optional[BirthGift], Optional[BirthGift]], draw: Callable[[int], float], settings: ProgressionSettings) -> Tuple[str, ...]:
    """The trait rule on a body's draws (``draw(sub_id)``, from 0 up to 1): the ids taken, in the order of their draw numbers. ``parents`` is (mother's gift, father's gift)."""
    candidates: List[Tuple[float, int, BirthTrait]] = []
    for row in settings.birth_traits:
        if row.kinds and kind not in row.kinds:
            continue
        luck = _luckiest_hit(row, parents, draw)
        if luck is not None:
            candidates.append((luck, row.draw, row))
    taken: List[BirthTrait] = []
    for _, _, row in sorted(candidates, key=lambda c: c[:2]):
        if len(taken) < settings.most_traits and all(other.stat != row.stat for other in taken):
            taken.append(row)
    return tuple(row.id for row in sorted(taken, key=lambda row: row.draw))


def _body_draws(world_seed: int, body_id: int) -> Callable[[int], float]:
    rng = DeterministicRNG(world_seed)
    return lambda sub_id: rng.get_float(Domain.PROGRESSION, 0, body_id, sub_id)


def own_gift(world_seed: int, body_id: int, kind: str, settings: Optional[ProgressionSettings] = None) -> BirthGift:
    """The gift of a body of ``kind`` without parents: its own roll and the traits that appear by themselves."""
    settings = settings or progression_settings()
    draw = _body_draws(world_seed, body_id)
    return BirthGift(rank_of_draw(draw(_Draw.OWN), settings.birth_talent), traits_of_draws(kind, (None, None), draw, settings))


def child_gift(parents: Tuple[Optional[BirthGift], Optional[BirthGift]], world_seed: int, child_id: int, kind: str, settings: Optional[ProgressionSettings] = None) -> BirthGift:
    """The gift of a child of ``kind``, from its parents' gifts, ``(mother's, father's)`` (not their bodies: the father may be dead)."""
    settings = settings or progression_settings()
    draw = _body_draws(world_seed, child_id)
    own, parent, keeps = (draw(sub_id) for sub_id in (_Draw.OWN, _Draw.PARENT, _Draw.KEEPS))
    ranked = gift_from_family(*parents, (own, parent, keeps), settings.birth_talent)
    return replace(ranked, traits=traits_of_draws(kind, parents, draw, settings))


def trait_shares(gift: Optional[BirthGift], settings: Optional[ProgressionSettings] = None) -> Tuple[Tuple[str, float], ...]:
    """``(stat, share)`` of each trait of ``gift``, for the one step that takes them (``src.core.derived_stats.with_shares``)."""
    if gift is None or not gift.traits:  # the apply phase is a hot path: nearly every body ends here
        return ()
    rows = (settings or progression_settings()).birth_traits
    require_known_gift(gift, "a birth gift", None if settings is None else settings.birth_talent, rows)
    return tuple((row.stat, row.share) for row in rows if row.id in gift.traits)


def with_birth_gift(body: EntityState, gift: Optional[BirthGift]) -> EntityState:
    """``body`` born with ``gift``, the last step of making a body and the one place that sets the field. A body that has a gift already, or a None gift, comes back as it is.

    Its final combat stats take the shares of its traits; the stored base stays the kind's own, so the derivation, which takes them again, counts nothing twice. A body with a
    share on its health is then at full health."""
    if gift is None or body.lifecycle.birth_gift is not None:
        return body
    born = replace(body, lifecycle=replace(body.lifecycle, birth_gift=gift))
    shares = trait_shares(gift)
    if not shares:
        return born
    combat = born.combat
    stats = with_shares({"max_hp": combat.max_hp, "atk": combat.atk, "def_stat": combat.def_stat}, shares)
    max_hp = whole_health(stats["max_hp"])
    hp = max_hp if any(stat == "largest_health" for stat, _ in shares) else combat.hp
    return replace(born, combat=replace(combat, max_hp=max_hp, hp=hp, atk=without_float_noise(stats["atk"]), def_stat=without_float_noise(stats["def_stat"])))


def extra_points(gift: Optional[BirthGift], settings: Optional[ProgressionSettings] = None) -> int:
    """The points ``gift`` adds to every level."""
    rules = (settings or progression_settings()).birth_talent
    return rules.ranks[_place(gift, rules)].extra_points


def potential(species: Optional[SpeciesDefinition], gift: Optional[BirthGift], settings: Optional[ProgressionSettings] = None) -> int:
    """A score for people who watch: the kind's points a level and the gift's, each in hundredths of the general points, and the score of each of its traits. Nothing stores it,
    no creature reads it."""
    settings = settings or progression_settings()
    general = general_level_points(settings)
    held = gift.traits if gift else ()
    traits = sum(row.score for row in settings.birth_traits if row.id in held)
    return round(100 * level_points(species, settings) / general) + round(100 * extra_points(gift, settings) / general) + traits
