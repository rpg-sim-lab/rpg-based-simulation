"""Item 6 stage R2: the closed food-taboo vocabulary is the matcher table's keys, and no matcher fires on an unknown or empty fact (plan v6 N1)."""
from __future__ import annotations

import dataclasses
import itertools

import pytest

from src.core.food_taboos import (
    FOOD_TABOOS,
    TABOO_MATCHERS,
    TABOO_NEEDS,
    BodyFacts,
    needs_fact,
    refuses,
    validate_taboos,
)

KNOWN = BodyFacts(species="troll", faction="wild_beast_pack")
OTHER = BodyFacts(species="wolf", faction="hero_guild")


def test_the_vocabulary_is_the_tables_keys():
    assert FOOD_TABOOS == tuple(TABOO_MATCHERS) == ("own_species", "own_faction", "any_people")


@pytest.mark.parametrize("taboo", FOOD_TABOOS)
def test_every_row_matches_two_known_equal_facts_and_nothing_else(taboo):
    matcher = TABOO_MATCHERS[taboo]
    same = BodyFacts(species="troll", faction="wild_beast_pack", people=True)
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


def test_any_people_matches_only_a_body_known_to_be_a_person() -> None:
    """The matcher reads only the body's ``people`` fact, and only True matches."""
    matcher = TABOO_MATCHERS["any_people"]
    assert matcher(BodyFacts(), BodyFacts(people=True)) is True  # the eater's facts are not read
    assert matcher(BodyFacts(people=True), BodyFacts(people=False)) is False
    assert matcher(BodyFacts(people=True), BodyFacts()) is False
    assert needs_fact(["any_people"], "people") and not needs_fact(["any_people"], "faction")


def test_the_validator_accepts_the_vocabulary_and_rejects_anything_else():
    assert validate_taboos([]) == () and validate_taboos(["own_faction", "own_species"]) == ("own_faction", "own_species")
    with pytest.raises(ValueError):
        validate_taboos(["own_family"])


def test_every_taboo_declares_the_facts_it_reads_and_needs_fact_follows_it():
    assert set(TABOO_NEEDS) == set(TABOO_MATCHERS)
    assert needs_fact(["own_faction"], "faction") and not needs_fact(["own_species"], "faction") and needs_fact(["own_species"], "species")
    assert not needs_fact([], "faction")


_FACT_VALUES = (None, "", "a", "b", True)
_FIELDS = [f.name for f in dataclasses.fields(BodyFacts)]
# Every combination over every BodyFacts field, so a field added later (the module docstring advertises one, e.g. a family) is checked without editing this test.
_ALL_FACTS = [BodyFacts(**dict(zip(_FIELDS, combo))) for combo in itertools.product(_FACT_VALUES, repeat=len(_FIELDS))]


def _projected(facts: BodyFacts, needs: frozenset) -> BodyFacts:
    """The facts with every field the taboo does not declare it reads cleared."""
    return BodyFacts(**{f.name: (getattr(facts, f.name) if f.name in needs else None) for f in dataclasses.fields(BodyFacts)})


@pytest.mark.parametrize("taboo", sorted(TABOO_MATCHERS))
def test_a_matcher_reads_only_the_fields_its_needs_row_declares(taboo):
    """Review 2b: TABOO_NEEDS is a second table, so pin it to what each matcher really reads (a field it reads but does not declare would be left unresolved by a caller that resolves lazily)."""
    needs = TABOO_NEEDS[taboo]
    assert needs <= {f.name for f in dataclasses.fields(BodyFacts)}
    for eater, body in itertools.product(_ALL_FACTS, repeat=2):
        assert TABOO_MATCHERS[taboo](eater, body) == TABOO_MATCHERS[taboo](_projected(eater, needs), _projected(body, needs)), (taboo, eater, body)
