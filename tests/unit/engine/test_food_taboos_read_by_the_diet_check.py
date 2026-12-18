"""Item 6 stage R2 (TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES): one declared food-taboo list read by the diet check (owner #1093 7835337051;
the faction stands in for a culture, #1093 7835620934). No people branch and no `keeps_coin_and_trades` read. Entities come from the compiled `crowded_frontier`
(it holds trolls, wolves and people)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.species import species_of
from src.engine import appraisal
from src.engine.appraisal import (
    HUNT_HUNGER,
    Relation,
    body_taboos,
    can_eat,
    culture_taboos_of,
    refuses_body,
    refuses_body_kind,
    source_identity,
    species_taboos_of,
)
from src.engine.behavior_consumers import get_catalog
from src.engine.hostility import relation
from tests.helpers.scenario import compile_world

HUNGRY = HUNT_HUNGER + 40.0
# The factions that declare own_faction, pinned as authoring intent ("people cultures"): a change is a deliberate, reviewed edit (plan v6 F4).
PEOPLE_CULTURES = frozenset({
    "arcane_circle", "bandit_company", "dragon_cult", "dwarven_mine_clan", "forest_wardens", "goblin_warband",
    "hero_guild", "merchant_league", "moon_cult", "orc_clan", "swamp_tribe", "town_council",
})


def _first(state, species, faction=None):
    return next(e for e in state.entities.values() if species_of(e) == species and (faction is None or source_identity(e)[0] == faction))


def _beside(target, anchor, dx=1.0):
    x, y = anchor.navigation.position
    return replace(target, navigation=replace(target.navigation, position=(x + dx, y)))


def _hungry(e):
    return replace(e, biological=replace(e.biological, hunger=HUNGRY))


def _twin(entity, anchor):
    return replace(_beside(entity, anchor), id=max(anchor.id, entity.id) + 100000)


@pytest.fixture(scope="module")
def world():
    return compile_world("crowded_frontier", 42)


def test_the_data_pins_which_factions_declare_own_faction_and_no_species_overrides_the_default():
    catalog = get_catalog()
    assert {f.id for f in catalog.factions.values() if "own_faction" in f.food_taboos} == PEOPLE_CULTURES
    assert all(list(s.food_taboos) == ["own_species"] for s in catalog.species.values())


def test_a_species_defaults_to_own_species_and_a_faction_to_none():
    from src.content.schema import FactionDefinition, SpeciesDefinition

    assert SpeciesDefinition.model_fields["food_taboos"].default_factory() == ["own_species"]
    assert FactionDefinition.model_fields["food_taboos"].default_factory() == []
    assert "eats_own_kind" not in SpeciesDefinition.model_fields


def test_a_body_list_is_the_species_list_plus_the_culture_list(world):
    human = _first(world, "human", "hero_guild")
    wolf = _first(world, "wolf")
    assert body_taboos(human) == {"own_species", "own_faction"} == species_taboos_of("human") | culture_taboos_of(human)
    assert body_taboos(wolf) == {"own_species"}


def test_two_hungry_trolls_do_not_prey_on_each_other(world):
    a = _hungry(_first(world, "troll"))
    b = _hungry(_twin(_first(world, "troll"), a))
    assert relation(a, b, night=False, tick=5) is Relation.NONE and relation(b, a, night=False, tick=5) is Relation.NONE
    assert not can_eat(a, b) and refuses_body(a, b)


def test_a_hungry_troll_beside_a_same_faction_wolf_may_prey_on_it(world):
    troll = _hungry(_first(world, "troll"))
    wolf = _beside(_first(world, "wolf", source_identity(troll)[0]), troll)
    assert relation(troll, wolf, night=False, tick=5) is Relation.PREDATION  # new ecology: the pair goes to rpg-designer before merge


def test_two_hungry_bodies_of_one_people_faction_do_not_prey_on_each_other(world):
    human = _hungry(_first(world, "human", "hero_guild"))
    elf = _beside(_first(world, "elf", "hero_guild"), human)
    assert can_eat(human, elf) is False  # the taboo, not the diet, refuses it
    assert relation(human, elf, night=False, tick=5) is Relation.NONE and relation(elf, human, night=False, tick=5) is Relation.NONE


def test_a_scavenger_refuses_its_own_kinds_carcass_key_but_not_anothers(world):
    wolf = _first(world, "wolf")
    assert refuses_body_kind(wolf, "wolf") is True and refuses_body_kind(wolf, "human") is False
    assert refuses_body_kind(wolf, None) is False  # an unknown body matches no taboo


def test_a_species_with_an_empty_list_may_eat_its_own_and_the_effects_follow(world, monkeypatch):
    a = _hungry(_first(world, "wolf"))
    b = _twin(_first(world, "wolf"), a)
    assert not can_eat(a, b)
    cache = appraisal._cache_for(get_catalog())
    monkeypatch.setitem(cache.species, "wolf", frozenset())
    assert can_eat(a, b) and not refuses_body(a, b) and not refuses_body_kind(a, "wolf")


def test_the_taboo_cache_follows_the_catalogue_instance(monkeypatch):
    first, second = object(), object()
    assert appraisal._cache_for(first) is appraisal._cache_for(first) and appraisal._cache_for(first) is not appraisal._cache_for(second)


def test_a_faction_id_the_catalogue_lacks_gets_no_culture_taboos_and_one_warning(world, caplog):
    body = _first(world, "human")
    props = {**body.identity.properties, "faction_id": "no_such_faction_for_this_test"}
    odd = replace(body, identity=replace(body.identity, properties=props))
    with caplog.at_level("WARNING"):
        assert culture_taboos_of(odd) == frozenset() and culture_taboos_of(odd) == frozenset()
    assert sum("no_such_faction_for_this_test" in r.getMessage() for r in caplog.records) == 1


@pytest.mark.parametrize("world_id", ["crowded_frontier", "frontier_living_world"])
def test_every_placed_body_resolves_to_a_catalogued_faction(world_id):
    state = compile_world(world_id, 42)
    catalog = get_catalog()
    missing = sorted({source_identity(e)[0] for e in state.entities.values()} - set(catalog.factions))
    assert not missing, f"bodies resolve to faction ids the catalogue lacks (no culture taboos for them): {missing}"


def test_a_same_species_pair_runs_the_perception_gate_at_most_once(world, monkeypatch):
    human = _first(world, "human")
    mate = _twin(_first(world, "human"), human)
    calls = []
    real = appraisal.perceives
    monkeypatch.setattr(appraisal, "perceives", lambda *a, **k: calls.append(1) or real(*a, **k))
    assert relation(human, mate, night=False, tick=5) is not Relation.PREDATION
    assert len(calls) <= 1


def test_the_unknown_body_split_is_pinned_known_places_refuses_it():
    """Limits line (divergence 2.277): tactical_rest eats a corpse whose dead record is gone, so a kind can eat its own once the record is gone."""
    from src.engine.known_places import UNKNOWN_BODY_KIND, _usable_carcass

    class _Seen:
        food_visible = True

    class _Place:
        place_kind = f"carcass:{UNKNOWN_BODY_KIND}"
        seen_state = _Seen()

    assert _usable_carcass(object(), _Place()) is False
