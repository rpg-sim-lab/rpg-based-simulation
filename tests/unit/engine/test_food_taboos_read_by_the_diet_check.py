"""Item 6 stage R2 (TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES): one declared food-taboo list read by the diet check (owner #1093 7835337051;
the faction stands in for a culture, #1093 7835620934). No people branch and no `keeps_coin_and_trades` read. Entities come from the compiled `frontier_living_world`
(it holds humans, goblins, wolves and spiders; no gate world holds a troll)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.species import species_of
from src.core.state import AuthoritativeState
from src.engine import appraisal, body_verdicts
from src.engine.appraisal import (
    HUNT_HUNGER,
    Relation,
    body_taboos,
    can_eat,
    culture_taboos_of,
    facts,
    kind_facts,
    refuses_body,
    refuses_body_kind,
    source_identity,
    species_taboos_of,
)
from src.engine.behavior_consumers import get_catalog
from src.engine.hostility import relation
from tests.helpers.scenario import compile_world
from tests.helpers.judgement import clock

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


def _in_faction(entity, faction_id):
    """The body with its resolved faction forced (the resolver trusts properties['faction_id'])."""
    return replace(entity, identity=replace(entity.identity, properties={**(entity.identity.properties or {}), "faction_id": faction_id}))


def _hungry(e):
    return replace(e, biological=replace(e.biological, hunger=HUNGRY))


def _twin(entity, anchor):
    return replace(_beside(entity, anchor), id=max(anchor.id, entity.id) + 100000)


@pytest.fixture(scope="module")
def world():
    return compile_world("frontier_living_world", 42)


def test_the_data_pins_which_factions_are_people_cultures_and_no_species_overrides_the_default() -> None:
    """Authoring pin: the people cultures declare both taboos; no species overrides its default list."""
    catalog = get_catalog()
    assert {f.id for f in catalog.factions.values() if "own_faction" in f.food_taboos} == PEOPLE_CULTURES
    assert {f.id for f in catalog.factions.values() if "any_people" in f.food_taboos} == PEOPLE_CULTURES
    assert all(list(s.food_taboos) == ["own_species"] for s in catalog.species.values())


def test_a_species_defaults_to_own_species_and_a_faction_to_none():
    from src.content.schema import FactionDefinition, SpeciesDefinition

    assert SpeciesDefinition.model_fields["food_taboos"].default_factory() == ["own_species"]
    assert FactionDefinition.model_fields["food_taboos"].default_factory() == []
    assert "eats_own_kind" not in SpeciesDefinition.model_fields


def test_a_body_list_is_the_species_list_plus_the_culture_list(world):
    human = _in_faction(_first(world, "human"), "town_council")
    wolf = _first(world, "wolf")
    assert body_taboos(facts(human)) == {"own_species", "own_faction", "any_people"} == species_taboos_of("human") | culture_taboos_of(facts(human))
    assert body_taboos(facts(wolf)) == {"own_species"}


def test_two_hungry_wolves_do_not_prey_on_each_other(world):
    a = _hungry(_first(world, "wolf"))
    b = _hungry(_twin(_first(world, "wolf"), a))
    assert relation(a, b, state=clock(False, 5)) is Relation.NONE and relation(b, a, state=clock(False, 5)) is Relation.NONE
    assert not can_eat(a, b) and refuses_body(a, b)


def test_a_wolf_and_a_spider_of_one_wild_faction_are_no_longer_refused_by_the_faction(world):
    """The new wild pair (divergence 2.277; it goes to rpg-designer): no taboo forbids it, so the diet gate alone decides."""
    wolf = _hungry(_first(world, "wolf"))
    spider = _beside(_first(world, "spider"), wolf)
    assert source_identity(wolf)[0] == source_identity(spider)[0] == "wild_beast_pack"
    assert not refuses_body(wolf, spider) and not refuses_body(spider, wolf)
    assert can_eat(wolf, spider) and can_eat(spider, wolf)


def test_two_hungry_bodies_of_one_people_faction_do_not_prey_on_each_other(world):
    """The control eater is in ``neutral``: a goblin in another people faction no longer fits, because that culture declares ``any_people`` too."""
    human = _hungry(_in_faction(_first(world, "human"), "bandit_company"))
    goblin = _beside(_in_faction(_first(world, "goblin"), "bandit_company"), human)
    assert refuses_body(human, goblin) and can_eat(human, goblin) is False  # the own_faction taboo, not the diet
    assert relation(human, goblin, state=clock(False, 5)) is Relation.NONE and relation(goblin, human, state=clock(False, 5)) is Relation.NONE
    outsider = _in_faction(human, "neutral")
    assert not refuses_body(outsider, goblin) and can_eat(outsider, goblin)  # control: the diet allows it; a faction with no taboo does not refuse it


def test_kind_facts_fills_people_from_the_person_trait_and_leaves_an_unknown_kind_unknown() -> None:
    """A catalogued kind answers True or False; no id or an uncatalogued id leaves ``people`` unknown."""
    assert kind_facts("orc").people is True and kind_facts("wolf").people is False
    assert kind_facts("no_such_kind").people is None and kind_facts("no_such_kind").species == "no_such_kind"
    assert kind_facts(None).species is None and kind_facts("").people is None


def test_a_body_whose_people_fact_is_unknown_does_not_match_any_people(world: AuthoritativeState) -> None:
    """Fail-open on purpose (rpg-planner 2026-12-19): a kind the catalogue does not hold leaves ``people`` unknown, so ``any_people`` does not refuse it."""
    human = _in_faction(_first(world, "human"), "town_council")
    assert "any_people" in body_taboos(facts(human)) and refuses_body_kind(human, "no_such_kind") is False


def test_people_of_two_different_declaring_cultures_do_not_eat_each_other(world: AuthoritativeState) -> None:
    """The taboo covers any people, not only the eater's own culture."""
    human = _hungry(_in_faction(_first(world, "human"), "town_council"))
    goblin = _hungry(_beside(_in_faction(_first(world, "goblin"), "hero_guild"), human))
    assert not can_eat(human, goblin) and not can_eat(goblin, human)
    assert relation(human, goblin, state=clock(False, 5)) is not Relation.PREDATION and relation(goblin, human, state=clock(False, 5)) is not Relation.PREDATION


def test_the_taboo_is_on_people_only_and_a_wild_body_still_preys_on_a_person(world: AuthoritativeState) -> None:
    """A people culture still eats non-people, and a wild body keeps preying on people."""
    human = _in_faction(_first(world, "human"), "town_council")
    wolf = _first(world, "wolf")
    assert not refuses_body(human, wolf) and can_eat(human, wolf)
    assert not refuses_body(wolf, human) and can_eat(wolf, human)


def test_a_culture_with_any_people_and_no_own_faction_refuses_people_without_resolving_the_bodys_faction(world: AuthoritativeState, monkeypatch: pytest.MonkeyPatch) -> None:
    """The no-faction branch of the culture test: it must fill ``people`` (the architecture review's finding on plan v1)."""
    eater = _in_faction(_first(world, "human"), "bandit_company")
    person = _in_faction(_first(world, "goblin"), "town_council")
    wolf = _first(world, "wolf")
    cache = body_verdicts._cache_for(get_catalog())
    monkeypatch.setitem(cache.faction, "bandit_company", frozenset({"any_people"}))
    monkeypatch.setattr(cache, "union", {})
    calls = []
    real = body_verdicts.source_identity
    monkeypatch.setattr(body_verdicts, "source_identity", lambda e: calls.append(e.id) or real(e))
    assert can_eat(eater, person) is False and calls == [eater.id]
    assert can_eat(eater, wolf) is True


def test_a_scavenger_of_a_people_culture_refuses_any_persons_carcass_key(world: AuthoritativeState) -> None:
    """The kind-only carcass path applies the culture taboo."""
    human = _in_faction(_first(world, "human"), "town_council")
    assert refuses_body_kind(human, "orc") is True and refuses_body_kind(human, "wolf") is False
    assert refuses_body_kind(_in_faction(human, "neutral"), "orc") is False  # a person outside a declaring culture


def test_a_scavenger_refuses_its_own_kinds_carcass_key_but_not_anothers(world):
    wolf = _first(world, "wolf")
    assert refuses_body_kind(wolf, "wolf") is True and refuses_body_kind(wolf, "human") is False
    assert refuses_body_kind(wolf, None) is False  # an unknown body matches no taboo


def test_a_species_with_an_empty_list_may_eat_its_own_and_the_effects_follow(world, monkeypatch):
    a = _hungry(_first(world, "wolf"))
    b = _twin(_first(world, "wolf"), a)
    assert not can_eat(a, b)
    cache = body_verdicts._cache_for(get_catalog())
    monkeypatch.setitem(cache.species, "wolf", frozenset())
    monkeypatch.setattr(cache, "union", {})  # the (species, faction) union memo was built from the old list
    monkeypatch.setattr(cache, "pair", {})  # the (eater kind, body kind) memo was built from the old list
    assert can_eat(a, b) and not refuses_body(a, b) and not refuses_body_kind(a, "wolf")


def test_the_taboo_cache_follows_the_catalogue_instance(monkeypatch):
    class _Catalogue:
        """A weak-referenceable stand-in for a catalogue instance."""

    first, second = _Catalogue(), _Catalogue()
    assert body_verdicts._cache_for(first) is body_verdicts._cache_for(first) and body_verdicts._cache_for(first) is not body_verdicts._cache_for(second)


def test_a_faction_id_the_catalogue_lacks_gets_no_culture_taboos_and_one_warning(world, caplog):
    body = _first(world, "human")
    props = {**body.identity.properties, "faction_id": "no_such_faction_for_this_test"}
    odd = replace(body, identity=replace(body.identity, properties=props))
    with caplog.at_level("WARNING"):
        assert culture_taboos_of(facts(odd)) == frozenset() and culture_taboos_of(facts(odd)) == frozenset()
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
    for module in (appraisal, body_verdicts):  # appraise reads it here, faction_hostile there
        monkeypatch.setattr(module, "perceives", lambda *a, **k: calls.append(1) or real(*a, **k))
    assert relation(human, mate, state=clock(False, 5)) is not Relation.PREDATION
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


def test_a_refusal_resolves_no_more_than_it_needs(world, monkeypatch):
    """Laziness pin (plan v6, rpg-planner): a same-species pair makes zero faction resolves; a wild eater whose faction has an empty culture list resolves only its own faction (the body's is never read);
    only a people eater (a culture list that reads a faction) resolves both."""
    calls = []
    real = appraisal.source_identity
    monkeypatch.setattr(body_verdicts, "source_identity", lambda e: calls.append(e.id) or real(e))
    wolf = _first(world, "wolf")
    twin = _twin(wolf, wolf)
    assert refuses_body(wolf, twin) is True and calls == []  # same species: ends in stage 1, no resolve
    spider = _first(world, "spider")
    assert refuses_body(wolf, spider) is False and calls == [wolf.id]  # wild_beast_pack: the culture list is empty, the spider's faction is never resolved
    calls.clear()
    human = _in_faction(_first(world, "human"), "bandit_company")
    goblin = _in_faction(_first(world, "goblin"), "bandit_company")
    assert refuses_body(human, goblin) is True and sorted(calls) == sorted([human.id, goblin.id])  # own_faction reads both factions


def _uncached_species_pair(eater_species, body_species):
    """The two answers computed the way the code did before the memo: straight from the catalogue."""
    from src.core.food_taboos import BodyFacts, refuses
    from src.engine.behavior_consumers import get_kind_properties

    _, eater_body = get_kind_properties(eater_species)
    _, other_body = get_kind_properties(body_species)
    fits = eater_body is not None and other_body is not None and bool(set(eater_body.diet or ()) & set(other_body.edible_as or ()))
    refused = refuses(appraisal.species_taboos_of(eater_species), BodyFacts(species=eater_species), BodyFacts(species=body_species))
    return fits, refused


def test_the_species_pair_memo_equals_the_uncached_answer_for_every_ordered_kind_pair(world):
    """Item 6 R2 tick cost: the memoised (diet fits, species taboos refuse) pair equals the catalogue read, for every ordered pair of the real catalogue's kinds plus none
    (there is one content pack, data/content, which every gate world loads). Asked twice, so the second read is the memo."""
    kinds = [None, *sorted(get_catalog().species)]
    assert len(kinds) > 10
    for eater_species in kinds:
        for body_species in kinds:
            expected = _uncached_species_pair(eater_species, body_species)
            assert appraisal.species_pair(eater_species, body_species) == expected
            assert appraisal.species_pair(eater_species, body_species) == expected


def test_a_second_species_pair_read_does_not_reach_the_catalogue(world, monkeypatch):
    """The memo spy: after one read of a pair, asking again (and can_eat on bodies of those kinds) never calls get_kind_properties."""
    wolf, spider = _first(world, "wolf"), _first(world, "spider")
    can_eat(wolf, spider)  # warms the pair
    reached = []
    real = appraisal.get_kind_properties
    monkeypatch.setattr(body_verdicts, "get_kind_properties", lambda kind: reached.append(kind) or real(kind))
    assert appraisal.species_pair("wolf", "spider") == _uncached_species_pair("wolf", "spider")
    can_eat(wolf, spider)
    refuses_body(wolf, spider)
    assert reached == []


def test_can_eat_equals_the_uncached_rule_over_gate_world_pairs(world):
    """Answer preserved: alive, diet fits, no species taboo, no culture taboo, computed without the memo, for every ordered pair among the first bodies of a gate world."""
    people = list(world.entities.values())[:30]
    for a in people:
        for b in people:
            if a.id == b.id:
                continue
            fits, refused = _uncached_species_pair(species_of(a) or None, species_of(b) or None)
            expected = bool(b.combat.alive) and fits and not refused and not body_verdicts._culture_refuses(a, b, species_of(a) or None, species_of(b) or None)
            assert can_eat(a, b) is expected
