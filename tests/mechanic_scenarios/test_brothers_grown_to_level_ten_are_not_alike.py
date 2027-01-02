"""The finish line of born with a trait (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR).

Five pairs of brothers, human and goblin, born through the real kernel and grown to level 10 at once by the normal level-up: at least three pairs are 10% apart in full
health or in the strength of their blow. The pair that differs most then fights the same enemy, each brother alone, and the record names what each did.
"""
from __future__ import annotations

import pytest

from tests.helpers import brother_growth, brother_pairs

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario")]


def test_three_of_five_pairs_of_brothers_are_apart_at_level_ten() -> None:
    """The finish line: the five pairs."""
    rows = brother_growth.table(tuple(brother_growth.finish_pairs()))
    as_is, _ = brother_growth.count_apart(brother_pairs.FINISH_SEEDS)
    assert as_is >= 3, "\n".join(rows)


def test_the_two_brothers_that_differ_most_each_fight_and_the_record_names_their_acts() -> None:
    """Both fights happen and each record names the acts."""
    record = brother_growth.fights()
    assert len(record) == 3
    for line in record[1:]:
        assert "blows " in line and "steps " in line and "end tick " in line, record
        assert "blows 0 " not in line or "taken 0 " not in line, f"no fight happened: {record}"


@pytest.mark.slow
@pytest.mark.extra_slow  # fifty births through the kernel take minutes
def test_fifty_pairs_by_the_same_rule_are_counted() -> None:
    """Reported, with no limit on the counts."""
    as_is, alone = brother_growth.count_apart(brother_pairs.SHARE_SEEDS)
    print(f"fifty pairs: {as_is} apart as grown, {alone} by the placing alone")
    assert 0 <= alone <= len(brother_pairs.SHARE_SEEDS) and 0 <= as_is <= len(brother_pairs.SHARE_SEEDS)
