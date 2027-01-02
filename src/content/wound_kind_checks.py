"""Which row of the wound kinds a blow takes, and what the load of the content asks of the rows. Pure: it reads no catalog of its own (``src.content.wound_kinds`` does)."""
from __future__ import annotations

from itertools import product
from typing import TYPE_CHECKING, Iterable, List, Sequence, Set, Tuple

from src.content.settings_schema import WOUND_KINDS_FILE, WoundKindRow, WoundKindsError

if TYPE_CHECKING:
    from src.content.repository import CatalogRepository

ANY_TAG = "any"


def fitting_rows(rows: Sequence[WoundKindRow], tags: Iterable[str], share: float) -> List[WoundKindRow]:
    """The rows a blow of these damage tags and share fits with the highest ``from_share``; none when no row fits."""
    carried = set(tags)
    fit = [row for row in rows if row.from_share <= share and (ANY_TAG in row.made_by or carried.intersection(row.made_by))]
    highest = max((row.from_share for row in fit), default=0.0)
    return [row for row in fit if row.from_share == highest]


def check_wound_kinds(repo: "CatalogRepository") -> None:
    """Refuse the catalog when a row names an unknown damage tag, or when some blow would have two rows. A catalog without the family (a small test catalog) is not asked."""
    tag_sets = sorted({tuple(attack.damage_tags) for attack in repo.normal_attacks.values()} | {()})  # a blow without a normal attack's tags carries none
    for record in repo.wound_kinds.values():
        _check_known_tags(record.kinds, set(repo.elements) | {ANY_TAG})
        _check_one_row_a_blow(record.kinds, tag_sets)


def _check_known_tags(rows: Sequence[WoundKindRow], known: Set[str]) -> None:
    for row in rows:
        unknown = sorted(set(row.made_by) - known)
        if unknown:
            raise WoundKindsError(f"{WOUND_KINDS_FILE}: row {row.id!r} is made by unknown damage tags {unknown}; foundation/elements.yaml declares them")


def _check_one_row_a_blow(rows: Sequence[WoundKindRow], tag_sets: Sequence[Tuple[str, ...]]) -> None:
    """At every ``from_share`` a blow of each tag set fits one row at most; none is the default row's case."""
    for tags, share in product(tag_sets, sorted({row.from_share for row in rows})):
        fit = fitting_rows(rows, tags, share)
        if len(fit) > 1:
            raise WoundKindsError(f"{WOUND_KINDS_FILE}: a blow of {list(tags)} at share {share} fits two rows: {[row.id for row in fit]}")
