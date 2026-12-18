"""Item 6 stage R2: the closed food-taboo vocabulary is the matcher table's keys, and no matcher fires on an unknown or empty fact (plan v6 N1)."""
from __future__ import annotations

import pytest

from src.core.food_taboos import FOOD_TABOOS, TABOO_MATCHERS, BodyFacts, refuses, validate_taboos

KNOWN = BodyFacts(species="troll", faction="wild_beast_pack")
OTHER = BodyFacts(species="wolf", faction="hero_guild")


def test_the_vocabulary_is_the_tables_keys():
    assert FOOD_TABOOS == tuple(TABOO_MATCHERS) == ("own_species", "own_faction")


@pytest.mark.parametrize("taboo", FOOD_TABOOS)
def test_every_row_matches_two_known_equal_facts_and_nothing_else(taboo):
    matcher = TABOO_MATCHERS[taboo]
    same = BodyFacts(species="troll", faction="wild_beast_pack")
    assert matcher(KNOWN, same) is True
    assert matcher(KNOWN, OTHER) is False
    for unknown in (BodyFacts(), BodyFacts(species=None, faction=None), BodyFacts(species="", faction="")):
        assert matcher(unknown, unknown) is False, "an unknown or empty fact must never match itself"
        assert matcher(KNOWN, unknown) is False and matcher(unknown, KNOWN) is False


def test_refuses_reads_only_the_eaters_taboos():
    same_species = BodyFacts(species="troll", faction="elsewhere")
    assert refuses({"own_species"}, KNOWN, same_species) is True
    assert refuses({"own_faction"}, KNOWN, same_species) is False
    assert refuses(set(), KNOWN, same_species) is False


def test_the_validator_accepts_the_vocabulary_and_rejects_anything_else():
    assert validate_taboos([]) == () and validate_taboos(["own_faction", "own_species"]) == ("own_faction", "own_species")
    with pytest.raises(ValueError):
        validate_taboos(["own_family"])
